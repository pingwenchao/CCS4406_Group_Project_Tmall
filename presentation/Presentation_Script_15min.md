# CCS4406 Big Data Analytics — Unified 15-Minute Presentation & Live Demo Master Script (Group 8)

**University:** Universiti Putra Malaysia (UPM), Faculty of Computer Science and Information Technology  
**Course:** CCS4406: Big Data Analytics (First Semester 2026/2027)  
**Lecturer:** Dr. Fatin Izzati binti Ramli  
**Group:** Group 8  
**Project Title:** Predicting Repeat Purchases After Tmall's Double 11 — An End-to-End Medallion Parquet Lake, MongoDB 7.0 / Atlas, Apache Spark 3.5, and Live Streamlit Cloud BI Pipeline  
**Submission Deadline:** 3 January 2027, 5:00 PM  
**Total Time:** **15:00** (**12:00** Slides 1–12 + Live Cloud Demo | **3:00** Lecturer Q&A)  
**Slides File:** `presentation/CCS4406_Group_Project_Presentation.pdf` / `.pptx` (12 slides)

---

## 1. Group 8 Speaker & Timing Allocation

> **Open Slot Selection:** **PING WENCHAO (`226969`)** is assigned to **Part 1 (Slides 1–3)**. The remaining Group 8 teammates may choose **Slots 2–5** below:  
> *Teammate pool: `LI JIATONG (226802)` · `SUMAIA ISLAM (231836)` · `PAN ZIHENG (226922)` · `ZHANG JIAQIAN (227179)`*

| Slot | Time | Speaker | Role | Slides / Live Demo Covered | Spoken Words (EN) |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **1** | `0:00 – 2:00` | **PING WENCHAO (`226969`)** | Project Lead / PM | **Slides 1–3** (Opening, Business Problem, 54.93M-row Dataset & SHA-256) | **264** words |
| **2** | `2:00 – 4:00` | **Speaker 2 `[TBD — To Be Chosen]`** | Data Engineer | **Slides 4–5** (4-Layer Architecture, Bronze Parquet `3.84×`, Star-Schema & MongoDB Atlas) | **247** words |
| **3** | `4:00 – 6:00` | **Speaker 3 `[TBD — To Be Chosen]`** | ETL Engineer | **Slides 6–7** (Data Quality Audit, Monthly Surge, 36-Feature PySpark SQL ETL & Anti-Leakage) | **250** words |
| **4** | `6:00 – 8:30` | **Speaker 4 `[TBD — To Be Chosen]`** | ML Scientist | **Slides 8–10** (LR/RF/GBT, `94.07%` Accuracy Trap, Ablation, `2.34×`/`1.92×` Lift, Feature Importance & K-Means) | **342** words |
| **5** | `8:30 – 12:00` | **Speaker 5 `[TBD — To Be Chosen]`** | BI & Cloud Lead | **Slide 11 + Live Demo (2:30, Tabs 1–6 + Atlas Inspector) + Slide 12** (Playbooks, PDPA, Rollout & Closing) | **448** words |
| **Q&A** | `12:00 – 15:00` | **All Group 8 Members** | Team | Lecturer Q&A (role-matched in Section 5) | — |

---

## 2. Pre-Presentation Zero-Failure Checklist (2 Minutes Before Presenting)

### 2.1 Open These 4 Browser Tabs Left-to-Right (Before Your Slot)

| Order | Browser Tab | URL | Where to Pre-Position |
| :---: | :--- | :--- | :--- |
| **Tab 1** | **Original Dataset** | https://www.kaggle.com/datasets/siddikaatiya/tmall-tianchi4 | File list showing `user_log_format1.csv` (`1.91 GB`) |
| **Tab 2** | **GitHub & Colab** | https://github.com/pingwenchao/CCS4406_Group_Project_Tmall *(Colab ready in bookmark: [Open Notebook](https://colab.research.google.com/github/pingwenchao/CCS4406_Group_Project_Tmall/blob/main/notebooks/CCS4406_Tmall_Colab_Pipeline.ipynb))* | Root directory showing `src/`, `notebooks/`, `scripts/`, `report/`, `presentation/` |
| **Tab 3** | **MongoDB Atlas** | https://cloud.mongodb.com/ | Pre-logged in → `Cluster0 → Browse Collections → ccs4406_tmall_analytics` (expand 1 `merchant_kpis` doc) |
| **Tab 4** | **Live Dashboard** | https://ccs4406groupprojecttmall-vw59rpxdchtafvhtrftavg.streamlit.app/ | Pre-woken! Confirm green **`● MongoDB Atlas (Cloud Live)`** badge (`266,123` docs) |

