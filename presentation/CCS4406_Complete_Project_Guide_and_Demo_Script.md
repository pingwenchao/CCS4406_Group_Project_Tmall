# CCS4406 Big Data Analytics — Complete Project Guide, Architecture Handbook & Live Demo Script

**Course:** CCS4406: Big Data Analytics — Universiti Putra Malaysia (UPM), Faculty of Computer Science and Information Technology  
**Group:** Group 8 (`PING WENCHAO 226969` · `LI JIATONG 226802` · `SUMAIA ISLAM 231836` · `PAN ZIHENG 226922` · `ZHANG JIAQIAN 227179`)  
**Lecturer:** Dr. Fatin Izzati binti Ramli  
**Project Title:** Predicting Repeat Purchases After Tmall's Double 11 — An End-to-End Medallion Parquet Lake, Apache Spark 3.5 (PySpark SQL & MLlib), MongoDB Atlas, and Live Streamlit BI Pipeline  
**Version:** Aligned with GitHub `main` (all 6 dashboard tabs + Tab 6 Visual Data Lineage & Live MongoDB Inspector verified live)  
**Note:** For the unified 5-member, 15-minute slide + live demo word-for-word master script, see [`Presentation_Script_15min.md`](Presentation_Script_15min.md).  
**Purpose:** Technical onboarding handbook and extended live demo deep-dive reference.

---

## Quick Access Links & Locations

| Resource | URL / Path | Role |
| :--- | :--- | :--- |
| **Original Competition Site** | https://tianchi.aliyun.com/dataset/42 | Alibaba Tianchi IJCAI-15 Repeat Buyers Prediction |
| **Kaggle Public Mirror** | https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4 | Reproducible download source (`siddikaatiya/tmall-tianchi4`) |
| **GitHub Public Repository** | https://github.com/pingwenchao/CCS4406_Group_Project_Tmall | Single source of truth (`src/`, `notebooks/`, `scripts/`, `report/`, `presentation/`) |
| **Google Colab Notebook (24 Cells)** | https://colab.research.google.com/github/pingwenchao/CCS4406_Group_Project_Tmall/blob/main/notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb | Zero-setup cloud Linux PySpark rerun & code walkthrough |
| **MongoDB Atlas Console** | https://cloud.mongodb.com/ | Managed cloud NoSQL serving layer (`ccs4406_tmall_analytics`, M0 free tier) |
| **Live Streamlit Cloud Dashboard** | https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/ | Public real-time BI dashboard connected live to MongoDB Atlas |
| **Local Project Root (Windows)** | `C:\Users\Wencharl\.gemini\antigravity\scratch\CCS4406_Group_Project_Tmall` | Local full pipeline run, raw data lake, Word/PDF/PPTX deliverables |

---

## Part 1 — Architecture & Execution Modes: Local vs. Google Colab vs. Cloud Serving

### 1.1 Big-Picture System Architecture

```text
                        ┌──────────────────────────────────────────────────────────┐
                        │   Same Modular Source Code (Single Source of Truth)      │
                        │   src/stage1_ingestion/  ·  src/stage2_etl_ml/           │
                        └──────────────────────────┬───────────────────────────────┘
                                                   │
                 ┌─────────────────────────────────┴─────────────────────────────────┐
                 ▼                                                                   ▼
  ┌──────────────────────────────┐                                   ┌──────────────────────────────┐
  │ Option A: Local Windows      │                                   │ Option B: Google Colab       │
  │ • Portable Temurin JDK 17    │                                   │ • Native Linux VM (~12 GB)   │
  │ • Hadoop 3.3.6 winutils/dll  │                                   │ • Auto apt-get openjdk-17    │
  │ • Python 3.12 (.venv)        │                                   │ • Zero Hadoop winutils needed│
  │ • Permanent disk Parquet     │                                   │ • Ephemeral /content/ disk   │
  │ • Local MongoDB 7.0          │                                   │ • Reads MONGODB_URI secret   │
  └──────────────┬───────────────┘                                   └──────────────┬───────────────┘
                 │  scripts/sync_local_to_atlas.py                                  │  Direct publish
                 └─────────────────────────────────┬────────────────────────────────┘
                                                   ▼
                        ┌──────────────────────────────────────────────────────────┐
                        │   MongoDB Atlas M0 (Cloud Serving Layer)                 │
                        │   DB: ccs4406_tmall_analytics                            │
                        │   5 Indexed Collections · 266,123 Docs · 41.1 / 512 MiB  │
                        └──────────────────────────┬───────────────────────────────┘
                                                   │  MONGODB_URI via Streamlit Secrets
                                                   ▼
                        ┌──────────────────────────────────────────────────────────┐
                        │   Streamlit Community Cloud (Public Live BI Dashboard)   │
                        │   Lightweight requirements.txt (NO 317 MB PySpark wheel) │
                        │   6 Interactive Tabs · Real-Time Indexed Queries         │
                        └──────────────────────────────────────────────────────────┘
```

### 1.2 Local Windows vs. Google Colab — Key Differences

