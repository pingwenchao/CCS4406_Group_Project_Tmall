"""Stage 1: Ingest raw Tmall Format 1 CSVs via PySpark into partitioned Bronze Parquet & MongoDB."""

from __future__ import annotations

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pymongo import ASCENDING, MongoClient, ReplaceOne
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

from src.utils.config_loader import load_config
from src.utils.spark_session import get_spark


def folder_size_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("stage1_ingestion")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def main() -> None:
    cfg = load_config()
    format1_dir: Path = cfg["abs_paths"]["format1_dir"]
    bronze_dir: Path = cfg["abs_paths"]["bronze_dir"]
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    logs_dir: Path = cfg["abs_paths"]["logs_dir"]
    metrics_dir.mkdir(parents=True, exist_ok=True)

    logger = setup_logger(logs_dir / "stage1.log")
    t0 = time.time()
    logger.info("Starting Stage 1: PySpark Ingestion -> Bronze Parquet Lake + MongoDB 7.0")

    # Load download manifest for provenance checksum
    manifest_path = metrics_dir / "download_manifest.json"
    download_manifest = {}
    if manifest_path.exists():
        with manifest_path.open("r", encoding="utf-8") as f:
            download_manifest = json.load(f)

    spark = get_spark("CCS4406_Stage1_Ingestion", cfg)
    logger.info("Spark version: %s | Master: %s | Spark UI: %s",
                spark.version, spark.sparkContext.master, spark.sparkContext.uiWebUrl)

    # Explicit schemas avoid expensive full-scan inference on 54.9M rows
    user_log_schema = StructType([
        StructField("user_id", IntegerType(), True),
        StructField("item_id", IntegerType(), True),
        StructField("cat_id", IntegerType(), True),
        StructField("seller_id", IntegerType(), True),
        StructField("brand_id", IntegerType(), True),
        StructField("time_stamp", StringType(), True),
        StructField("action_type", IntegerType(), True),
    ])
    user_info_schema = StructType([
        StructField("user_id", IntegerType(), True),
        StructField("age_range", IntegerType(), True),
        StructField("gender", IntegerType(), True),
    ])
    train_schema = StructType([
        StructField("user_id", IntegerType(), True),
        StructField("merchant_id", IntegerType(), True),
        StructField("label", IntegerType(), True),
    ])

    raw_log_path = format1_dir / "user_log_format1.csv"
    raw_info_path = format1_dir / "user_info_format1.csv"
    raw_train_path = format1_dir / "train_format1.csv"

    # 1. Read raw CSVs into Spark DataFrames
    df_log = (
        spark.read.option("header", "true")
        .schema(user_log_schema)
        .csv(str(raw_log_path))
        .withColumn("month", F.substring(F.col("time_stamp"), 1, 2).cast(IntegerType()))
        .withColumn("day", F.substring(F.col("time_stamp"), 3, 2).cast(IntegerType()))
    )
    df_info = spark.read.option("header", "true").schema(user_info_schema).csv(str(raw_info_path))
    df_train = spark.read.option("header", "true").schema(train_schema).csv(str(raw_train_path))

    # 2. Write Bronze Parquet Data Lake (partitioned by month for user_log)
    bronze_log_dir = bronze_dir / "user_log"
    bronze_info_dir = bronze_dir / "user_info"
    bronze_train_dir = bronze_dir / "train_labels"

    t_write = time.time()
    logger.info("Writing Bronze user_log Parquet partitioned by month -> %s", bronze_log_dir)
    (
        df_log.repartition("month")
        .write.mode("overwrite")
        .partitionBy("month")
        .parquet(str(bronze_log_dir))
    )
    df_info.write.mode("overwrite").parquet(str(bronze_info_dir))
    df_train.write.mode("overwrite").parquet(str(bronze_train_dir))
    logger.info("Bronze Parquet write completed in %.2fs", time.time() - t_write)

    # 3. Audit Bronze Lake row counts, partition sizes & compression ratio
    df_log_b = spark.read.parquet(str(bronze_log_dir))
    df_info_b = spark.read.parquet(str(bronze_info_dir))
    df_train_b = spark.read.parquet(str(bronze_train_dir))

    log_rows = df_log_b.count()
    info_rows = df_info_b.count()
    train_rows = df_train_b.count()

    month_counts_rows = (
        df_log_b.groupBy("month")
        .agg(F.count("*").alias("rows"))
        .orderBy("month")
        .collect()
    )
    partition_stats = []
    for r in month_counts_rows:
        m = int(r["month"])
        pdir = bronze_log_dir / f"month={m}"
        sz = folder_size_bytes(pdir) if pdir.exists() else 0
        partition_stats.append({
            "month": m,
            "partition_dir": f"month={m}",
            "row_count": int(r["rows"]),
            "size_bytes": sz,
            "size_mb": round(sz / (1024 * 1024), 2),
        })

    raw_log_bytes = raw_log_path.stat().st_size
    bronze_log_bytes = folder_size_bytes(bronze_log_dir)
    compression_ratio = round(raw_log_bytes / max(bronze_log_bytes, 1), 2)
    space_saving_pct = round((1.0 - bronze_log_bytes / max(raw_log_bytes, 1)) * 100.0, 2)

    logger.info("Bronze rows: user_log=%d | user_info=%d | train_labels=%d", log_rows, info_rows, train_rows)
    logger.info("Compression: raw CSV=%.2f MB -> Bronze Parquet=%.2f MB (%.2fx, %.1f%% reduction)",
                raw_log_bytes / 1e6, bronze_log_bytes / 1e6, compression_ratio, space_saving_pct)

    # 4. Prepare initial MongoDB documents (genuine structured NoSQL collections)
    mongo_cfg = cfg["mongodb"]
    client = MongoClient(mongo_cfg["uri"], serverSelectionTimeoutMS=10000)
    db = client[mongo_cfg["database"]]
    client.admin.command("ping")
    logger.info("Connected to MongoDB at %s | DB: %s", mongo_cfg["uri"], mongo_cfg["database"])

    # 4a. Labeled buyer profiles initial load (212,062 documents)
    labeled_users = df_train_b.select("user_id").distinct()
    df_user_init = labeled_users.join(df_info_b, on="user_id", how="left")
    user_pd = df_user_init.toPandas()
    user_col = db[mongo_cfg["collections"]["user_profiles"]]
    user_col.create_index([("user_id", ASCENDING)], unique=True)

    logger.info("Upserting %d initial documents into MongoDB '%s'...",
                len(user_pd), mongo_cfg["collections"]["user_profiles"])
    # Batch replace for clean idempotency
    ops = []
    now_iso = datetime.now(timezone.utc).isoformat()
    import math
    for row in user_pd.itertuples(index=False):
        age_val = None if (row.age_range is None or (isinstance(row.age_range, float) and math.isnan(row.age_range))) else int(row.age_range)
        gen_val = None if (row.gender is None or (isinstance(row.gender, float) and math.isnan(row.gender))) else int(row.gender)
        doc = {
            "user_id": int(row.user_id),
            "age_range_raw": age_val,
            "gender_raw": gen_val,
            "ingested_at_utc": now_iso,
            "stage": "stage1_raw_profile",
        }
        ops.append(ReplaceOne({"user_id": doc["user_id"]}, doc, upsert=True))
        if len(ops) >= 10000:
            user_col.bulk_write(ops, ordered=False)
            ops.clear()
    if ops:
        user_col.bulk_write(ops, ordered=False)

    # 4b. Initial merchant KPIs with embedded monthly traffic arrays (1,993 documents)
    labeled_merchants = df_train_b.select(F.col("merchant_id")).distinct()
    df_m_monthly = (
        df_log_b.join(
            labeled_merchants.withColumnRenamed("merchant_id", "seller_id"),
            on="seller_id",
            how="inner",
        )
        .groupBy("seller_id", "month")
        .agg(
            F.count("*").alias("events"),
            F.sum(F.when(F.col("action_type") == 0, 1).otherwise(0)).alias("clicks"),
            F.sum(F.when(F.col("action_type") == 1, 1).otherwise(0)).alias("carts"),
            F.sum(F.when(F.col("action_type") == 2, 1).otherwise(0)).alias("buys"),
            F.sum(F.when(F.col("action_type") == 3, 1).otherwise(0)).alias("favs"),
        )
        .orderBy("seller_id", "month")
    )
    m_monthly_pd = df_m_monthly.toPandas()
    merchant_col = db[mongo_cfg["collections"]["merchant_kpis"]]
    merchant_col.create_index([("merchant_id", ASCENDING)], unique=True)

    merchant_docs = []
    for mid, grp in m_monthly_pd.groupby("seller_id"):
        monthly_arr = [
            {
                "month": int(r.month),
                "events": int(r.events),
                "clicks": int(r.clicks),
                "carts": int(r.carts),
                "buys": int(r.buys),
                "favs": int(r.favs),
            }
            for r in grp.itertuples(index=False)
        ]
        merchant_docs.append(
            ReplaceOne(
                {"merchant_id": int(mid)},
                {
                    "merchant_id": int(mid),
                    "total_events_raw": int(grp["events"].sum()),
                    "total_clicks_raw": int(grp["clicks"].sum()),
                    "total_carts_raw": int(grp["carts"].sum()),
                    "total_buys_raw": int(grp["buys"].sum()),
                    "total_favs_raw": int(grp["favs"].sum()),
                    "monthly_traffic": monthly_arr,
                    "ingested_at_utc": now_iso,
                    "stage": "stage1_ingested",
                },
                upsert=True,
            )
        )
    if merchant_docs:
        merchant_col.bulk_write(merchant_docs, ordered=False)
    logger.info("Upserted %d merchant documents (with embedded monthly_traffic arrays) into '%s'",
                len(merchant_docs), mongo_cfg["collections"]["merchant_kpis"])

    elapsed = round(time.time() - t0, 2)
    audit = {
        "stage": "stage1_ingestion",
        "executed_at_utc": now_iso,
        "spark_version": spark.version,
        "spark_master": spark.sparkContext.master,
        "parquet_compression": cfg["spark"]["parquet_compression"],
        "source_archive_sha256": download_manifest.get("archive_sha256", "unknown"),
        "row_counts": {
            "user_log_raw": int(log_rows),
            "user_info_raw": int(info_rows),
            "train_labels_raw": int(train_rows),
            "distinct_labeled_buyers": int(len(user_pd)),
            "distinct_labeled_merchants": int(len(merchant_docs)),
        },
        "storage_comparison": {
            "raw_user_log_csv_bytes": int(raw_log_bytes),
            "raw_user_log_csv_mb": round(raw_log_bytes / (1024 * 1024), 2),
            "bronze_user_log_parquet_bytes": int(bronze_log_bytes),
            "bronze_user_log_parquet_mb": round(bronze_log_bytes / (1024 * 1024), 2),
            "compression_ratio_x": compression_ratio,
            "space_saving_pct": space_saving_pct,
        },
        "bronze_partitions": partition_stats,
        "mongodb_stage1_counts": {
            "user_profiles": int(user_col.count_documents({})),
            "merchant_kpis": int(merchant_col.count_documents({})),
        },
        "elapsed_seconds": elapsed,
    }

    runs_col = db[mongo_cfg["collections"]["pipeline_runs"]]
    runs_col.replace_one({"stage": "stage1_ingestion"}, audit, upsert=True)

    out_path = metrics_dir / "stage1_storage_audit.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    logger.info("Stage 1 completed successfully in %.2fs. Audit saved to %s", elapsed, out_path)
    client.close()
    spark.stop()


if __name__ == "__main__":
    main()