*(Backup slide file: open `presentation/CCS4406_Group_Project_Presentation.pdf` in full-screen presentation mode alongside the browser tabs so switching between slides and live demo takes one Alt+Tab.)*

### 2.2 Four Anti-Failure Rules & Offline Fallback
1. **Wake Streamlit Cloud 5 minutes early** so the free container is already warm and loads instantly.
2. **Never click `Run All` in Google Colab during Q&A** — a full 54.93M-row Spark run takes ~11 minutes. Use Colab strictly to show reproducible code.
3. **Keep MongoDB Atlas logged in before stepping up** to avoid entering passwords or 2FA on the projector.
4. **Offline Backup (if classroom Wi-Fi drops):** Run in PowerShell:
   ```powershell
   cd "C:\Users\Wencharl\.gemini\antigravity\scratch\CCS4406_Group_Project_Tmall"
   .\scripts\start_mongodb.ps1
   .\.venv\Scripts\streamlit.exe run src\stage3_dashboard\app.py --server.port 8501
   ```
   Then open `http://localhost:8501` and present the identical 6-tab dashboard offline.

---

## 3. Full Word-for-Word Script (Slides 1–12 + Live Cloud Demo)

> **Delivery Tip:** Read calmly at ~130–135 words per minute. All technical numbers are locked to verified `outputs/metrics/` artifacts. Speak clearly on transitions so the handoff between Group 8 members feels cohesive.

---

### PART 1 — PING WENCHAO (`226969`) | `0:00 – 2:00` | Slides 1–3

#### Slide 1 — Title & Team (`0:00 – 0:30`)
- **`[SCREEN]`** Slide 1 (`Predicting Repeat Purchases After Tmall's Double 11`)

**English Verbatim:**
> "Good morning, Dr. Fatin Izzati binti Ramli, and hello everyone. We are Group 8, presenting our CCS4406 Big Data Analytics project: *Predicting Repeat Purchases After Tmall's Double 11*. Today, our five members will walk you through how we built an end-to-end pipeline connecting a month-partitioned Parquet data lake, MongoDB 7.0 and MongoDB Atlas, Apache Spark 3.5, and a live Streamlit Cloud dashboard—followed by a live demonstration."

**中文对照：**
> 早上好，Dr. Fatin Izzati binti Ramli，大家好。我们是第 8 组，今天展示 CCS4406 大数据分析项目——《天猫双十一复购预测》。接下来我们五位组员将介绍如何打通按月分区的 Parquet 数据湖、MongoDB 7.0 与 Atlas、Apache Spark 3.5 以及云端 Streamlit 仪表板，并进行现场实时演示。

---

#### Slide 2 — Business Problem & Project Objectives (`0:30 – 1:15`)
- **`[SCREEN]`** Slide 2 (`Business Problem and Project Objectives`)
- **`[ACTION]`** Gesture to the four KPI tiles (`260,864`, `6.12%`, `Top 10%`, `4 Tools`).

**English Verbatim:**
> "Let's start with the business problem. Huge promotions like Double 11 bring waves of first-time shoppers to Tmall stores. Yet across 260,864 historical new buyer-merchant pairs, only 6.12 percent—or 15,952 pairs—came back to buy from the same store within six months. That means roughly 94 percent never return. Because voucher and SMS budgets are limited, sending coupons to everyone wastes money on low-intent browsers and subsidizes buyers who would come back anyway. Our goal is therefore accurate ranking—finding the top 10 percent most likely repeat buyers—by integrating four distinct big data tools: Parquet storage, MongoDB, Apache Spark, and a live interactive BI dashboard."

**中文对照：**
> 先看业务问题。双十一等大促会给天猫店铺带来大批新访客，但在 260,864 对历史新买家—商家关系中，只有 6.12%（15,952 对）在六个月内复购，约 94% 不再回来。由于优惠券和短信预算有限，无差别群发既浪费钱，又补贴了本来就会复购的人。因此，我们的核心目标是做精准排序——在有限触达容量（前 10%）内锁定高潜新买家，并真实集成四套大数据工具：Parquet、MongoDB、Apache Spark 和交互式 BI 仪表板。

---

#### Slide 3 — Dataset Scale & Provenance (`1:15 – 2:00`)
- **`[SCREEN]`** Slide 3 (`Dataset Scale and Provenance`)
- **`[ACTION]`** Point to `user_log_format1.csv` (`1,821.72 MiB`, `54,925,330` rows) and the SHA-256 note.

**English Verbatim:**
> "Why does this problem genuinely require big data tools? Our dataset comes from Alibaba Tianchi's IJCAI-15 Repeat Buyers competition, downloaded from its public Kaggle mirror and verified with a SHA-256 checksum. The core behavioral log, `user_log_format1.csv`, contains 54.93 million rows totaling 1.82 GiB uncompressed. That is 549 times above the 100,000-row course minimum and 52 times larger than Excel's row limit. We also integrate `user_info_format1.csv` with 424,170 buyer profiles and `train_format1.csv` with ground-truth labels, while strictly excluding `test_format1.csv` because it contains no labels. Next, my teammate will explain our architecture and Stage 1 storage design."