| Dimension | Local Execution (Windows PC) | Google Colab Execution (Google Cloud) |
| :--- | :--- | :--- |
| **Compute Provider** | Your own laptop CPU & RAM (`local[8]`) | Free Google cloud Linux VM (~12 GB RAM) |
| **Environment Setup** | Requires portable **OpenJDK 17** (`.tools/jdk17`), **Hadoop 3.3.6 `winutils.exe` + `hadoop.dll`** (`.tools/hadoop/bin`), and **Python 3.12** (`.venv`) because Spark 3.5 fails on Java 23 or Python 3.13+ | Native Linux — **no `winutils.exe` or `hadoop.dll` needed**. Cell 1 installs `openjdk-17-jdk-headless` automatically; any browser on Windows/macOS can run it |
| **Data Persistence** | **Permanent on disk**: `1,821.7 MiB` raw CSV, `475.0 MiB` Bronze Parquet, Silver/Gold layers, and local MongoDB survive reboots | **Ephemeral `/content/` disk**: Wiped after idle timeout. Therefore Colab writes curated results directly to permanent **MongoDB Atlas** via `MONGODB_URI` stored in Colab Secrets |
| **Codebase Parity** | Runs the exact `src/` modules | Clones the **exact same GitHub `src/` modules** (`Single Source of Truth`), plus displays inline core PySpark/MLlib/MongoDB code blocks and live inspection cells |
| **Role During Defense** | **Primary build & offline backup**: Full 54.93M-row run already completed here (~10.6 min total) and synced to Atlas | **Zero-setup cloud reproducibility proof**: Demonstrates to the lecturer that anyone can rerun the entire PySpark pipeline without installing Java or Spark |

> **One-Sentence Summary (Memorize for Q&A):**  
> *"Our pipeline separates compute from serving: we ran the full 54.93M-row PySpark pipeline locally and synced the 266,123 curated documents to MongoDB Atlas. Google Colab runs the exact same `src/` codebase in a zero-setup cloud Linux environment, while Streamlit Cloud installs only lightweight dashboard libraries to query Atlas live."*

### 1.3 Why Polyglot Persistence & Split Dependencies?

- **Polyglot Persistence (Parquet Lake + MongoDB Atlas):**
  - **Medallion Parquet Lake (`475.0 MiB` Bronze, Snappy, partitioned by `month=5..11`):** Built for Spark's heavy sequential/columnar analytical scans across **54.93M rows** (`3.84×` smaller than CSV, `73.9%` space saved).
  - **MongoDB Atlas M0 (`41.1 / 512.0 MiB`, `8.0%` used):** Built for sub-second indexed operational queries serving the live BI dashboard (`266,123` structured documents across 5 collections — **not** raw binary blobs dumped into GridFS).
- **Split Requirements Files:**
  - `requirements-pipeline.txt`: Pinned **Python 3.12 + PySpark 3.5.4 + PyArrow 17.0.0** stack used locally and in Google Colab.
  - `requirements.txt`: Lightweight **`>=` lower-bound** dashboard dependencies (`streamlit`, `plotly`, `pymongo`, `dnspython`, `pyarrow>=18.0.0`, `pandas`, `numpy`) so **Streamlit Community Cloud (Python 3.14)** installs prebuilt wheels cleanly without PySpark.

---

## Part 2 — End-to-End Pipeline Deep Dive (Stage 0 → Stage 3, Bilingual)

**Business Problem / 业务背景：**  
- **中文：** 双十一当天，天猫商家通过大促涌入大批新买家，但只有约 **6.12%** 的人在接下来 6 个月内会回到同一家店复购。营销发券预算有限，核心目标不是追求虚假的 94% 准确率，而是从 **5,493 万条杂乱点击日志** 中精准排序出最值得触达的高潜新买家。  
- **English:** On Double 11, Tmall merchants acquire huge waves of first-time buyers, yet only **6.12%** repurchase from the same store within 6 months. Because outreach vouchers cost money, the goal is **budget-constrained propensity ranking**—not chasing misleading 94% accuracy.

### Stage 0 — Raw Data Ingestion & Integrity Verification (`src/stage1_ingestion/download_dataset.py`)
- **中文说明：** 从 Kaggle 镜像（`siddikaatiya/tmall-tianchi4`）重新下载原始压缩包（`759,310,665` bytes / `724.1 MiB` ZIP），计算 **SHA-256 指纹**（`57c1b9d797d8c8b8c5fc2c12bc5db68307a6f0465582fa56a3e26846ea2b72d3`）并记录至 `outputs/metrics/download_manifest.json`，证明数据未被篡改。
- **English:** Downloads the IJCAI-15 archive directly from Kaggle (`724.1 MiB` ZIP), verifies SHA-256 integrity, and logs provenance in `outputs/metrics/download_manifest.json`.

| Raw File | Rows (Excl. Header) | Size (MiB) | Contents & Pipeline Role |
| :--- | ---: | ---: | :--- |
| `user_log_format1.csv` | `54,925,330` | `1,821.72` | 7 cols (`user_id`, `item_id`, `cat_id`, `seller_id`, `brand_id`, `time_stamp` MMDD, `action_type` 0/1/2/3). **Primary Big Data fact table.** |
| `user_info_format1.csv` | `424,170` | `4.34` | Buyer demographics (`age_range` 0–8, `gender` 0/1/2). **Cleaned & integrated (not dropped).** |
| `train_format1.csv` | `260,864` | `3.37` | Ground-truth labeled `(user_id, merchant_id, label)` pairs (`212,062` unique buyers, `1,993` merchants, `15,952` positives = `6.12%`). |
| `test_format1.csv` | `261,477` | `3.13` | Competition blind file with **no `label` column**. **Explicitly excluded** from evaluation. |

### Stage 1 — Distributed Lake Ingestion & Initial NoSQL Load (`src/stage1_ingestion/ingest_to_lake_and_mongo.py` · `85.49s`)
- **中文说明：**
  - 使用显式 **`StructType`** 读取 5,493 万行 CSV（避免 Spark 二次全表扫描推断类型）。
  - 按月份切分写入 **Snappy 压缩 Bronze Parquet**（7 个分区目录：`month=5` 至 `month=11`），体积从 **`1,821.7 MiB` 压至 `475.0 MiB`（`3.84×` 压缩，节省 `73.9%` 空间）**。
  - 初始构建结构化 MongoDB 文档集合：`user_profiles`（`212,062` 条，唯一索引 `user_id`）、`merchant_kpis`（`1,993` 条，**每家店文档内嵌套 7 个月 `monthly_traffic[]` 数组**，单次查询即可画月度漏斗）、`pipeline_runs`（记录耗时与 UTC 时间戳）。
