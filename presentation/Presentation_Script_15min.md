# 15-Minute Group Presentation Script & Live Demo Runbook
**Course:** CCS4406 Big Data Analytics (UPM)  
**Group:** Group 8 | **Lecturer:** Dr. Fatin Izzati binti Ramli  
**Members:** PING WENCHAO (`226969`), LI JIATONG (`226802`), SUMAIA ISLAM (`231836`), PAN ZIHENG (`226922`), ZHANG JIAQIAN (`227179`)  
**Project:** Predicting Repeat Purchases After Tmall's Double 11 — An End-to-End PySpark, MongoDB & Interactive BI Pipeline  
**Total Time:** **15 Minutes** (12 min presentation + live demo | 3 min Q&A buffer)  
**Rubric Target:** Exemplary (80%–100%) — Confident, cohesive delivery within time limit; smooth live demo; authoritative Q&A.

---

## Speaker Timing Allocation (Group 8 — 5 Members)

| Slot | Time | Speaker (Matric No.) | Role | Section Covered |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `0:00 – 2:00` | **PING WENCHAO (`226969`)** | Project Lead / PM | Business problem, Double 11 dataset scale (54.9M rows), CLO2 objectives & architecture overview |
| 2 | `2:00 – 4:30` | **LI JIATONG (`226802`)** | Data Engineer | Stage 1: Fresh Kaggle SHA-256 ingest, Bronze Parquet monthly partitioning, MongoDB 7.0 / Atlas 5-collection schema |
| 3 | `4:30 – 7:00` | **SUMAIA ISLAM (`231836`)** | ETL Engineer | Stage 2A: Data quality audit (46 late clicks, 91K missing brands, `user_info` integration), 36-feature PySpark SQL ETL |
| 4 | `7:00 – 9:45` | **ZHANG JIAQIAN (`227179`)** | ML Scientist | Stage 2B: Buyer-disjoint split, Spark MLlib LR/RF/GBT, ablation study, Bootstrap CI, within-store lift & K-Means personas |
| 5 | `9:45 – 12:30` | **PAN ZIHENG (`226922`)** | BI & Cloud Lead | Stage 3: Live Cloud Dashboard Walkthrough (Tabs 1–6 incl. Lineage & MongoDB Inspector) + Business Playbooks |
| Q&A | `12:30 – 15:00` | **All Group 8 Members** | Team | Lecturer Q&A (use prepared answers below) |

---

## Slide-by-Slide Outline (12 Slides)