**中文对照：**
> 为什么必须用大数据工具？数据来自阿里天池 IJCAI-15 复购预测竞赛公开镜像，经过 SHA-256 校验防篡改。核心行为日志 `user_log_format1.csv` 有 5,493 万行、1.82 GiB，超过课程 10 万行门槛 549 倍，也是 Excel 行数上限的 52 倍。同时我们整合了 424,170 条买家画像和带标签训练集，并严格排除了无标签的 `test_format1.csv`。下面由我的组员介绍系统架构与第一阶段存储设计。

---

### PART 2 — Speaker 2 `[TBD — To Be Chosen]` (Data Engineer) | `2:00 – 4:00` | Slides 4–5

#### Slide 4 — End-to-End Architecture Blueprint (`2:00 – 2:55`)
- **`[SCREEN]`** Slide 4 (`End-to-End Architecture Blueprint`)
- **`[ACTION]`** Move hand left-to-right across Layers 1 → 2 → 3 → 4.

**English Verbatim:**
> "Thank you, Wenchao. Here is our four-layer end-to-end architecture. Every layer connects programmatically with no manual CSV copy-paste or static HTML exports. In Layer 1, our Python downloader fetches the Kaggle archive and checks its SHA-256 digest. In Layer 2, we use polyglot persistence—combining a month-partitioned Medallion Parquet lake for heavy analytical scans with MongoDB 7.0 locally and MongoDB Atlas in the cloud for fast operational lookups. In Layer 3, Apache Spark 3.5.4 handles PySpark SQL ETL, 36-feature engineering, three supervised MLlib models, and K-Means clustering. Finally, Layer 4 is a live Streamlit Cloud dashboard querying MongoDB Atlas directly. Notice the same modular `src/` code runs both on local Windows and in our 24-cell Google Colab notebook."

**中文对照：**
> 谢谢文超。这是我们的四层端到端架构，各层通过代码和共享 Schema 自动串联，没有任何手动拷表或静态 HTML。第一层自动下载并做 SHA-256 校验；第二层采用多模存储——Parquet 数据湖负责大规模分析扫描，本地 MongoDB 7.0 与云端 Atlas 负责低延迟业务查询；第三层用 Apache Spark 3.5.4 完成 ETL、36 维特征、三个监督模型和 K-Means 聚类；第四层是由 MongoDB Atlas 实时驱动的 Streamlit 云端仪表板。同一套 `src/` 代码同时支持本地 Windows 和 24 个单元格的 Google Colab 复现。

---

#### Slide 5 — Stage 1: Partitioned Storage, Star-Schema & MongoDB (`2:55 – 4:00`)
- **`[SCREEN]`** Slide 5 (`Stage 1: Partitioned Storage, Star-Schema, and MongoDB`)
- **`[ACTION]`** Point to `3.84x` compression tile and the `scored_pairs` / `merchant_kpis` index rows.

**English Verbatim:**
> "Zooming into Stage 1, Spark reads the raw CSV using an explicit `StructType` schema and writes Snappy-compressed Bronze Parquet partitioned by month from May to November. This avoids creating millions of tiny files, enables partition pruning, and shrinks storage from 1,821.7 MiB down to 475.0 MiB—a 3.84-times compression saving 73.9 percent of disk space. In our dimensional star schema, `scored_pairs` acts as the fact table, linked to `user_profiles`, `merchant_kpis`, and monthly traffic. In MongoDB, we hold 266,123 structured documents across five collections—never dumping raw zips into GridFS. Each `merchant_kpis` document embeds a seven-month `monthly_traffic` array so store charts load in one query, and `scored_pairs` uses compound indexes like `(merchant_id, gbt_prob DESC)` for sub-second dashboard filtering. I will now hand over to my teammate for Stage 2A data cleansing and features."

**中文对照：**
> 具体到第一阶段，Spark 用显式 `StructType` 读取 CSV，按 5 至 11 月分区写入 Snappy 压缩的 Bronze Parquet，既避免海量小文件又支持分区裁剪，体积从 1,821.7 MiB 压至 475.0 MiB（3.84 倍压缩，节省 73.9% 空间）。星型模型中，`scored_pairs` 作为事实表关联买家、商家和时间维度。MongoDB 绝不是往 GridFS 塞压缩包，而是设计了 5 个索引集合共 266,123 条文档：`merchant_kpis` 内嵌 7 个月流量数组实现单次查询，`scored_pairs` 建立复合索引保障仪表板秒级筛选。下面请我的组员讲第二阶段 A 的数据清洗和特征工程。