- **English:** Reads 54.93M rows with an explicit `StructType`, writes month-partitioned (`month=5..11`) Snappy Bronze Parquet (`1,821.7 → 475.0 MiB`, `3.84×` compression), and loads initial structured NoSQL collections into MongoDB (`user_profiles`, `merchant_kpis` with embedded 7-month `monthly_traffic[]`, `pipeline_runs`).

### Stage 2A — Automated Data Cleansing & 36-Feature PySpark SQL ETL (`src/stage2_etl_ml/clean_and_feature_eng.py` · `131.39s`)
- **Silver Layer Cleansing Findings (Automated Quality Audit):**
  1. **Temporal Leakage Removed:** Strictly filtered out **46 post-cutoff clicks** dated `1112` (12 November) → **`54,925,284` rows retained** (`2015-05-11` to `2015-11-11`).
  2. **Missing Brands Preserved & Flagged:** **`91,015` null `brand_id` values** kept (deleting them would lose valid purchases) with an indicator flag and `um_distinct_known_brands` count.
  3. **Exact Duplicates Quantified & Retained:** **`13,750,198` rows (`25.03%`)** appear identical only because timestamps lack hour/minute/second precision. Blind deduplication would distort high-intent repeat browsing, so they are quantified transparently and retained.
  4. **Demographics Cleaned:** `user_info_format1.csv` contains `2,217` null / `92,914` zero age values and `6,436` null / `10,426` unknown (`2`) gender values → normalized to `age_range_clean`, `gender_clean`, and `has_demographic_info` (**`98.73%`** labeled-pair coverage).
- **Gold Layer 36-Feature Matrix (`260,864 × 36`, `0` nulls/NaNs):**
  - Built in PySpark SQL using **`LEFT SEMI JOIN`** (restricts pair aggregation strictly to labeled buyers) and **`F.broadcast()`** (eliminates shuffle when joining merchant stats).
  - **5 Feature Groups (36 Total):**
    - **Buyer Habits (`9`):** Total events, clicks, carts, buys, favs, active days, distinct merchants, distinct bought merchants, buy-to-event ratio.
    - **Merchant Popularity (`6`):** Store total events, clicks, buys, favs, distinct buyers, buy-to-event ratio.
    - **Buyer–Merchant Pair Interaction (`14`):** Pair events/clicks/carts/buys/favs, distinct items/categories/known brands, active days, span days, pre-D11 vs. D11 events, plus **`um_has_prior_touch` (0/1) paired with `um_recency_days` = 0** (eliminates linear-model distortion caused by arbitrary sentinel values like `185`).
    - **Affinity Ratios (`4`):** Share of buyer's events/buys at this store, pair click share, D11 event share.
    - **Demographics (`3`):** `age_range_clean`, `gender_clean`, `has_demographic_info`.

### Stage 2B — Multi-Model Spark MLlib, Validation & Publishing (`src/stage2_etl_ml/train_and_evaluate_ml.py` · `421.06s`)
- **Strict Leakage Control — Buyer-Disjoint 60/20/20 Split:**
  - Split strictly by **`user_id`** so **zero buyers overlap** across Train (`156,548` pairs), Validation (`52,253` pairs), and Test (`52,063` pairs; `3,088` repeats = `5.93%` test positive rate).
- **Accuracy Paradox:** On the held-out test set, predicting "No Repeat" (`0`) for everyone scores **`94.07%` accuracy** while catching **zero** repeat buyers. Therefore, we select the champion model strictly by **Validation Average Precision (PR-AUC)** and evaluate business value via **Lift**.
- **Supervised Model Comparison (Spark MLlib):**

| Model | Val AP | Test AP | Test ROC-AUC | Test Brier | F1 (Val-Tuned Thr) | Role |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `LogisticRegression` | `0.1197` | `0.1130` | `0.6459` | — | — | Linear baseline |
| `RandomForestClassifier` | `0.1155` | `0.1050` | `0.6248` | — | — | Bagging tree ensemble |
| **`GBTClassifier` (d5 / i80)** | **`0.1238`** | **`0.1159`** | **`0.6521`** | **`0.0547`** | **`0.1752` (@ `0.0872`)** | **Champion Model** |

- **Four Rigorous Evaluation Pillars:**
  1. **Global Top-10% Lift + 1,000× Buyer-Level Bootstrap CI:** Contacting the top 10% (`5,206` pairs) achieves **`13.89%`** repeat rate vs. `5.93%` baseline → **`2.341×` Lift** (`95% CI: 2.194× – 2.483×`; `723` repeats captured = `23.4%`, `4,483` non-repeats contacted, `2,365` repeats outside top 10%).
  2. **Within-Store 10% Quota Lift:** Evaluated strictly inside **`246` eligible merchants** (`≥50` test pairs each) → **`1.916×` within-store lift**, proving discrimination *within* the same store rather than merely favoring naturally loyal stores.
  3. **Demographic Ablation Study:** Adding cleaned `user_info` changed `Val AP` by **`-0.00082`**, `Test AP` by **`-0.00039`**, and `Test ROC-AUC` by **`-0.00005`**, quantitatively proving behavioral engagement dominates demographics.
  4. **Unsupervised K-Means Segmentation (`K=2..6`):** Transparently reports statistical max Silhouette at **`K=2` (`0.5243`)**, while adopting **`K=4` (`0.4070`)** for actionable CRM personas:
     - *Casual Browsers* (`4.64%` repeat rate) → Low-touch automated reminder
     - *Focused Buyers* (`5.83%`, `28.6%` buy ratio) → Category replenishment nudge
     - *Active Explorers* (`6.09%`) → Wishlist/bundle personalization
     - *Power Shoppers* (`7.31%`) → VIP early-access perks & cross-store contact caps
