# Runs the entire CCS4406 Tmall Big Data Analytics pipeline end-to-end
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

. (Join-Path $PSScriptRoot "setup_env.ps1")
& (Join-Path $PSScriptRoot "start_mongodb.ps1")

$Py = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

Write-Host "`n=== [1/5] Downloading / Verifying Kaggle Dataset ===" -ForegroundColor Cyan
& $Py -m src.stage1_ingestion.download_dataset

Write-Host "`n=== [2/5] Stage 1: PySpark Ingestion -> Bronze Parquet & MongoDB ===" -ForegroundColor Cyan
& $Py -m src.stage1_ingestion.ingest_to_lake_and_mongo

Write-Host "`n=== [3/5] Stage 2A: PySpark Cleansing & Feature Engineering ===" -ForegroundColor Cyan
& $Py -m src.stage2_etl_ml.clean_and_feature_eng

Write-Host "`n=== [4/5] Stage 2B: Spark MLlib Modeling, Evaluation & MongoDB Publish ===" -ForegroundColor Cyan
& $Py -m src.stage2_etl_ml.train_and_evaluate_ml

Write-Host "`n=== [5/5] Generating Publication-Grade 300-DPI Charts ===" -ForegroundColor Cyan
& $Py -m src.stage2_etl_ml.generate_charts

Write-Host "`n[SUCCESS] Pipeline complete! Launch dashboard with:" -ForegroundColor Green
Write-Host "  .venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py" -ForegroundColor Yellow