---

### PART 3 — Speaker 3 `[TBD — To Be Chosen]` (ETL Engineer) | `4:00 – 6:00` | Slides 6–7

#### Slide 6 — Stage 2A: Data Quality Audit & Monthly Traffic (`4:00 – 5:00`)
- **`[SCREEN]`** Slide 6 (`Stage 2A: Data Quality Audit and Monthly Traffic`)
- **`[ACTION]`** Point to the November spike (`20.6M`) and the cleansing summary box.

**English Verbatim:**
> "Thank you. Before training any model, we ran an automated column-level quality audit in PySpark. First, we found and removed 46 clicks dated November 12—one day after Double 11—so future leakage could never sneak into our features. That left 54,925,284 clean events. Second, `brand_id` had 91,015 missing values; instead of dropping valid orders, we flagged missingness and counted only distinct known brands. Third, 13.75 million rows—25.03 percent—look like exact duplicates only because `time_stamp` has no hour or minute. Dropping them blindly would erase real repeated browsing, so we kept and documented them. We also cleaned `user_info` demographics rather than ignoring that file, reaching 98.7 percent pair coverage. On the left, just eleven days in November hit 20.6 million events—2.4 times all of October."

**中文对照：**
> 谢谢。建模前我们用 PySpark 做了自动化列级质量审计：第一，剔除 46 条 11 月 12 日的越界点击以防未来信息泄露，保留 54,925,284 条干净记录；第二，91,015 条 `brand_id` 缺失未删行，而是打标并仅统计已知品牌数；第三，1,375 万行（25.03%）看起来完全重复是因为时间戳缺少时分秒，盲删会误伤高意向反复浏览，因此量化后保留；第四，清洗整合了 `user_info`（配对覆盖率 98.7%）。左图可以看到，11 月仅 11 天就产生 2,060 万条事件，是 10 月整月的 2.4 倍。

---

#### Slide 7 — Stage 2A: 36-Feature PySpark SQL ETL (`5:00 – 6:00`)
- **`[SCREEN]`** Slide 7 (`Stage 2A: 36-Feature PySpark SQL ETL`)
- **`[ACTION]`** Point to `Pair-Level (um_*)` and the two bottom cards (`PySpark Join Optimization` & `Leakage Prevention`).

**English Verbatim:**
> "Next, our PySpark SQL ETL turns those 55 million events into a clean Gold feature matrix of 260,864 buyer-merchant pairs by 36 features, with zero nulls and zero NaNs. These cover five groups: 9 buyer-level loyalty features, 6 merchant-level popularity features, 14 pair-interaction features, 4 affinity ratios showing share of wallet, and 3 cleaned demographic fields. To keep Spark fast on 55 million rows, we used a `LEFT SEMI JOIN` to restrict pair aggregations strictly to labeled keys, and a `BROADCAST JOIN` for the 1,993-merchant table. Notice one careful detail: instead of filling missing pre-Double-11 recency with an arbitrary sentinel like 185 days, we paired zero recency with a binary `um_has_prior_touch` flag so linear models stay unbiased. Next, my teammate will present our modeling and evaluation results."

**中文对照：**
> 随后 PySpark SQL ETL 将 5,500 万条日志聚合为 260,864 对 × 36 维特征的 Gold 矩阵，并验证零空值、零 NaN，涵盖 5 大类：买家习惯（9）、商家热度（6）、买家—商家交互（14）、偏好占比（4）和人口统计（3）。性能上使用 `LEFT SEMI JOIN` 将聚合限定在有标签键上，并用 `BROADCAST JOIN` 加速关联 1,993 家店铺。细节上我们没有用 `185` 这种哨兵值填充无前置浏览记录，而是用 `um_has_prior_touch` 0/1 标志位配 `0` 天数，避免扭曲线性模型。下面请我的组员介绍建模与评估结果。

---

### PART 4 — Speaker 4 `[TBD — To Be Chosen]` (ML Scientist) | `6:00 – 8:30` | Slides 8–10

#### Slide 8 — Multi-Model Spark MLlib Comparison (`6:00 – 6:55`)
- **`[SCREEN]`** Slide 8 (`Stage 2B: Multi-Model Spark MLlib Comparison`)
- **`[ACTION]`** Point to the clean model table (`Logistic Reg.`, `Random Forest`, `GBT (Champion)`) and PR curve.

