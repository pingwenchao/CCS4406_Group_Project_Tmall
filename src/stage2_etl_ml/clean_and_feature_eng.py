"""Stage 2A: Automated PySpark Data Cleansing & 35-Feature Multi-Table Engineering."""

from __future__ import annotations

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pymongo import MongoClient
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType

from src.utils.config_loader import load_config
from src.utils.spark_session import get_spark


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("stage2_etl")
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
    bronze_dir: Path = cfg["abs_paths"]["bronze_dir"]
    silver_dir: Path = cfg["abs_paths"]["silver_dir"]
    gold_dir: Path = cfg["abs_paths"]["gold_dir"]
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    logs_dir: Path = cfg["abs_paths"]["logs_dir"]
    metrics_dir.mkdir(parents=True, exist_ok=True)

    logger = setup_logger(logs_dir / "stage2_etl.log")
    t0 = time.time()
    logger.info("Starting Stage 2A: PySpark Advanced Data Cleansing & Multi-Table Feature Engineering")

    spark = get_spark("CCS4406_Stage2A_ETL_Features", cfg)
    cutoff_mmdd = str(cfg["modeling"]["cutoff_mmdd"])
    ref_year = int(cfg["modeling"]["reference_year"])

    # Load Bronze Parquet tables
    df_log = spark.read.parquet(str(bronze_dir / "user_log"))
    df_info = spark.read.parquet(str(bronze_dir / "user_info"))
    df_train = spark.read.parquet(str(bronze_dir / "train_labels"))

    # 1. Comprehensive Data Quality Audit across ALL columns
    raw_log_count = df_log.count()
    log_nulls = df_log.select([
        F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias(c)
        for c in ["user_id", "item_id", "cat_id", "seller_id", "brand_id", "time_stamp", "action_type"]
    ]).collect()[0].asDict()
    log_nulls = {k: int(v or 0) for k, v in log_nulls.items()}

    invalid_action_rows = df_log.filter(~F.col("action_type").isin(0, 1, 2, 3)).count()
    late_events_df = df_log.filter(F.col("time_stamp") > cutoff_mmdd)
    late_event_count = late_events_df.count()
    late_action_dist = {
        str(r["action_type"]): int(r["count"])
        for r in late_events_df.groupBy("action_type").count().collect()
    }

    # Exact duplicate row quantification (retained intentionally — no event_id/timestamp finer than day)
    distinct_log_rows = df_log.select(
        "user_id", "item_id", "cat_id", "seller_id", "brand_id", "time_stamp", "action_type"
    ).distinct().count()
    exact_duplicate_rows = raw_log_count - distinct_log_rows
    exact_duplicate_pct = round(exact_duplicate_rows * 100.0 / max(raw_log_count, 1), 2)

    # Audit user_info
    info_raw_count = df_info.count()
    info_audit_row = df_info.select(
        F.sum(F.when(F.col("age_range").isNull(), 1).otherwise(0)).alias("age_null"),
        F.sum(F.when(F.col("age_range") == 0, 1).otherwise(0)).alias("age_zero_unknown"),
        F.sum(F.when(F.col("gender").isNull(), 1).otherwise(0)).alias("gender_null"),
        F.sum(F.when(F.col("gender") == 2, 1).otherwise(0)).alias("gender_two_unknown"),
    ).collect()[0].asDict()
    info_audit = {k: int(v or 0) for k, v in info_audit_row.items()}

    # Audit train_labels
    train_raw_count = df_train.count()
    train_distinct_pairs = df_train.select("user_id", "merchant_id").distinct().count()
    train_pos = df_train.filter(F.col("label") == 1).count()
    train_neg = df_train.filter(F.col("label") == 0).count()
    train_other = train_raw_count - train_pos - train_neg
    assert train_raw_count == train_distinct_pairs, "Duplicate (user_id, merchant_id) keys found!"
    assert train_other == 0, f"Unexpected non-binary labels found: {train_other}"

    logger.info("Audit user_log: raw=%d | late(>1111)=%d | missing_brand=%d | invalid_action=%d | exact_dups=%d (%.2f%%)",
                raw_log_count, late_event_count, log_nulls["brand_id"], invalid_action_rows,
                exact_duplicate_rows, exact_duplicate_pct)
    logger.info("Audit user_info: rows=%d | age_null=%d | age_0=%d | gender_null=%d | gender_2=%d",
                info_raw_count, info_audit["age_null"], info_audit["age_zero_unknown"],
                info_audit["gender_null"], info_audit["gender_two_unknown"])

    # 2. Clean and write Silver Parquet layer
    cutoff_date_expr = F.to_date(F.lit(f"{ref_year}{cutoff_mmdd}"), "yyyyMMdd")
    df_log_clean = (
        df_log.filter(F.col("time_stamp") <= cutoff_mmdd)
        .filter(F.col("action_type").isin(0, 1, 2, 3))
        .withColumnRenamed("seller_id", "merchant_id")
        .withColumn("is_brand_missing", F.when(F.col("brand_id").isNull(), 1).otherwise(0).cast(IntegerType()))
        .withColumn("event_date", F.to_date(F.concat(F.lit(str(ref_year)), F.col("time_stamp")), "yyyyMMdd"))
        .withColumn("event_day_num", F.dayofyear(F.col("event_date")).cast(IntegerType()))
        .withColumn("days_before_d11", F.datediff(cutoff_date_expr, F.col("event_date")).cast(IntegerType()))
        .withColumn("is_double11", F.when(F.col("time_stamp") == cutoff_mmdd, 1).otherwise(0).cast(IntegerType()))
    )

    silver_log_dir = silver_dir / "user_log_clean"
    logger.info("Writing Silver user_log_clean Parquet partitioned by month -> %s", silver_log_dir)
    (
        df_log_clean.repartition("month")
        .write.mode("overwrite")
        .partitionBy("month")
        .parquet(str(silver_log_dir))
    )

    df_info_clean = (
        df_info.dropDuplicates(["user_id"])
        .withColumn("age_range_clean", F.when(F.col("age_range").isNull() | (F.col("age_range") < 0) | (F.col("age_range") > 8), 0).otherwise(F.col("age_range")).cast(IntegerType()))
        .withColumn("gender_clean", F.when(F.col("gender").isNull() | (~F.col("gender").isin(0, 1, 2)), 2).otherwise(F.col("gender")).cast(IntegerType()))
        .withColumn(
            "has_demographic_info",
            F.when((F.col("age_range_clean") > 0) | (F.col("gender_clean").isin(0, 1)), 1).otherwise(0).cast(IntegerType()),
        )
        .select("user_id", "age_range_clean", "gender_clean", "has_demographic_info")
    )
    silver_info_dir = silver_dir / "user_info_clean"
    df_info_clean.write.mode("overwrite").parquet(str(silver_info_dir))

    # Reload cleaned Silver Parquet for deterministic feature builds
    events = spark.read.parquet(str(silver_log_dir))
    info_clean = spark.read.parquet(str(silver_info_dir))

    retained_log_count = events.count()
    action_totals_row = events.agg(
        F.sum(F.when(F.col("action_type") == 0, 1).otherwise(0)).alias("clicks"),
        F.sum(F.when(F.col("action_type") == 1, 1).otherwise(0)).alias("carts"),
        F.sum(F.when(F.col("action_type") == 2, 1).otherwise(0)).alias("buys"),
        F.sum(F.when(F.col("action_type") == 3, 1).otherwise(0)).alias("favs"),
        F.min("event_date").alias("min_date"),
        F.max("event_date").alias("max_date"),
    ).collect()[0]

    # Monthly platform funnel (for dashboard & Figure 2)
    df_monthly_funnel = (
        events.groupBy("month")
        .agg(
            F.count("*").alias("total_events"),
            F.sum(F.when(F.col("action_type") == 0, 1).otherwise(0)).alias("clicks"),
            F.sum(F.when(F.col("action_type") == 1, 1).otherwise(0)).alias("carts"),
            F.sum(F.when(F.col("action_type") == 2, 1).otherwise(0)).alias("buys"),
            F.sum(F.when(F.col("action_type") == 3, 1).otherwise(0)).alias("favs"),
        )
        .orderBy("month")
    )
    df_monthly_funnel.write.mode("overwrite").parquet(str(gold_dir / "monthly_funnel"))
    monthly_funnel_pd = df_monthly_funnel.toPandas()
    monthly_funnel_pd.to_csv(metrics_dir / "monthly_funnel.csv", index=False)

    # 3. Multi-Table Feature Engineering via PySpark SQL (35 features)
    logger.info("Computing multi-table features (buyer + merchant + pair + ratios + demographics)...")
    events.createOrReplaceTempView("events")
    df_train.createOrReplaceTempView("labels")
    info_clean.createOrReplaceTempView("user_info_clean")

    # Buyer-level features (9) — scoped to labeled buyers using semi-join
    df_buyer_feats = spark.sql("""
        SELECT
            e.user_id,
            COUNT(*) AS u_total_events,
            SUM(CASE WHEN e.action_type = 0 THEN 1 ELSE 0 END) AS u_clicks,
            SUM(CASE WHEN e.action_type = 1 THEN 1 ELSE 0 END) AS u_carts,
            SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS u_buys,
            SUM(CASE WHEN e.action_type = 3 THEN 1 ELSE 0 END) AS u_favs,
            COUNT(DISTINCT e.event_day_num) AS u_active_days,
            COUNT(DISTINCT e.merchant_id) AS u_distinct_merchants,
            COUNT(DISTINCT CASE WHEN e.action_type = 2 THEN e.merchant_id END) AS u_distinct_bought_merchants,
            CAST(SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS DOUBLE) / GREATEST(COUNT(*), 1) AS u_buy_to_event_ratio
        FROM events e
        LEFT SEMI JOIN (SELECT DISTINCT user_id FROM labels) lu
          ON e.user_id = lu.user_id
        GROUP BY e.user_id
    """)

    # Merchant-level features (6) — full pre-cutoff log matching batch post-festival decision
    df_merchant_feats = spark.sql("""
        SELECT
            e.merchant_id,
            COUNT(*) AS m_total_events,
            SUM(CASE WHEN e.action_type = 0 THEN 1 ELSE 0 END) AS m_clicks,
            SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS m_buys,
            SUM(CASE WHEN e.action_type = 3 THEN 1 ELSE 0 END) AS m_favs,
            COUNT(DISTINCT e.user_id) AS m_distinct_buyers,
            CAST(SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS DOUBLE) / GREATEST(COUNT(*), 1) AS m_buy_to_event_ratio
        FROM events e
        LEFT SEMI JOIN (SELECT DISTINCT merchant_id FROM labels) lm
          ON e.merchant_id = lm.merchant_id
        GROUP BY e.merchant_id
    """)

    # Pair-level features (14) — fixes sentinel value distortion with explicit um_has_prior_touch flag!
    df_pair_feats = spark.sql("""
        SELECT
            e.user_id,
            e.merchant_id,
            COUNT(*) AS um_total_events,
            SUM(CASE WHEN e.action_type = 0 THEN 1 ELSE 0 END) AS um_clicks,
            SUM(CASE WHEN e.action_type = 1 THEN 1 ELSE 0 END) AS um_carts,
            SUM(CASE WHEN e.action_type = 2 THEN 1 ELSE 0 END) AS um_buys,
            SUM(CASE WHEN e.action_type = 3 THEN 1 ELSE 0 END) AS um_favs,
            COUNT(DISTINCT e.item_id) AS um_distinct_items,
            COUNT(DISTINCT e.cat_id) AS um_distinct_cats,
            COUNT(DISTINCT CASE WHEN e.brand_id IS NOT NULL THEN e.brand_id END) AS um_distinct_known_brands,
            COUNT(DISTINCT e.event_day_num) AS um_active_days,
            (MAX(e.event_day_num) - MIN(e.event_day_num)) AS um_span_days,
            SUM(CASE WHEN e.is_double11 = 0 THEN 1 ELSE 0 END) AS um_pre_d11_events,
            SUM(CASE WHEN e.is_double11 = 1 THEN 1 ELSE 0 END) AS um_d11_events,
            CASE WHEN MIN(CASE WHEN e.is_double11 = 0 THEN e.days_before_d11 END) IS NOT NULL
                 THEN 1 ELSE 0 END AS um_has_prior_touch,
            COALESCE(MIN(CASE WHEN e.is_double11 = 0 THEN e.days_before_d11 END), 0) AS um_recency_days
        FROM events e
        LEFT SEMI JOIN labels l
          ON e.user_id = l.user_id AND e.merchant_id = l.merchant_id
        GROUP BY e.user_id, e.merchant_id
    """)

    # Combine all tables + compute 4 behavioral affinity ratios + join cleaned demographics
    df_gold = (
        df_train
        .join(df_pair_feats, on=["user_id", "merchant_id"], how="left")
        .join(df_buyer_feats, on="user_id", how="left")
        .join(F.broadcast(df_merchant_feats), on="merchant_id", how="left")
        .join(info_clean, on="user_id", how="left")
        .withColumn("age_range_clean", F.coalesce(F.col("age_range_clean"), F.lit(0)).cast(IntegerType()))
        .withColumn("gender_clean", F.coalesce(F.col("gender_clean"), F.lit(2)).cast(IntegerType()))
        .withColumn("has_demographic_info", F.coalesce(F.col("has_demographic_info"), F.lit(0)).cast(IntegerType()))
        .withColumn("um_share_of_u_events", F.col("um_total_events") / F.greatest(F.col("u_total_events"), F.lit(1)))
        .withColumn("um_share_of_u_buys", F.col("um_buys") / F.greatest(F.col("u_buys"), F.lit(1)))
        .withColumn("um_click_share", F.col("um_clicks") / F.greatest(F.col("um_total_events"), F.lit(1)))
        .withColumn("um_d11_event_share", F.col("um_d11_events") / F.greatest(F.col("um_total_events"), F.lit(1)))
    )

    feature_cols = [
        # Buyer (9)
        "u_total_events", "u_clicks", "u_carts", "u_buys", "u_favs",
        "u_active_days", "u_distinct_merchants", "u_distinct_bought_merchants", "u_buy_to_event_ratio",
        # Merchant (6)
        "m_total_events", "m_clicks", "m_buys", "m_favs", "m_distinct_buyers", "m_buy_to_event_ratio",
        # Pair (14)
        "um_total_events", "um_clicks", "um_carts", "um_buys", "um_favs",
        "um_distinct_items", "um_distinct_cats", "um_distinct_known_brands",
        "um_active_days", "um_span_days", "um_pre_d11_events", "um_d11_events",
        "um_has_prior_touch", "um_recency_days",
        # Affinity ratios (4)
        "um_share_of_u_events", "um_share_of_u_buys", "um_click_share", "um_d11_event_share",
        # Demographics (3)
        "age_range_clean", "gender_clean", "has_demographic_info",
    ]
    # Note: 9 + 6 + 14 + 4 + 3 = 36 features (33 behavioral + 3 demographic)

    gold_pair_dir = gold_dir / "pair_features"
    logger.info("Writing Gold pair_features Parquet (%d features) -> %s", len(feature_cols), gold_pair_dir)
    df_gold.write.mode("overwrite").parquet(str(gold_pair_dir))

    # Reload and strictly validate 0 nulls / NaNs / row completeness
    df_gold_check = spark.read.parquet(str(gold_pair_dir))
    gold_rows = df_gold_check.count()
    assert gold_rows == train_raw_count, f"Gold row count mismatch: {gold_rows} vs {train_raw_count}"
    null_checks = df_gold_check.select([
        F.sum(F.when(F.col(c).isNull() | F.isnan(F.col(c).cast("double")), 1).otherwise(0)).alias(c)
        for c in feature_cols
    ]).collect()[0].asDict()
    total_feature_nulls = sum(int(v or 0) for v in null_checks.values())
    assert total_feature_nulls == 0, f"Found nulls/NaNs in gold features: {null_checks}"

    # Check how many labeled pairs have demographic info
    demo_cov = df_gold_check.agg(F.mean("has_demographic_info").alias("cov")).collect()[0]["cov"]

    elapsed = round(time.time() - t0, 2)
    audit = {
        "stage": "stage2a_etl_features",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "user_log_audit": {
            "raw_row_count": int(raw_log_count),
            "null_counts_by_column": log_nulls,
            "invalid_action_type_rows": int(invalid_action_rows),
            "late_events_post_1111_excluded": int(late_event_count),
            "late_events_action_dist": late_action_dist,
            "exact_duplicate_rows_retained": int(exact_duplicate_rows),
            "exact_duplicate_pct": exact_duplicate_pct,
            "retained_row_count": int(retained_log_count),
            "date_range_min": str(action_totals_row["min_date"]),
            "date_range_max": str(action_totals_row["max_date"]),
            "action_totals_retained": {
                "clicks_0": int(action_totals_row["clicks"]),
                "carts_1": int(action_totals_row["carts"]),
                "purchases_2": int(action_totals_row["buys"]),
                "favourites_3": int(action_totals_row["favs"]),
            },
        },
        "user_info_audit": {
            "raw_row_count": int(info_raw_count),
            **info_audit,
            "labeled_pair_demographic_coverage_pct": round(float(demo_cov) * 100.0, 2),
        },
        "train_labels_audit": {
            "row_count": int(train_raw_count),
            "distinct_pairs": int(train_distinct_pairs),
            "positive_repeats": int(train_pos),
            "negative_non_repeats": int(train_neg),
            "positive_rate_pct": round(train_pos * 100.0 / max(train_raw_count, 1), 2),
        },
        "gold_features": {
            "row_count": int(gold_rows),
            "feature_count": len(feature_cols),
            "feature_columns": feature_cols,
            "total_null_or_nan_values": int(total_feature_nulls),
        },
        "elapsed_seconds": elapsed,
    }

    audit_path = metrics_dir / "data_quality_audit.json"
    with audit_path.open("w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    # Update MongoDB pipeline_runs
    mongo_cfg = cfg["mongodb"]
    client = MongoClient(mongo_cfg["uri"], serverSelectionTimeoutMS=10000)
    db = client[mongo_cfg["database"]]
    db[mongo_cfg["collections"]["pipeline_runs"]].replace_one(
        {"stage": "stage2a_etl_features"}, audit, upsert=True
    )
    client.close()

    logger.info("Stage 2A completed in %.2fs | Gold rows=%d | Features=%d | Nulls=0",
                elapsed, gold_rows, len(feature_cols))
    spark.stop()


if __name__ == "__main__":
    main()
