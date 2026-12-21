"""Reusable Apache Spark session factory tuned for local Windows execution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.utils.config_loader import ensure_portable_env, load_config


def get_spark(app_name: str = "CCS4406_Tmall_Analytics", cfg: dict[str, Any] | None = None):
    """Create and configure a SparkSession using portable JDK 17 and Hadoop 3.3.6."""
    ensure_portable_env()
    if cfg is None:
        cfg = load_config()

    from pyspark.sql import SparkSession

    spark_cfg = cfg["spark"]
    spark_tmp: Path = cfg["abs_paths"]["spark_tmp_dir"]
    spark_tmp.mkdir(parents=True, exist_ok=True)
    hadoop_dir = Path(cfg["project_root"]) / ".tools" / "hadoop"

    hadoop_posix = hadoop_dir.as_posix()
    builder = (
        SparkSession.builder.appName(app_name)
        .master(spark_cfg["master"])
        .config("spark.driver.memory", spark_cfg["driver_memory"])
        .config("spark.sql.shuffle.partitions", str(spark_cfg["shuffle_partitions"]))
        .config("spark.sql.parquet.compression.codec", spark_cfg["parquet_compression"])
        .config("spark.local.dir", str(spark_tmp))
        .config("spark.ui.enabled", str(spark_cfg.get("ui_enabled", True)).lower())
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.driver.extraJavaOptions", f"-Djava.library.path={hadoop_posix}/bin -Dhadoop.home.dir={hadoop_posix}")
        .config("spark.driver.extraLibraryPath", f"{hadoop_posix}/bin")
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
    )

    spark = builder.getOrCreate()
    # Explicitly load hadoop.dll into the JVM on Windows so NativeIO$Windows.access0 never fails
    try:
        dll_path = hadoop_dir / "bin" / "hadoop.dll"
        if dll_path.exists():
            spark.sparkContext._jvm.java.lang.System.load(str(dll_path))
    except Exception:
        pass
    spark.sparkContext.setLogLevel("WARN")
    return spark