**English Verbatim:**
> "Thank you. Because one shopper can visit multiple stores, random splitting would leak buyer history across sets. We used a strict buyer-disjoint 60-20-20 split by `user_id` and asserted zero buyer overlap. On the held-out test set of 52,063 pairs, only 5.93 percent are repeats. That means predicting 'no repeat' for everyone gives 94.07 percent accuracy while catching zero real buyers. So we evaluated using Precision-Recall AUC rather than accuracy. Comparing three Spark MLlib models, L2-scaled Logistic Regression reached 0.1130 Test AP and 0.6459 ROC-AUC—beating Random Forest at 0.1050 AP because smooth linear boundaries handle sparse ratios well. Gradient Boosted Trees won across every metric: 0.1238 validation AP, 0.1159 test AP, 0.6521 ROC-AUC, and 0.0547 Brier score. Our ablation study also proved removing `user_info` changes Test AP by only minus 0.00039, so behavior strongly dominates demographics."

**中文对照：**
> 谢谢。由于同一买家可能逛多家店，随机切分会泄露历史画像，因此我们按 `user_id` 做严格零重叠的 60/20/20 切分。留出测试集共 52,063 对，复购率仅 5.93%，全部预测“不复购”也能拿 94.07% 准确率，所以必须看 PR-AUC。对比三种 Spark MLlib 模型：正则化逻辑回归测试 AP 0.1130、AUC 0.6459，优于随机森林（0.1050）；梯度提升树（GBT）全面领先：验证 AP 0.1238、测试 AP 0.1159、AUC 0.6521、Brier 0.0547。消融实验同时证明剔除人口统计后测试 AP 仅变动 -0.00039，行为特征占主导。

---

#### Slide 9 — Operational Lift & Within-Store Validation (`6:55 – 7:40`)
- **`[SCREEN]`** Slide 9 (`Operational Lift and Within-Store Validation`)
- **`[ACTION]`** Point to the monotonic decile drop (`D1 13.9% → D10 3.0%`) and bottom four KPI tiles.

**English Verbatim:**
> "In marketing terms, what matters is lift. Across descending GBT score deciles, the repeat rate falls smoothly from 13.9 percent in D1 down to 3.0 percent in D10. Targeting just the top 10 percent—5,206 pairs—captures 723 repeats, which is 23.4 percent of all future repeats. That gives a 2.34-times Lift over random, with a 1,000-iteration buyer-level bootstrap 95 percent confidence interval of 2.19 to 2.48. To make sure our model isn't simply picking naturally loyal big stores, we enforced an independent 10 percent quota inside each of 246 merchants having at least 50 test pairs. It still found 374 repeats versus 195 expected at random—a solid 1.92-times within-store Lift."

**中文对照：**
> 落到业务上最重要的是 Lift。按 GBT 得分十分位降序排列，复购率从 D1 的 13.9% 单调下降到 D10 的 3.0%。只触达前 10%（5,206 对）就能捕获 723 个复购（占总复购 23.4%），相对随机达到 2.34 倍 Lift（1,000 次买家级 Bootstrap 95% 置信区间 2.19–2.48）。为排除“只挑大店”的偏差，我们在 246 家至少有 50 对样本的店铺内部各自取前 10%，仍抓到 374 个复购（随机预期 195），实现 1.92 倍店内 Lift。

---

#### Slide 10 — Feature Importance & K-Means Personas (`7:40 – 8:30`)
- **`[SCREEN]`** Slide 10 (`Feature Importance and K-Means Personas`)
- **`[ACTION]`** Point briefly to the top bars (`um_distinct_items`, `m_buy_to_event_ratio`, `um_buys`) and the 4-row persona table.

**English Verbatim:**
> "Looking at explainability, the top predictors are pair item breadth (`um_distinct_items`), merchant conversion ratio (`m_buy_to_event_ratio`), and pair purchases (`um_buys`). For unsupervised segmentation using Spark MLlib K-Means, we transparently report that K equals 2 achieves the highest mathematical silhouette score at 0.524. However, for real CRM campaigns, K equals 4 at 0.407 separates shoppers into four actionable personas: Casual Browsers at 4.64 percent repeat rate, Focused Buyers with a high 28.6 percent buy ratio, Active Explorers at 6.09 percent, and Power Shoppers at 7.31 percent. Now my teammate will demonstrate our live cloud dashboard and close with business recommendations."

**中文对照：**
> 可解释性方面，最重要的三个特征是店内浏览商品广度、商家转化率以及本对购买次数。在 Spark MLlib K-Means 聚类中，我们透明披露 K=2 轮廓系数最高（0.524），但业务落地选用 K=4（0.407）拆分出四类可运营人群：随手浏览型（4.64%）、目标明确型（购买率 28.6%）、积极探索型（6.09%）以及高活忠实型（7.31%）。下面请我的组员现场演示云端仪表板并总结商业建议。

---

