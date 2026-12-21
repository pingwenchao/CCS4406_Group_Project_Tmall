#!/usr/bin/env bash
set -euo pipefail

# Cross-platform Linux / Google Colab / Cloud VM runner for CCS4406 Tmall Pipeline
# Requires: Java 17 (JAVA_HOME set), Python 3.10–3.12, and MONGODB_URI exported (or local mongod on 127.0.0.1:27017)

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=== [1/5] Downloading / Verifying Kaggle Dataset (SHA-256) ==="
python -m src.stage1_ingestion.download_dataset

echo "=== [2/5] Stage 1: PySpark Ingestion -> Bronze Parquet & MongoDB ==="
python -m src.stage1_ingestion.ingest_to_lake_and_mongo

echo "=== [3/5] Stage 2A: PySpark Cleansing & 36-Feature Engineering ==="
python -m src.stage2_etl_ml.clean_and_feature_eng

echo "=== [4/5] Stage 2B: Spark MLlib Modeling, Evaluation & MongoDB Publish ==="
python -m src.stage2_etl_ml.train_and_evaluate_ml

echo "=== [5/5] Generating Publication-Grade 300-DPI Charts ==="
python -m src.stage2_etl_ml.generate_charts

echo ""
echo "[SUCCESS] Cloud pipeline complete! Launch dashboard with:"
echo "  streamlit run src/stage3_dashboard/app.py --server.port 8501 --server.address 0.0.0.0"