1. **Title & Team** — Project title, UPM CCS4406, team members & roles, GitHub repo QR/URL.
2. **Business Problem** — Post-Double-11 new buyer surge; only ~6.12% return in 6 months; limited merchant outreach budget requires *ranking*, not blind blasting.
3. **Why Big Data Is Required** — 1.91 GB / 54.93M behavioral logs (549× the 100K threshold, 52× Excel's row limit).
4. **End-to-End Architecture Blueprint** — Embed `outputs/figures/fig1_architecture_blueprint.png`. Highlight true integration of **Parquet Lake + MongoDB 7.0 + Apache Spark 3.5 + Streamlit**.
5. **Stage 1: Storage, Partitioning & NoSQL Schema** — Show `month=5..11` Snappy Parquet compression ratio and 5 indexed MongoDB collections (`scored_pairs`, `merchant_kpis`, `user_profiles`, `model_metrics`, `pipeline_runs`).
6. **Stage 2A: Data Cleansing & Monthly Funnel** — Embed `fig2_monthly_traffic_funnel.png`. Explain 46 post-Nov-11 leakage clicks excluded, 91,015 missing `brand_id` kept with known-brand counts, `user_info` demographics cleaned rather than dropped.
7. **Stage 2A: 36-Feature Engineering** — Buyer (9), Merchant (6), Pair (14 incl. `um_has_prior_touch` fix), Affinity Ratios (4), Demographics (3).
8. **Stage 2B: Spark MLlib Supervised Models** — Embed `fig3_pr_roc_curves.png`. Explain why PR-AUC (AP) matters over Accuracy (majority baseline ~93.95%). Show LR vs RF vs GBT & Demographic Ablation delta.
9. **Operational Lift & Error Analysis** — Embed `fig4_confusion_and_lift_deciles.png`. Global Top-10% lift with 1,000× buyer-level bootstrap 95% CI, plus Within-Store Lift across ≥50-pair merchants.
10. **Feature Importance & K-Means Personas** — Embed `fig5_feature_importance.png` & `fig6_kmeans_segmentation.png`. Explain why K=2 is statistical max silhouette while K=4 yields actionable CRM personas.
11. **Live Demo Transition** — Switch screen to terminal (`mongosh` live count check) + live Streamlit dashboard.
12. **Business Recommendations, Limitations & Rollout** — Differentiated segment playbooks, deduplication warning, A/B holdout trial before voucher spend, Ch7 `Start small → Prove value → Scale`.

---

## Live Demo Runbook (3 Minutes — Zero Failure Checklist)

**Before entering the presentation room:**
- **Option A — Instant Cloud Live Demo (Recommended / Zero Setup & Backup):**
  1. Open https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/ in a browser tab before your slot.
  2. Verify the green sidebar badge reads **`● MongoDB Atlas (Cloud Live)`** with all 5 collections loaded (`266,123` total docs).
- **Option B — Local MongoDB 7.0 + Localhost:**
  1. Run `.\scripts\start_mongodb.ps1` and confirm `mongod` is listening on `127.0.0.1:27017`.
  2. Start Streamlit in a dedicated terminal: `.\.venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py --server.port 8501`.
  3. Open `http://localhost:8501` and verify sidebar shows green **`● MongoDB 7.0 (Live)`** badge.
- Keep `outputs/logs/stage1.log`, `stage2_etl.log`, `stage2_ml.log` open in a second terminal tab as instant pipeline evidence.

**During the live demo (3 min exact):**
- **0:00–0:30 (Pipeline & MongoDB proof):** Show `mongosh` running `countDocuments()` across all 5 collections and one `merchant_kpis` document containing embedded `monthly_traffic`.
- **0:30–1:30 (Tab 1 — Campaign & ROI Planner):** Slide Review Capacity (`10%` → `20%` → `10%`) and `Incremental Attribution (%)` (`50%` → `100%` → `50%`) to demonstrate why only D1 breaks even under conservative assumptions; switch `Ranking Model` (`GBT` ↔ `LR`) in the sidebar to show live multi-model comparison; click CSV export.
- **1:30–2:15 (Tab 2 & Tab 3 — Personas, Demographics & Store Drill-Down):** Filter by a persona; point out the Age/Gender breakdown charts; switch to Tab 3 to show the Eligible Stores Volume vs. Lift scatter leaderboard, pick a high-volume merchant to display embedded MongoDB `monthly_traffic[]` + export single-store CSV.
- **2:00–2:40 (Tab 4 & Tab 5 — Threshold & Live MongoDB Lookup):** Drag the model/cohort-aware Decision Threshold slider to show live Precision/Recall/Accuracy trade-offs; open Tab 5 `Search Custom user_id / merchant_id` to demonstrate a timed live indexed query against MongoDB Atlas (`user_profiles` 212k + `scored_pairs` 52k), then tweak What-If sliders to show the anchored surrogate delta.
- **2:40–3:00 (Tab 6 — Visual Data Lineage & Live MongoDB Inspector):** Open Tab 6 to show the interactive Visual Data Lineage Explorer, real raw CSV vs. Gold Parquet sample records, monthly funnel/compression audit, and live MongoDB Atlas collection & index inspector.

---

## Top 10 Expected Lecturer Q&A (Authoritative Answers)

1. **Why did you use both Parquet AND MongoDB instead of just one?**  
   *Parquet provides columnar compression (Snappy) and partition pruning (`month=5..11`) optimized for Spark's 54.9M-row analytical scans, while MongoDB 7.0 serves low-latency operational document lookups (`scored_pairs`, `merchant_kpis` with embedded monthly arrays, and `user_profiles`) via compound indexes for the live BI dashboard.*
2. **Why not use GridFS or dump raw CSVs into MongoDB?**  
   *Dumping binary archives into GridFS offers no queryable document schema or indexing. We deliberately modeled normalized/embedded NoSQL collections (`pipeline_runs`, `user_profiles`, `merchant_kpis`, `scored_pairs`, `model_metrics`) with compound indexes tailored to dashboard access patterns.*
3. **Why choose Spark MLlib instead of scikit-learn or DuckDB?**  
   *With 54.93M behavioral rows (1.91 GB), Spark's distributed memory execution, explicit `StructType` ingestion, semi-joins, and broadcast joins scale horizontally beyond single-node RAM, matching CCS4406 Chapter 3 & 4 principles.*
4. **Why is ROC-AUC ~0.65 (Test ROC-AUC 0.6521; PR-AUC 0.1159 vs 0.0605 baseline) rather than 0.95?**  
   *Predicting 6-month repeat purchases after a single festival lacks unobserved real-world drivers (prices, discounts, shipping quality, competitor offers). More importantly, Accuracy is deceptive (~93.95% for an all-zero model); our business objective is ranking top-decile prospects, where GBT delivers 2.341× Lift (95% CI: 2.194×–2.483×) over random.*
5. **How did you prevent data leakage?**  
   *Three controls: (a) excluded 46 post-cutoff events on 12 November; (b) performed a strict buyer-disjoint 60/20/20 split so no buyer appears in two splits; (c) tuned thresholds and selected the champion model strictly on validation AP before touching the test set.*
6. **Why include `user_info_format1.csv` if demographics have weak signal?**  
   *Rather than silently dropping it, we audited missingness, engineered a clean `has_demographic_info` indicator, One-Hot Encoded age/gender in Spark MLlib, and ran a formal ablation study quantifying its exact impact on AP and AUC.*
7. **Why use `um_has_prior_touch` instead of filling recency gaps with 185?**  
   *Using an arbitrary sentinel value like 185 biases linear models (Logistic Regression) by pretending "no prior touch" equals 185 days of inactivity. Pairing a 0/1 indicator with `0` recency eliminates that distortion.*
8. **Why report both Global Lift and Within-Store Lift?**  
   *Global ranking can favor naturally loyal stores. Evaluating per-store Top-10% quotas across merchants with ≥50 test pairs confirms the model genuinely discriminates between buyers *inside* the same store.*
9. **Why does K-Means show higher Silhouette at K=2 yet you show K=4 personas?**  
   *We transparently report both: K=2 maximizes mathematical separation, while K=4 decomposes shoppers into operationally actionable personas (Casual Browsers, Focused Buyers, Active Explorers, Power Shoppers) with distinct repeat rates for CRM targeting.*
10. **Can the model guarantee extra revenue or prove causality?**  
    *No — observational logs lack prices, margins, and randomized treatment assignment. Our recommendation is a randomized within-store A/B holdout trial measuring incremental net margin after contact costs and opt-outs before scaling spend.*