### PART 5 — Speaker 5 `[TBD — To Be Chosen]` (BI & Cloud Lead) | `8:30 – 12:00` | Slide 11 + Live Demo + Slide 12

#### Slide 11 — Transition to Live Cloud Demo (`8:30 – 8:50`)
- **`[SCREEN]`** Slide 11 (`Stage 3: Live MongoDB Atlas Dashboard and Logs`) → then **`Alt+Tab` to Browser `Tab 4` (Live Streamlit Cloud Dashboard)**

**English Verbatim:**
> "Thank you. Slide 11 shows our terminal PySpark execution logs and MongoDB verification side by side with our deployed Streamlit Cloud app. Rather than showing static screenshots, let me switch right into our live cloud dashboard powered by MongoDB Atlas."

**中文对照：**
> 谢谢。第 11 页左图是我们部署在云端的仪表板，右图是 PySpark 运行日志和 MongoDB 核验记录。下面我直接切换到由 MongoDB Atlas 实时驱动的线上仪表板进行现场演示。

---

#### Live Demo Walkthrough (`8:50 – 11:20`, 2 minutes 30 seconds exact)

1. **`[8:50 – 9:20 | Tab 1 — Campaign & ROI Planner]`**
   - **`[ACTION]`** Point to green **`● MongoDB Atlas (Cloud Live)`** badge (`266,123` docs). Drag **`Incremental Attribution (%)`** `50% → 100% → 50%`. Switch sidebar **`Ranking Model`** `GBT → LogisticRegression → GBT`.
   - **EN:** "In the sidebar, you can see the green **MongoDB Atlas Cloud Live** badge and all five collections totaling 266,123 live documents. In **Tab 1**, notice our **Incremental Attribution slider**. At an optimistic 100 percent assumption, deciles D1 through D3 look profitable. Under a conservative 50 percent assumption, **only D1 breaks even**—which is why we warn against over-spending without an A/B test. From the sidebar, managers can also switch live between GBT, Logistic Regression, and Random Forest to recalculate lift and export target lists."
   - **中文：** 指绿色 Atlas 在线徽章和 26.6 万文档；拖动增量归因滑块对比 100% 与 50% 下盈亏线（保守假设仅 D1 盈利）；切换 GBT/LR 展示多模型实时联动。

2. **`[9:20 – 9:45 | Tab 2 — Customer Segments & Tab 3 — Merchant Drill-Down]`**
   - **`[ACTION]`** Click **Tab 2**, scroll briefly past **Age / Gender** repeat-rate charts. Click **Tab 3**, point to the **Volume vs. Lift** scatter plot and Top 10 table (mention embedded `monthly_traffic[]` + store CSV export).
   - **EN:** "**Tab 2** pairs our four K-Means personas with tailored playbooks and confirms visually that age and gender show modest variation compared with behavior. **Tab 3** displays our 246 eligible stores on a Volume-versus-Lift scatter leaderboard; clicking any store reads its embedded seven-month MongoDB `monthly_traffic` array and exports a single-store outreach CSV."
   - **中文：** 展示 Tab 2 人群画像及性别年龄图；切换 Tab 3 展示 246 家店铺散点排行、内嵌月度流量和单店 CSV 导出。

3. **`[9:45 – 10:20 | Tab 4 — Model Performance & Tab 5 — Live MongoDB Lookup]`**
   - **`[ACTION]`** Click **Tab 4** and nudge the **Decision Threshold** slider slightly. Click **Tab 5**, switch to **`Search Custom user_id / merchant_id`**, show the green timed MongoDB Atlas query banner, then drag **`Additional Favourites / Saves (+)`** to `+3`.
   - **EN:** "**Tab 4** lets technical reviewers inspect all three models, ablation results, and drag the live Decision Threshold slider to watch Precision, Recall, and Accuracy shift against the 94.07 percent baseline. In **Tab 5**, searching a custom ID runs a **live indexed query straight to MongoDB Atlas** across 212,062 user profiles and 52,063 scored pairs in around 300 milliseconds. Dragging 'Additional Saves' up by three shows directional What-If sensitivity anchored to the stored GBT score."
   - **中文：** Tab 4 拖动阈值看精确率/召回率变化；Tab 5 展示实时索引查 MongoDB Atlas 耗时（~300 ms）及收藏 +3 的 What-If 敏感性。

