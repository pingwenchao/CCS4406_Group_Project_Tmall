# CCS4406 Big Data Analytics — Group Project
## Predicting Repeat Purchases After Tmall's Double 11
**End-to-End Pipeline: Medallion Parquet Data Lake + MongoDB 7.0 + Apache Spark 3.5 (PySpark SQL & MLlib) + Live Streamlit BI Dashboard**

Universiti Putra Malaysia (UPM) — Faculty of Computer Science and Information Technology  
Course: **CCS4406: Big Data Analytics** | Deadline: **3 January 2027, 5:00 PM**

---

## Project Architecture

```text
Kaggle ZIP (SHA-256 verified)
   │
   ▼
Stage 1 — PySpark Ingestion (explicit StructType schemas)
   ├──► Medallion Bronze Parquet Lake (partitioned by month, Snappy compressed)
   └──► MongoDB 7.0 (ccs4406_tmall_analytics): initial user_profiles, merchant_kpis, pipeline_runs
   │
   ▼
Stage 2A — PySpark Advanced Data Cleansing & Multi-Table Feature Engineering
   ├──► Full column null/duplicate/leakage audit (46 post-Nov-11 clicks excluded)
   ├──► Silver Cleaned Parquet Lake (partitioned by month, user_info demographics cleaned)
   └──► Gold Feature Matrix (260,864 pairs × 36 features, 0 nulls/NaNs)
   │
   ▼
Stage 2B — Spark MLlib Modeling, Evaluation & Unsupervised Segmentation
   ├──► Buyer-disjoint 60/20/20 split (zero buyer leakage)
   ├──► LogisticRegression, RandomForestClassifier, GBTClassifier + Demographic Ablation
   ├──► 1,000× Buyer-level Bootstrap 95% CI & Within-Store Quota Lift (≥50 test pairs)
   ├──► Spark MLlib K-Means buyer segmentation (K=2..6)
   └──► Publishes all 5 indexed MongoDB collections + Gold Parquet scores
   │
   ▼
Stage 3 — Live Interactive Executive BI Dashboard (Streamlit + Plotly + pymongo)
   ├──► Tab 1: Campaign Capacity & Interactive ROI Break-Even Planner
   ├──► Tab 2: K-Means Customer Personas & Playbooks
   ├──► Tab 3: Merchant-Level Drill-Down (embedded MongoDB monthly traffic arrays)
   ├──► Tab 4: PR/ROC Curves, Threshold Explorer, Ablation & Feature Importance
   ├──► Tab 5: Single-Pair Live Lookup & What-If Sensitivity Simulator
   └──► Tab 6: Pipeline Audit, Partition Compression & Privacy Governance
```

---

## Repository Structure

```text
CCS4406_Group_Project_Tmall/
├── config/pipeline_config.yaml          # Centralized paths, MongoDB & Spark config
├── scripts/
│   ├── setup_env.ps1                    # Configures portable JDK 17, Hadoop winutils, venv
│   ├── start_mongodb.ps1                # Starts local MongoDB 7.0 on 127.0.0.1:27017
│   ├── stop_mongodb.ps1                 # Cleanly shuts down MongoDB
│   └── run_all.ps1                      # One-command full pipeline execution
├── src/
│   ├── utils/
│   │   ├── config_loader.py             # Config & portable runtime env injector
│   │   └── spark_session.py             # Tuned SparkSession factory
│   ├── stage1_ingestion/
│   │   ├── download_dataset.py          # Fresh Kaggle download + SHA-256 manifest
│   │   └── ingest_to_lake_and_mongo.py  # PySpark -> Bronze Parquet + MongoDB
│   ├── stage2_etl_ml/
│   │   ├── clean_and_feature_eng.py     # Data quality audit + Silver/Gold ETL
│   │   ├── train_and_evaluate_ml.py     # Spark MLlib LR/RF/GBT/KMeans + MongoDB publish
│   │   └── generate_charts.py           # Generates 6 publication-grade 300-DPI PNGs
│   └── stage3_dashboard/
│       └── app.py                       # Live Streamlit + Plotly + MongoDB BI dashboard
├── outputs/
│   ├── figures/                         # 6 300-DPI figures + screenshots/
│   └── metrics/                         # JSON/CSV audit & model metrics artifacts
├── report/
│   ├── build_report.py                  # Auto-generates Word report from live metrics
│   └── CCS4406_Group_Project_Report.docx
├── presentation/
│   ├── build_slides.py                  # Auto-generates 12-slide 16:9 PPTX w/ speaker notes
│   ├── CCS4406_Group_Project_Presentation.pptx
│   └── Presentation_Script_15min.md     # 15-min presentation outline, demo runbook & Q&A
├── docker-compose.yml                   # Optional Docker MongoDB 7 + Mongo Express setup
├── requirements.txt                     # Pinned Python 3.12 dependencies
└── .gitignore                           # Excludes raw data, .venv, .tools, models, logs
```

---

## Reproducibility Guide (Windows)

### Prerequisites
- Python **3.12** (PySpark 3.5.4 and PyArrow 17.0.0 require Python 3.9–3.12)
- Portable **Temurin JDK 17** in `.tools/jdk17` (Java 23 is not compatible with Spark 3.5)
- Hadoop 3.3.6 `winutils.exe` & `hadoop.dll` in `.tools/hadoop/bin`
- **MongoDB 7.0** binary in `.tools/mongodb/bin` (or run `docker compose up -d`)

### Quick Start
```powershell
# 1. Create Python 3.12 virtual environment & install pinned packages
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 2. Run the entire end-to-end pipeline (download -> Stage 1 -> Stage 2A -> Stage 2B -> Charts)
.\scripts\run_all.ps1

# 3. Launch the live interactive dashboard
.\.venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py
```

### Verify MongoDB Collections
```powershell
mongosh "mongodb://127.0.0.1:27017/ccs4406_tmall_analytics" --eval "
  db.getCollectionNames().forEach(c => print(c, db[c].countDocuments({})))
"
```

### Regenerate Technical Report
```powershell
.\.venv\Scripts\python.exe report\build_report.py
```

---

## Dataset Attribution
- **Original Source:** Alibaba Tianchi — *IJCAI-15 Repeat Buyers Prediction Competition* (`https://tianchi.aliyun.com/dataset/42`)
- **Public Mirror:** Kaggle `siddikaatiya/tmall-tianchi4` (`https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4`)
- Raw archives and `.tools/` are excluded from Git via `.gitignore` for compliance and repository cleanliness. Download integrity is recorded via SHA-256 in `outputs/metrics/download_manifest.json`.
