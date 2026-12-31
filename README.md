# CCS4406 Big Data Analytics — Group Project
## Predicting Repeat Purchases After Tmall's Double 11
**End-to-End Pipeline: Medallion Parquet Data Lake + MongoDB 7.0 / Atlas + Apache Spark 3.5 (PySpark SQL & MLlib) + Live Streamlit BI Dashboard**

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/pingwenchao/CCS4406_Group_Project_Tmall/blob/main/notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20Cloud-C83E4D?logo=streamlit&logoColor=white)](https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/)

**Live Cloud Dashboard (MongoDB Atlas Connected):** https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/

Universiti Putra Malaysia (UPM) — Faculty of Computer Science and Information Technology  
Course: **CCS4406: Big Data Analytics** | **Group 8** | Lecturer: **Dr. Fatin Izzati binti Ramli** | Deadline: **3 January 2027, 5:00 PM**  
**Group 8 Members:** PING WENCHAO (`226969`) · LI JIATONG (`226802`) · SUMAIA ISLAM (`231836`) · PAN ZIHENG (`226922`) · ZHANG JIAQIAN (`227179`)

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
   ├──► Sidebar: True Global Cohort Filter (K-Means Persona) + Live Ranking Model Switcher (GBT / LR / RF)
   ├──► Tab 1: Campaign Capacity, Incremental Attribution ROI & Trade-Off Planner (+ model-aware CSV export)
   ├──► Tab 2: K-Means Customer Personas, Playbooks & Demographic Repeat-Rate Breakdown (Age / Gender)
   ├──► Tab 3: Merchant Scatter Leaderboard, Drill-Down (embedded monthly_traffic[]) & Store CSV Export
   ├──► Tab 4: PR/ROC Curves, Model/Cohort-Aware Threshold Explorer, Ablation & Feature Importance
   ├──► Tab 5: Live Indexed MongoDB Lookup (user_profiles 212k + scored_pairs 52k), Decile Browser & Anchored What-If
   └──► Tab 6: Visual Data Lineage Explorer, Real Raw/Gold Samples, Monthly Funnel, Partition Stats & Live MongoDB Collection/Index Inspector
```

---

## Key Verified Results

- **Storage Compression:** Month-partitioned Snappy Bronze Parquet compressed `user_log_format1.csv` from `1,821.7 MiB` to `475.0 MiB` (`3.84×` compression, `73.9%` saved).
- **MongoDB Atlas Serving Layer:** `5` indexed collections totaling `266,123` live documents (`41.1 / 512 MiB`).
- **Champion Model (`GBTClassifier`):** Val AP `0.1238`, Test AP **`0.1159`**, Test ROC-AUC **`0.6521`**, Brier `0.0547`, F1 `0.1752` (vs. `94.07%` majority-class Accuracy baseline).
- **Operational Lift:** Global Top-10% **`2.34×` Lift** (95% bootstrap CI `2.19×–2.48×`, `23.4%` repeats captured); Within-Store Top-10% **`1.92×` Lift** across `246` eligible stores (`≥50` test pairs).

---

## Repository Structure

```text
CCS4406_Group_Project_Tmall/
├── .streamlit/
│   ├── config.toml                      # Streamlit Cloud theme & server config
│   └── secrets.toml.example             # Template for MONGODB_URI & MONGODB_DB secrets
├── config/pipeline_config.yaml          # Centralized paths, MongoDB & Spark config
├── notebooks/
│   └── CCS4406_Tmall_Colab_Pipeline.ipynb # 24-cell interactive Google Colab pipeline
├── scripts/
│   ├── setup_env.ps1                    # Configures portable JDK 17, Hadoop winutils, venv
│   ├── start_mongodb.ps1                # Starts local MongoDB 7.0 on 127.0.0.1:27017
│   ├── stop_mongodb.ps1                 # Cleanly shuts down MongoDB
│   ├── sync_local_to_atlas.py           # Syncs local MongoDB collections + indexes to Atlas
│   ├── run_all.ps1                      # One-command full pipeline execution (Windows)
│   └── run_all.sh                       # One-command full pipeline execution (Linux / Colab)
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
│   ├── CCS4406_Group_Project_Report.docx
│   └── CCS4406_Group_Project_Report.pdf
├── presentation/
│   ├── build_slides.py                  # Auto-generates clean UPM 12-slide 16:9 PPTX w/ speaker notes
│   ├── build_script_pdfs.py             # Generates pure-black printable PDFs for both 15-min scripts
│   ├── CCS4406_Group_Project_Presentation.pptx
│   ├── CCS4406_Group_Project_Presentation.pdf
│   ├── Presentation_Script_15min.md     # Bilingual EN+ZH 15-min unified script & Q&A
│   ├── Presentation_Script_15min.pdf    # Printable bilingual script PDF
│   ├── Presentation_Script_15min_EN.md  # Pure-English 15-min unified script & Q&A
│   └── Presentation_Script_15min_EN.pdf # Printable pure-English script PDF
├── docker-compose.yml                   # Optional Docker MongoDB 7 + Mongo Express setup
├── requirements.txt                     # Lightweight Streamlit Cloud dashboard deps (Python 3.12–3.14)
├── requirements-pipeline.txt            # Pinned full pipeline deps (Python 3.12 + PySpark 3.5.4)
└── .gitignore                           # Excludes raw data, .venv, .tools, models, logs
```

---

## Reproducibility Guide (Windows)

### Prerequisites
- Python **3.12** (PySpark 3.5.4 and PyArrow 17.0.0 require Python 3.9–3.12)
- Portable **Temurin JDK 17** in `.tools/jdk17` (Java 23 is not compatible with Spark 3.5)
- Hadoop 3.3.6 `winutils.exe` & `hadoop.dll` in `.tools/hadoop/bin`
- **MongoDB 7.0** binary in `.tools/mongodb/bin` (or run `docker compose up -d`)

### Quick Start (Local Windows)
```powershell
# 1. Create Python 3.12 virtual environment & install full pipeline packages
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements-pipeline.txt