4. **`[10:20 – 11:05 | Tab 6 — Visual Data Lineage & Live MongoDB Inspector]`**
   - **`[ACTION]`** Click **Tab 6**, flip the radio quickly across **`① Raw Data`** → **`② Cleansing & 36-Feature ETL`** → **`③ Gold & Scored`** → **`④ Live MongoDB NoSQL Inspector`** (`merchant_kpis` → `scored_pairs`), and briefly mention Tab 3 (Atlas Console) if asked.
   - **EN:** "Finally, **Tab 6** gives full transparency from raw source to cloud database. Using the four-step visual explorer, you can inspect the exact raw CSV sample with missing brands, see how Stage 2A cleans 46 leakage clicks into 36 zero-null features, compare Before versus After records, and open the **Live MongoDB Inspector** to run real-time `count_documents()` and `list_indexes()` directly against Atlas. Our exact source code and 24-cell Google Colab notebook are also linked on GitHub for one-click cloud reproducibility."
   - **中文：** 在 Tab 6 快速点过 ①原始脏数据 → ②清洗与 36 维特征 → ③前后对比 → ④实时 MongoDB 集合与索引检查器，强调 GitHub 与 Colab 一键可复现。

*(Fast-Track Tip: If running behind clock at 10:15, skip Tab 2 & Tab 4 clicks and jump straight from Tab 1 → Tab 5 lookup → Tab 6 Inspector, saving 45 seconds without losing live evidence.)*

---

#### Slide 12 — Business Recommendations, Rollout & Closing (`11:05 – 12:00`)
- **`[SCREEN]`** `Alt+Tab` back to **Slide 12** (`Business Recommendations and Rollout Plan`)

**English Verbatim:**
> "To wrap up on Slide 12, we recommend four clear retention actions: prioritize paid voucher trials on D1 while deduplicating the 263 overlapping multi-store buyers; send wishlist nudges to Active Explorers; offer VIP early access rather than deep discounts to Focused and Power Shoppers; and keep Casual Browsers on zero-cost app notifications. Because observational logs lack product prices, margins, and randomized controls, predictive Lift does not automatically equal extra profit. We therefore recommend a phased rollout: pilot a randomized within-store A/B holdout on D1 and D2, measure true incremental margin and opt-out rates, and scale only where net ROI stays positive. All IDs remain pseudonymized in alignment with Malaysia's PDPA 2010. Thank you very much—Group 8 is now ready for your questions."

**中文对照：**
> 最后总结第 12 页的四条商业建议：D1 优先投放付费券试点并先做 263 名跨店重叠买家去重；积极探索型推心愿单提醒；目标明确型与高活忠实型给 VIP 抢先购而非深折；随手浏览型仅用零成本触达。由于观测日志缺少价格、利润与随机对照，预测 Lift 不等于必然增收，因此建议三步推进：先在 D1–D2 做店内随机 A/B 实验，核算真实增量利润和退订率，盈利后再扩大范围。全流程仅使用匿名 ID，符合马来西亚 PDPA 2010。非常感谢，第 8 组欢迎老师提问。

---

## 4. One-Glance Pocket Cue Card (Keep Printed or on Phone)

| Slide / Tab | Core Numbers to Remember | Signature Gesture / Click |
| :--- | :--- | :--- |
| **S1–S3** | `54.93M` rows · `1.82 GiB` (`52×` Excel) · `6.12%` (`15,952 / 260,864`) | Point to `user_log_format1.csv` & SHA-256 |
| **S4–S5** | `4` layers · `3.84×` Parquet (`475.0 MiB`, `73.9%` saved) · `266,123` Atlas docs | Trace L1→L4; highlight `monthly_traffic[]` |
| **S6–S7** | `-46` late clicks (`11/12`) · `91,015` null brands · `25.03%` dupes · `36` feats (`0` null) | Emphasize `um_has_prior_touch` + `SEMI JOIN` |
| **S8–S10** | `94.07%` trap · GBT AP `0.1159` / AUC `0.6521` · `2.34×` (`CI 2.19–2.48`) · `1.92×` (`246` stores) | Compare K=2 (`0.524`) vs K=4 (`4.64%–7.31%`) |
| **Live Demo** | `● Atlas Live` · `50%` → D1 only · `~300 ms` lookup · `①→④` Lineage | ROI slider + LR/GBT switch + Custom Search + Tab 6 |
| **S12** | `263` overlap · A/B holdout · PDPA 2010 | Close smoothly & invite Q&A (`12:00–15:00`) |

---

## 5. Top 10 Expected Lecturer Q&A (By Speaker Slot / Role)

1. **[Speaker 2 — Data Engineer] Why use BOTH Parquet AND MongoDB instead of putting all 54.93M rows into MongoDB?**  
   - **EN:** *"Polyglot persistence matches each workload to the right engine. Snappy-compressed Parquet partitioned by month excels at Spark's 54.9M-row columnar analytical scans (`3.84×` smaller), while MongoDB Atlas serves low-latency indexed document lookups across `266,123` curated records (`41.1 MiB`). Dumping raw zips into GridFS offers no queryable schema or indexing."*  
   - **中文要点：** Parquet 扛大规模分析扫描，MongoDB 扛低延迟索引服务（不用 GridFS 存压缩包）。

