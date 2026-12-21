"""Configuration loader and portable Windows Big Data environment bootstrapper."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "pipeline_config.yaml"


def load_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["project_root"] = str(PROJECT_ROOT)

    # Environment variable overrides for MongoDB Atlas, Google Colab & Cloud VMs
    mongo_uri = os.environ.get("MONGODB_URI")
    if mongo_uri:
        cfg["mongodb"]["uri"] = mongo_uri
    mongo_db = os.environ.get("MONGODB_DB")
    if mongo_db:
        cfg["mongodb"]["database"] = mongo_db
    spark_master = os.environ.get("SPARK_MASTER")
    if spark_master:
        cfg["spark"]["master"] = spark_master
    spark_mem = os.environ.get("SPARK_DRIVER_MEMORY")
    if spark_mem:
        cfg["spark"]["driver_memory"] = spark_mem

    # Resolve absolute paths alongside relative paths
    resolved_paths: dict[str, Path] = {}
    for key, rel in cfg["paths"].items():
        p = PROJECT_ROOT / rel
        resolved_paths[key] = p
    cfg["abs_paths"] = resolved_paths
    return cfg


def ensure_portable_env() -> dict[str, str]:
    """Point JAVA_HOME, HADOOP_HOME, and PYSPARK_PYTHON to project-local tools on Windows."""
    applied: dict[str, str] = {}
    if sys.platform != "win32":
        # On Linux / Google Colab / Cloud VMs, use system Java 17 and active Python
        os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
        os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
        applied["PYSPARK_PYTHON"] = os.environ["PYSPARK_PYTHON"]
        return applied

    jdk17_dir = PROJECT_ROOT / ".tools" / "jdk17"
    hadoop_dir = PROJECT_ROOT / ".tools" / "hadoop"
    venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"

    if (jdk17_dir / "bin" / "java.exe").exists():
        os.environ["JAVA_HOME"] = str(jdk17_dir)
        applied["JAVA_HOME"] = str(jdk17_dir)

    if (hadoop_dir / "bin" / "winutils.exe").exists():
        os.environ["HADOOP_HOME"] = str(hadoop_dir)
        os.environ["hadoop.home.dir"] = str(hadoop_dir)
        applied["HADOOP_HOME"] = str(hadoop_dir)

    if venv_python.exists():
        os.environ["PYSPARK_PYTHON"] = str(venv_python)
        os.environ["PYSPARK_DRIVER_PYTHON"] = str(venv_python)
        applied["PYSPARK_PYTHON"] = str(venv_python)

    # Prepend portable bin folders to PATH so JVM and Hadoop DLLs resolve reliably
    extra_bins = [
        str(jdk17_dir / "bin"),
        str(hadoop_dir / "bin"),
    ]
    current_path = os.environ.get("PATH", "")
    new_parts = [p for p in extra_bins if Path(p).exists() and p not in current_path]
    if new_parts:
        os.environ["PATH"] = os.pathsep.join(new_parts + [current_path])

    # Avoid Spark Hadoop security lookup warnings on Windows
    os.environ.setdefault("HADOOP_USER_NAME", "ccs4406")
    return applied