- **MongoDB 5-Collection Serving Layer (`266,123` Total Docs):**

| Collection | Docs | Key Indexes | Purpose |
| :--- | ---: | :--- | :--- |
| `scored_pairs` | `52,063` | `UNIQUE(user_id, merchant_id)`; `(gbt_prob DESC)`; `(merchant_id, gbt_prob DESC)`; `(segment_id, gbt_prob DESC)` | All 3 model probabilities (`gbt`, `lr`, `rf`), decile, persona, pair features |
| `user_profiles` | `212,062` | `UNIQUE(user_id)`; `(segment_id)` | Cleaned demographics, lifetime stats & K-Means persona for **all** labeled buyers |
| `merchant_kpis` | `1,993` | `UNIQUE(merchant_id)` | Store lift, quota, outreach tier + **embedded 7-month `monthly_traffic[]` array** |
| `model_metrics` | `2` | `_id_` | Full summary metrics JSON & PR/ROC curve arrays |
| `pipeline_runs` | `3` | `_id_` | Exact execution timestamps & elapsed seconds (`85.49s`, `131.39s`, `421.06s`) |

### Stage 3 — Cloud Sync & 6-Tab Live BI Dashboard (`scripts/sync_local_to_atlas.py` & `src/stage3_dashboard/app.py`)
- **Sidebar:** Live Atlas status badge + 5 collection counts + **true global `K-Means Buyer Persona` filter** + **live `Ranking Model` switcher (`GBT` / `LR` / `RF`)** linked across Tabs 1–5.
- **Tab 1 (`Campaign & ROI Planner`):** Capacity slider, voucher cost, repeat margin, **`Incremental Attribution (%)` slider** (default `50%` → only D1 breaks even!), explicit false-positive/missed-repeat counts, and model-aware CSV export.
- **Tab 2 (`Customer Segments`):** `K=2..6` Silhouette curve, 4 personas + playbooks, and **Age / Gender repeat-rate bar charts**.
- **Tab 3 (`Merchant Drill-Down`):** Eligible-store **Volume vs. Within-Store Lift scatter leaderboard**, Top 10 table, all `1,993` stores searchable, embedded MongoDB `monthly_traffic[]` stacked bar chart, and single-store CSV export.
- **Tab 4 (`Model Performance`):** 3-model comparison table, demographic ablation callout, PR/ROC curves, **model/cohort-aware Decision Threshold Explorer** (incl. `Accuracy vs. majority baseline`), and Top-15 GBT feature importances.
- **Tab 5 (`Pair Lookup & What-If`):** Score decile browser + **live timed MongoDB Atlas indexed search** across all `212,062` `user_profiles` & `52,063` `scored_pairs` + anchored surrogate What-If simulator.
- **Tab 6 (`Pipeline & Governance`):** **5-stage Visual Data Lineage Stepper**, **4-step Interactive Visual Data Explorer (`① Raw Data` → `② Cleansing & 36-Feature ETL` → `③ Processed Gold & Scored` → `④ Live MongoDB NoSQL Inspector`)**, 54.93M monthly behavioral funnel, `month=5..11` partition sizes (`MiB`), live `pipeline_runs` timings, and PDPA governance checklist.

---

## Part 3 — Pre-Demo Preparation & Zero-Failure Runbook

### 3.1 Arrange 5 Browser Tabs Left-to-Right (2 Minutes Before Presenting)