2. **[Speaker 2 — Data Engineer] What is the difference between running locally and running on Google Colab?**  
   - **EN:** *"Both execute the exact same modular `src/` code from GitHub. Locally we ran all 54.93M rows on permanent disk storage and synced outputs to Atlas. Google Colab runs natively on Linux with automatic OpenJDK 17 setup—no Hadoop `winutils` needed—and writes straight to Atlas because Colab's disk is temporary."*  
   - **中文要点：** 同一套 `src/`；本地有永久盘且已同步 Atlas；Colab 是免配置云端 Linux 复现入口。

3. **[Speaker 4 — ML Scientist] Why is ROC-AUC only 0.6521 instead of 0.90+?**  
   - **EN:** *"Six-month repeat buying lacks unobserved real-world factors like price, discounts, shipping speed, and competitor offers, so 0.65 ROC-AUC is realistic on IJCAI-15. Accuracy is misleading (`94.07%` for predicting all zeros); our business goal is top-decile ranking, where GBT achieves `2.34×` global lift and `1.92×` within-store lift."*  
   - **中文要点：** 缺价格/折扣/物流等变量，0.65 符合真实场景；关键看 Top-10% Lift（2.34× / 1.92×）而非 94.07% 虚假准确率。

4. **[Speaker 3 — ETL Engineer] How did you prevent data leakage?**  
   - **EN:** *"Three controls: first, we removed `46` post-cutoff clicks from November 12; second, we performed a strict buyer-disjoint `60/20/20` split by `user_id` with zero buyer overlap asserted; third, we selected models and tuned F1 thresholds strictly on the validation set before evaluating the held-out test set."*  
   - **中文要点：** 删 46 条 11/12 越界点击 + 按买家零重叠切分 + 仅验证集选模调阈值。

5. **[Speaker 3 — ETL Engineer] Why retain 13.75 million exact duplicate log rows (`25.03%`)?**  
   - **EN:** *"Because `time_stamp` only records month and day without hour, minute, or second, repeated views of the same item on the same day look identical. Dropping them would erase real high-intent browsing signals, so we quantified and transparently retained them."*  
   - **中文要点：** 无时分秒字段，同一天多次点击无法区分真假重复，盲删误伤高意向信号。

6. **[Speaker 3 — ETL Engineer] Why use `um_has_prior_touch` instead of filling missing recency with `185`?**  
   - **EN:** *"An arbitrary sentinel like `185` biases linear models like Logistic Regression into treating 'never visited before' as 185 days of inactivity. Pairing a `0/1` indicator with zero recency cleanly removes that distortion."*  
   - **中文要点：** 避免哨兵值扭曲线性模型权重。

7. **[Speaker 4 — ML Scientist] Why include `user_info_format1.csv` if ablation Test AP delta is only `-0.00039`?**  
   - **EN:** *"We never silently drop an available table by intuition. We audited missingness, cleaned and encoded age/gender, proved quantitatively via ablation that behavioral features dominate demographics, and retained them in `user_profiles` and Tab 2 for transparent CRM analysis."*  
   - **中文要点：** 不凭感觉丢表，清洗 + 消融量化证明“行为强于人口”，并保留供 CRM 查看。

8. **[Speaker 4 — ML Scientist] Why report both Global Lift (`2.34×`) and Within-Store Lift (`1.92×`)?**  
   - **EN:** *"Global ranking can look strong just by favoring naturally loyal flagship stores. Evaluating independent per-store 10% quotas across `246` eligible merchants (`≥50` test pairs) proves the model truly ranks buyers inside each individual storefront."*  
   - **中文要点：** 排除大店/高复购店偏差，证明单店内部同样有效。

9. **[Speaker 4 — ML Scientist] Why choose K=4 personas when K=2 has a higher Silhouette score (`0.524` vs. `0.407`)?**  
   - **EN:** *"We report both transparently: K=2 gives the strongest mathematical split, while K=4 separates buyers into four distinct, actionable CRM personas—Casual Browsers, Focused Buyers, Active Explorers, and Power Shoppers—with tailored marketing playbooks."*  
   - **中文要点：** 透明披露数学最优 K=2 与业务可落地 K=4 的权衡。

10. **[Speaker 5 / PING WENCHAO] Why default Incremental Attribution to `50%` in the ROI planner?**  
    - **EN:** *"Observational logs cannot separate organic repeat buyers from voucher-induced buyers. Using `50%` conservatively stress-tests profit—showing only D1 breaks even—and justifies running a randomized within-store A/B holdout trial before scaling coupon spend."*  
    - **中文要点：** 历史数据无法证明因果增量，50% 保守测试引出先做 A/B 对照实验。