# 2. Run the entire end-to-end pipeline (download -> Stage 1 -> Stage 2A -> Stage 2B -> Charts)
.\scripts\run_all.ps1

# 3. Launch the live interactive dashboard
.\.venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py
```

---

## Cloud Deployment Guide (Free Tier: MongoDB Atlas + Google Colab + Streamlit Cloud)

1. **Create Free MongoDB Atlas M0 Cluster (512 MB, `ap-southeast-1`)**
   - Create a database user and allow `0.0.0.0/0` in Network Access.
   - Copy your connection string (`mongodb+srv://<user>:<password>@<cluster>.mongodb.net/`).

2. **Populate MongoDB Atlas (Choose Either Option)**
   - **Option A — Instant Sync from Local (10–30s):**
     ```powershell
     .\scripts\start_mongodb.ps1
     $env:MONGODB_URI = "mongodb+srv://<user>:<password>@<cluster>.mongodb.net/"
     .\.venv\Scripts\python.exe scripts\sync_local_to_atlas.py
     ```
     *(Pass `--skip-user-profiles` if you want a smaller dashboard-only sync excluding the 212k `user_profiles` docs.)*
   - **Option B — Full Cloud Re-run on Google Colab:**
     - Click the **Open in Colab** badge at the top of this README (`notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb`).
     - Add `MONGODB_URI` to Colab Secrets and click **Runtime → Run all** (installs OpenJDK 17, runs PySpark 3.5 on all 54.93M rows, and publishes directly to Atlas).

3. **Deploy Public Dashboard on Streamlit Community Cloud**
   - Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub → select `pingwenchao/CCS4406_Group_Project_Tmall`, branch `main`, main file `src/stage3_dashboard/app.py`.
   - It automatically installs the lightweight `requirements.txt` (no 317 MB PySpark wheel needed!).
   - In **Advanced Settings → Secrets**, paste (see `.streamlit/secrets.toml.example`):
     ```toml
     MONGODB_URI = "mongodb+srv://<user>:<password>@<cluster>.mongodb.net/"
     MONGODB_DB = "ccs4406_tmall_analytics"
     ```
   - **Live Deployed URL:** https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/ (verified **`● MongoDB Atlas (Cloud Live)`** with all 5 collections and 266,123 docs!)
   - Click **Deploy** — the sidebar will display green **`● MongoDB Atlas (Cloud Live)`**.

### Linux / Cloud VM Runner
```bash
pip install -r requirements-pipeline.txt
export MONGODB_URI="mongodb+srv://..."   # or run: docker compose up -d
bash scripts/run_all.sh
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