| Order | Browser Tab | URL | Where to Pre-Position |
| :---: | :--- | :--- | :--- |
| **Tab A** | Original Dataset | https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4 *(Backup: https://tianchi.aliyun.com/dataset/42)* | File list showing `user_log_format1.csv` (`1.91 GB`) |
| **Tab B** | GitHub Repo | https://github.com/pingwenchao/CCS4406_Group_Project_Tmall | Repository root showing modular `src/`, `notebooks/`, badges |
| **Tab C** | Google Colab | https://colab.research.google.com/github/pingwenchao/CCS4406_Group_Project_Tmall/blob/main/notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb | Top architecture table (**DO NOT click Run All!**) |
| **Tab D** | MongoDB Atlas | https://cloud.mongodb.com/ | Pre-logged in → `Cluster0 → Browse Collections → ccs4406_tmall_analytics` (expand 1 `merchant_kpis` doc) |
| **Tab E** | Live Dashboard | https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/ | Pre-woken! Confirm green **`● MongoDB Atlas (Cloud Live)`** badge |

### 3.2 Optional Local PowerShell Proof Commands (1 Second Each)
Only needed if a lecturer asks to verify the raw files on your physical laptop drive:

```powershell
cd "C:\Users\Wencharl\.gemini\antigravity\scratch\CCS4406_Group_Project_Tmall"

# 1. Show raw CSV sizes (1,821.7 MiB user_log) & first 6 lines
Get-ChildItem data\raw\format1 | Format-Table Name, @{N='Size_MiB';E={[math]::Round($_.Length/1MB,2)}}
Get-Content data\raw\format1\user_log_format1.csv -TotalCount 6

# 2. Show Bronze Parquet month=5..11 partitions & compression audit
Get-ChildItem data\lake\bronze\user_log
Get-Content outputs\metrics\stage1_storage_audit.json

# 3. Show Stage 2A automated data-quality audit (46 late clicks, 91k missing brands)
Get-Content outputs\metrics\data_quality_audit.json

# 4. Show processed Gold matrix shape & zero nulls (1-second PyArrow read)
.\.venv\Scripts\python.exe -c "import pandas as pd; df = pd.read_parquet('data/lake/gold/pair_features'); print('Gold:', df.shape, '| Nulls:', int(df.isna().sum().sum())); print(df[['user_id','merchant_id','label','um_total_events','um_buys','um_has_prior_touch','age_range_clean']].head(5).to_string(index=False))"

# 5. Show real Spark logs & MongoDB verification proof
Get-Content outputs\logs\mongodb_verification.txt
```

### 3.3 Four Golden Anti-Failure Rules
1. **Wake up Streamlit Cloud 5 minutes early:** Free-tier apps sleep when idle; opening it early guarantees instant load on stage.
2. **Never click `Run All` in Google Colab during Q&A:** A full 54.93M-row Spark run takes ~11 minutes. Use Colab strictly for code walkthroughs; show real outputs in Atlas & Dashboard Tab 6.
3. **Pre-login to MongoDB Atlas:** Avoid entering passwords/2FA codes on the projector.
4. **Offline Backup Ready:** If classroom Wi-Fi drops, run `.\scripts\start_mongodb.ps1` and `.\.venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py` to present the identical dashboard on `http://localhost:8501`.

---

## Part 4 — Step-by-Step Visual Live Demo Blueprint (5-Minute Chinese Operational Guide)

| Step | Time | Active Tab & Actions | 中文讲解核心要点 |
| :---: | :---: | :--- | :--- |
| **Step 1** | `0:00–0:30` | **Tab A (Kaggle)** → 指标题与文件列表 | 真实天池 IJCAI-15 双十一数据集；`user_log` 5,492.5 万行 / 1.82 GiB（Excel 上限 52 倍），必须用大数据引擎。 |
| **Step 2** | `0:30–1:10` | **Tab E (Dashboard Tab 6 → `① Raw Data`)** → 指 5 阶段卡片、压缩柱图、SHA-256、切换预览 `user_log` & `user_info` | 展示原始脏数据实物：缺失 `brand_id`、`MMDD` 字符串、`0/2/null` 性别年龄；明确排除无标签 `test_format1.csv`；CSV→Parquet **3.84×** 压缩。 |
| **Step 3** | `1:10–2:15` | **Tab B (GitHub)** → **Tab C (Colab)** 快速滑过 Step 5/6/7 代码块 → 回 **Tab E (Tab 6 `② & ③`)** | 强调同一套 `src/` 代码跨平台复用（本地跑 + Colab 复现）；高亮 **46 条越界剔除**、`LEFT SEMI JOIN` + `broadcast`、36 维特征分组柱图与 Before→After 对比。 |
| **Step 4** | `2:15–3:05` | **Tab D (MongoDB Atlas)** 展开 `merchant_kpis.monthly_traffic[]` & `scored_pairs → Indexes` → 回 **Tab E (Tab 6 `④ Live MongoDB Inspector`)** 切 `merchant_kpis` / `scored_pairs` | 强调 **Polyglot Persistence**（非 GridFS 塞压缩包）：5 个规范化集合 `266,123` 文档，嵌套数组 + 4 个自定义复合索引支撑毫秒级查询。 |
| **Step 5** | `3:05–4:45` | **Tab E (Dashboard Tab 1 → 5)**：<br>• Tab 1: 拖 `Incremental Attribution` `50%↔100%` + 左侧切 `LR↔GBT`<br>• Tab 2: 扫 `K=2 vs K=4` & Age/Gender 图<br>• Tab 3: 散点榜 + Merchant `4044` 月流量 + CSV<br>• Tab 4: PR/ROC + 拖 Threshold 滑块<br>• Tab 5: Custom Search 查 `36306` + `Saves +3` | 展示业务决策闭环：**`2.34×` 全局 Lift**（CI `2.19–2.48`）、保守 50% 增量假设下仅 D1 盈利（引出 A/B 实验）、**`1.92×` 店内 Lift**、PR-AUC 避免 `94.07%` 准确率陷阱、**~315 ms 云端实时索引查 21.2 万用户画像**。 |
| **Step 6** | `4:45–5:15` | **Tab E (Tab 6 底部)** → 指漏斗图、分区表、耗时与 PDPA 4 条 | 总结 11 月 2,060 万行为爆发、`85.49s/131.39s/421.06s` Atlas 真实耗时、PDPA 匿名化/防泄露/SHA-256 合规，礼貌收尾进入 Q&A。 |

---

## Part 5 — Complete Verbatim English Presentation & Demo Script

*(Read aloud at a calm, steady pace. Target duration: **~4.5–5.0 minutes**.)*

### Opening (0:00 – 0:15)
> `[SCREEN: Tab A — Kaggle Dataset Page]`  
> "Good morning, Dr. Fatin Izzati binti Ramli and everyone. Today, our group will walk you through our end-to-end Big Data pipeline predicting repeat purchases after Tmall's Double 11—moving step by step from the raw 55-million-row dataset, through PySpark ETL and Spark MLlib modeling, to MongoDB Atlas and our live cloud BI dashboard."

### Step 1 — Original Dataset Website (0:15 – 0:35)
> `[ACTION: Point to dataset title and file list showing user_log_format1.csv — 1.91 GB]`  
> "First, here is our original data source—the Alibaba Tianchi IJCAI-15 Repeat Buyers competition dataset, mirrored on Kaggle for full reproducibility. The core behavioral log, `user_log_format1.csv`, contains **54.93 million rows** totaling **1.82 GiB**. That is 52 times Excel's row limit and over 549 times the 100,000-row Big Data threshold, which is why distributed processing with Apache Spark is genuinely required."

### Step 2 — Raw Data Reality & Compression (0:35 – 1:15)
> `[SCREEN: Switch to Tab E — Live Dashboard → Click "6. Pipeline & Governance" → Select "① Raw Data (Before)"]`  
> `[ACTION: Point along the 5-stage visual lineage stepper, then the CSV vs. Parquet bar chart, SHA-256 line, and preview user_log + user_info]`  
> "In Tab 6 of our live dashboard, this 5-stage lineage map summarizes our entire architecture from Raw CSV to MongoDB Atlas. Under **Step 1 — Raw Data**, you can see three key points. First, we verified archive integrity with a SHA-256 checksum and explicitly **excluded** `test_format1.csv` because it contains no ground-truth labels. Second, converting raw CSV into month-partitioned Snappy Parquet achieves a **3.84× compression**, shrinking storage from **1,821.7 MiB down to 475.0 MiB**. Third, previewing real anonymized rows reveals messy data issues right away: missing `brand_id` values, string `MMDD` timestamps, and demographics coded as `0`, `2`, or `null`."

### Step 3 — Processing Pipeline: GitHub, Google Colab & ETL Audit (1:15 – 2:20)
> `[SCREEN: Briefly show Tab B (GitHub root) → switch to Tab C (Google Colab 24-cell notebook)]`  
> `[ACTION: Scroll calmly past Step 5 (StructType + month partitioning), Step 6 (filter <= 1111 + LEFT SEMI JOIN + broadcast), and Step 7 (LR/RF/GBT + K-Means). DO NOT click Run All.]`  
> "To guarantee full reproducibility across Windows and Linux, our modular `src/` package on GitHub is the single source of truth. We already executed the full 54.93-million-row pipeline locally and synced the results to the cloud, and this **24-cell Google Colab notebook** lets anyone reproduce the exact same PySpark workflow in the browser—automatically installing OpenJDK 17 and reading `MONGODB_URI` securely from Colab Secrets. In **Stage 1**, Spark reads the logs with an explicit `StructType` schema and writes monthly partitions. In **Stage 2A**, we remove 46 post-cutoff clicks on November 12 to prevent temporal leakage and build 36 features using PySpark SQL `LEFT SEMI JOIN` and broadcast joins. In **Stage 2B**, we train three Spark MLlib models—Logistic Regression, Random Forest, and Gradient Boosted Trees—on a strict **buyer-disjoint 60/20/20 split**."
>
> `[SCREEN: Return to Tab E (Tab 6) → Click "② Cleansing & 36-Feature ETL", then "③ Processed Gold & Scored Data (After)"]`  
> "Back in Tab 6, **Step 2** shows our automated data-quality audit—46 leakage clicks removed, 91,015 missing brands retained and flagged, and 13.75 million exact day-level duplicates quantified and deliberately kept—alongside our **36 engineered features** across five groups. Notice our explicit `um_has_prior_touch` indicator, which prevents linear-model distortion from arbitrary recency sentinel values. **Step 3** completes the Before-and-After contrast: transforming 7 messy event columns into a clean, **zero-null 36-feature Gold matrix** and scored predictions."

### Step 4 — MongoDB Atlas Serving Layer (2:20 – 3:10)
> `[SCREEN: Switch to Tab D (MongoDB Atlas Browse Collections) → expand monthly_traffic inside merchant_kpis → click Indexes tab on scored_pairs]`  
> "We apply **Polyglot Persistence**: Parquet handles Spark's heavy 54.9-million-row analytical scans, while **MongoDB Atlas** serves **five structured, indexed collections** totaling **266,123 documents**—using only **41.1 out of 512 MiB** on the free M0 tier. Rather than dumping raw files into GridFS, each `merchant_kpis` document embeds a 7-month `monthly_traffic` array for single-query drill-downs, and `scored_pairs` carries **four custom compound and unique indexes**."
>
> `[SCREEN: Return to Tab E (Tab 6) → Click "④ Live MongoDB NoSQL Inspector" → show merchant_kpis, then switch dropdown to scored_pairs]`  
> "Our built-in **Live MongoDB Inspector** verifies this directly from the dashboard in real time—returning live `count_documents()`, `list_indexes()`, and JSON documents straight from Atlas in around half a second."

### Step 5 — Interactive Business BI Dashboard (Tabs 1 to 5) (3:10 – 4:45)
> `[SCREEN: Click Tab 1 — "1. Campaign & ROI Planner"]`  
> `[ACTION: Point to green MongoDB Atlas badge, top KPIs, drag Incremental Attribution from 50% to 100% and back to 50%, then switch Ranking Model in sidebar from GBT to LogisticRegression and back to GBT]`  
> "Now let's explore business decision-making across Tabs 1 through 5. Notice the green **MongoDB Atlas Cloud Live** badge in the sidebar. In **Tab 1**, contacting the top 10% ranked pairs achieves a **13.89% repeat rate** versus the **5.93% baseline**—a **2.34× lift**, with a 1,000-iteration buyer-level bootstrap 95% confidence interval of **2.19× to 2.48×**. Crucially, look at our **Incremental Attribution slider**: if we naively credit 100% of repeats to vouchers, deciles D1 through D3 look profitable. Under a conservative **50% incremental assumption**, **only D1 breaks even**. That is why we explicitly surface **4,483 non-repeat false positives** and **2,365 missed repeats**, and recommend a randomized A/B holdout trial before scaling spend. From the sidebar, managers can also switch ranking models live—say from GBT to Logistic Regression—to compare lift, ROI, and export deduplicated CSV lists in real time."
>
> `[SCREEN: Click Tab 2 — "2. Customer Segments" → scroll briefly past Age/Gender charts]`  
> "In **Tab 2**, we transparently report both the mathematically optimal **K=2** silhouette (**0.524**) and our business-selected **K=4** CRM personas—ranging from *Casual Browsers* at **4.64%** to *Power Shoppers* at **7.31%**—paired with tailored marketing playbooks. Below, the age and gender breakdown visually confirms why demographics carry weaker signal than shopping behavior."
>
> `[SCREEN: Click Tab 3 — "3. Merchant Drill-Down" → point to scatter plot, Top 10 table, and Merchant 4044 chart + CSV button]`  
> "In **Tab 3**, to confirm our model isn't simply favoring naturally loyal stores, we enforce a strict **within-store 10% quota** across **246 eligible merchants** and still achieve a **1.92× within-store lift**. Managers can spot high-lift stores on the scatter plot, inspect each store's embedded MongoDB monthly traffic, and export store-specific target lists."
>
> `[SCREEN: Click Tab 4 — "4. Model Performance" → nudge the Decision Threshold slider slightly]`  
> "In **Tab 4**, we benchmark all three Spark MLlib models using **PR-AUC** rather than accuracy, since predicting all zeros achieves **94.07% accuracy** while missing every repeat buyer. Our demographic ablation confirms adding `user_info` changes Test AP by only **-0.00039**, and dragging the threshold slider updates Precision, Recall, F1, Accuracy, and the confusion matrix live."
>
> `[SCREEN: Click Tab 5 — "5. Pair Lookup & What-If" → select "Search Custom user_id / merchant_id" → wait for green query banner → drag "Additional Favourites / Saves (+)" to +3]`  
> "In **Tab 5**, custom lookup fires a **live indexed query directly to MongoDB Atlas** across all **212,062 `user_profiles`** and **52,063 `scored_pairs`**, returning in roughly **315 milliseconds** with the buyer's full profile and Spark MLlib scores. Adjusting the What-If sliders—such as adding three saves—shows directional propensity sensitivity anchored to the stored GBT score, from **60.36% to 61.66%**, illustrating correlation rather than causality."

### Step 6 — Governance & Closing (4:45 – 5:10)
> `[SCREEN: Click Tab 6 → scroll down to Monthly Behavioral Funnel, Partition Table, Timings & PDPA]`  
> "To close, the bottom of **Tab 6** shows the **54.93-million-event Double 11 surge** peaking in November, our **month=5 to 11 Parquet partitions**, live pipeline execution timings pulled from MongoDB (`85.49s`, `131.39s`, `421.06s`), and our PDPA-aligned governance controls—pseudonymized IDs, temporal leakage removal, buyer-disjoint evaluation, and SHA-256 provenance. Thank you very much—we are now ready for your questions."

> **3.5-Minute Fast-Track Cut:** If short on time, skip switching to **Tab B (GitHub)** and **Tab D (Atlas)** separately—demonstrate raw files, cleansing, Gold transformation, and live MongoDB collection/index inspection entirely inside **Dashboard Tab 6 (`①` → `④`)**, saving ~90 seconds with zero loss of evidence.

---

## Part 6 — Pocket Cue Cards, Top 10 Q&A & Self-Practice Checklist

### 6.1 One-Glance Pocket Cue Card

| Tab / Step | Key Numbers to Remember | One Signature Action |
| :--- | :--- | :--- |
| **Kaggle** | `54.93M` rows · `1.82 GiB` (`52×` Excel) | Point to `user_log_format1.csv` |
| **Tab 6 (`①–④`)** | `3.84×` Parquet (`475.0 MiB`) · `-46` clicks · `260,864 × 36` (`0` null) · `266,123` docs | Flip `① → ② → ③ → ④` (`merchant_kpis` & `scored_pairs`) |
| **Tab 1** | `13.89%` vs `5.93%` → **`2.34×` Lift** (`CI 2.19–2.48`) · `4,483` FP · `2,365` FN | Slide **Incremental Attribution** `50% ↔ 100%` + switch `GBT ↔ LR` |
| **Tab 2** | `K=2` (`0.524`) vs `K=4` (`4.64% → 7.31%`) | Scroll to Age / Gender repeat-rate charts |
| **Tab 3** | `246` stores ≥50 pairs → **`1.92×` within-store Lift** | Show scatter leaderboard + Merchant `4044` chart |
| **Tab 4** | GBT AP **`0.1159`** / AUC **`0.6521`** · Accuracy trap **`94.07%`** · Ablation **`-0.00039`** | Nudge Decision Threshold slider |
| **Tab 5** | Live Atlas query **`~315 ms`** (`212,062` profiles) · Saves `+3`: `60.36% → 61.66%` | Toggle Custom Search → drag Saves slider |

### 6.2 Top 10 Lecturer Q&A (English Verbatim + 中文要点)

1. **What is the difference between running locally and on Google Colab?**
   - **EN:** *"Both run the exact same modular `src/` codebase from GitHub. We executed the full 54.93M-row job locally with permanent disk storage and synced the outputs to MongoDB Atlas, while Google Colab provides a zero-setup cloud Linux environment (no Hadoop `winutils` needed) that installs OpenJDK 17 automatically and publishes straight to Atlas."*
   - **中文要点：** 同一套 `src/` 代码；本地有永久硬盘且已跑完全量同步 Atlas；Colab 是免配置云端 Linux 复现入口，因磁盘临时必须写入 Atlas。

2. **Why use both Parquet AND MongoDB instead of putting all 54.93M rows in MongoDB?**
   - **EN:** *"Polyglot Persistence: Snappy-compressed Parquet partitioned by month excels at Spark's columnar analytical scans (3.84× smaller), whereas MongoDB Atlas serves low-latency indexed document lookups across 266,123 curated records (~41 MiB). Dumping raw archives into GridFS offers no queryable schema or indexing."*
   - **中文要点：** 分工明确——Parquet 负责 Spark 重型分析扫描，MongoDB 负责低延迟索引服务层（不用 GridFS 存压缩包）。

3. **Why is ROC-AUC ~0.65 instead of 0.90+?**
   - **EN:** *"Six-month repeat buying lacks unobserved factors like price, discounts, shipping quality, and competitor offers, so 0.65 ROC-AUC is realistic on IJCAI-15. Accuracy is deceptive (94.07% for predicting all zeros); our business goal is top-decile ranking, where GBT delivers a verified 2.34× global lift and 1.92× within-store lift."*
   - **中文要点：** 缺少价格/折扣/物流等变量，0.65 符合真实业务；关键看前 10% Lift（2.34× 全局 / 1.92× 店内），而非虚假 94% 准确率。

4. **Why set Incremental Attribution to 50% in the ROI simulator?**
   - **EN:** *"Observational logs cannot distinguish organic repeat buyers from voucher-induced incremental buyers. Defaulting to 50% stress-tests profitability conservatively—showing only D1 breaks even—and supports running a randomized within-store A/B holdout trial before scaling spend."*
   - **中文要点：** 无法从历史日志区分自然复购和券拉动的复购，50% 保守测试引出先做 A/B 对照实验。

5. **Why keep `user_info_format1.csv` if ablation delta is only -0.00039?**
   - **EN:** *"Good engineering never silently drops a table by intuition. We audited missingness, engineered a clean flag, proved quantitatively via ablation that behavioral features dominate demographics, and retained age/gender in MongoDB `user_profiles` and Tab 2 for transparent CRM analysis."*
   - **中文要点：** 不凭感觉丢表——做清洗 + 消融量化证明“行为强于人口”，并在画像库保留供排查。

6. **Why retain 13.75 million exact duplicate log rows (25.03%)?**
   - **EN:** *"Because `time_stamp` only records month and day without hour, minute, or second, repeated views of the same product on the same day look identical. Dropping them would erase genuine high-intent browsing signals, so we quantified and transparently retained them."*
   - **中文要点：** 缺少时分秒粒度，同一天多次点击同一商品长得完全相同，盲删会误伤高意向信号。

7. **Why use `um_has_prior_touch` instead of filling missing recency with `185`?**
   - **EN:** *"An arbitrary sentinel like 185 tricks linear models like Logistic Regression into treating 'never visited before' as 185 days of inactivity. Pairing a 0/1 indicator with zero recency cleanly removes that bias."*
   - **中文要点：** 避免哨兵值扭曲线性模型权重，用 0/1 指示变量解耦“从未提前来过”和“距今多久”。

8. **Why report both Global Lift (2.34×) and Within-Store Lift (1.92×)?**
   - **EN:** *"Global ranking can look strong simply by selecting naturally loyal flagship stores. Measuring per-store top-10% quotas across 246 eligible merchants (≥50 test pairs) proves the model genuinely ranks likely repeaters inside each individual store."*
   - **中文要点：** 排除“只挑大店/高复购店”偏差，证明同一家店内部也能有效排序。

9. **Why pick K=4 personas when K=2 has a higher Silhouette score (0.5243 vs. 0.4070)?**
   - **EN:** *"We transparently report both: K=2 maximizes mathematical separation, while K=4 decomposes shoppers into operationally actionable personas—Casual Browsers, Focused Buyers, Active Explorers, and Power Shoppers—with distinct repeat rates and CRM playbooks."*
   - **中文要点：** 透明披露数学最优 K=2 与业务可落地 K=4 的权衡。

10. **How did you prevent data leakage?**
    - **EN:** *"Three strict controls: (1) excluded 46 post-cutoff clicks on November 12; (2) enforced a buyer-disjoint 60/20/20 split by `user_id` so no buyer appears in two splits; (3) tuned model selection and F1 thresholds solely on validation data before touching the held-out test set."*
    - **中文要点：** 剔除 46 条越界点击 + 按 `user_id` 零重叠切分 + 仅在验证集选模型和调阈值。

### 6.3 5-Minute Hands-On Self-Practice Checklist
- [ ] Open all 5 browser tabs (Tab A Kaggle → Tab B GitHub → Tab C Colab → Tab D Atlas → Tab E Streamlit Dashboard).
- [ ] Practice reading Step 1–6 aloud once while clicking **only** the actions marked `[ACTION]`.
- [ ] On **Tab 6**, click `① → ② → ③ → ④` and flip the MongoDB inspector from `merchant_kpis` to `scored_pairs`.
- [ ] On **Tab 1**, drag `Incremental Attribution (%)` `50% → 100% → 50%` and switch `Ranking Model` `GBT → LR → GBT`.
- [ ] On **Tab 5**, click `Search Custom user_id / merchant_id`, verify the `~315 ms` green banner, and drag `Additional Favourites` to `+3`.
- [ ] Verify you can answer Q1 (Local vs. Colab), Q2 (Parquet vs. MongoDB), and Q3 (ROC-AUC 0.65) in under 20 seconds each without reading notes.
