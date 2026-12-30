# CCS4406 Big Data Analytics — 原始数据集、数据处理全步骤与模型选择深度解析手册（中英双语版）
## Technical Deep Dive: Raw Dataset Anatomy, Step-by-Step ETL Engineering, Model Selection Rationale & Achieved Effects

**Course / 课程：** CCS4406: Big Data Analytics — Universiti Putra Malaysia (UPM)  
**Project / 项目：** Tmall Double 11 Repeat-Buyer Prediction (`Alibaba Tianchi IJCAI-15`)  
**Codebase Reference / 代码基准：** GitHub `main` @ `0adddad`  
**Verified Pipeline Artifacts / 数据来源：** `outputs/metrics/{download_manifest,stage1_storage_audit,data_quality_audit,model_metrics_summary,whatif_surrogate}.json`

---

## 目录 / Table of Contents
1. **Chapter 1 — 原始数据集深度剖析 / Raw Dataset Deep Dive**
2. **Chapter 2 — 数据处理每一步操作、工程原理与预期效果 / Step-by-Step ETL & Feature Engineering**
3. **Chapter 3 — 建模前特征变换与防泄露切分设计 / Pre-Modeling Transforms & Split Design**
4. **Chapter 4 — 模型选择原因、超参数调优、评估体系与达成效果 / Model Selection, Tuning & Evaluation**
5. **Chapter 5 — 多模持久化服务层与商业 ROI 决策逻辑 / Polyglot Persistence & ROI Economics**

---

## Chapter 1 — 原始数据集深度剖析 / Raw Dataset Deep Dive

### 1.1 业务场景与预测任务定义 / Business Problem & Prediction Formulation
- **中文：** 每年双十一（11 月 11 日），天猫商家通过大规模折扣吸引海量**新买家**首次下单。但统计显示，只有 **`6.12%`** 的“新买家–商家”对会在随后 6 个月内回到同一家店复购。发优惠券和触达短信都有真实成本，因此核心业务目标不是追求虚假的 `94%` 整体准确率，而是在有限营销预算下，对所有双十一新买家进行**复购倾向概率排序（Propensity Ranking）**，优先触达最可能复购的人群。
- **English:** Every Double 11 (Nov 11), Tmall merchants acquire waves of first-time buyers, yet only **`6.12%`** repurchase from the *same* merchant within the next 6 months. Because vouchers and outreach cost money, the true objective is **budget-constrained propensity ranking**—prioritizing high-probability pairs rather than chasing misleading 94% accuracy.

### 1.2 四张原始表关系图（ER Schema）与数据粒度 / Data Grain & Relationships

```text
                ┌─────────────────────────────────────────────────────────────────┐
                │   train_format1.csv  (预测主表 / Ground-Truth Labels)            │
                │   260,864 rows · 3.37 MiB                                       │
                │   Grain: 1 row = 1 (first-time buyer user_id × merchant_id)     │
                │   212,062 unique buyers · 1,993 unique merchants                │
                │   label ∈ {0, 1} → 15,952 repeats (6.12%) / 244,912 non (93.88%)│
                └──────────────┬──────────────────────────────────┬───────────────┘
                               │ 1:1 on user_id                   │ 1:N on (user_id, merchant_id = seller_id)
                               ▼                                  ▼
 ┌───────────────────────────────────────────┐   ┌──────────────────────────────────────────────────┐
 │  user_info_format1.csv (买家人口维表)      │   │  user_log_format1.csv (核心行为事实表)            │
 │  424,170 rows · 4.34 MiB                  │   │  54,925,330 rows · 1,821.72 MiB (1.91 GB)        │
 │  Grain: 1 row = 1 buyer                   │   │  Grain: 1 row = 1 event (click/cart/buy/fav)     │
 │  Cols: user_id, age_range, gender         │   │  Cols: user_id, item_id, cat_id, seller_id,      │
 │  (contains null / 0 / 2 missing encodings)│   │        brand_id, time_stamp (MMDD), action_type  │
 └───────────────────────────────────────────┘   └──────────────────────────────────────────────────┘

 [Excluded / 明确排除] test_format1.csv (261,477 rows · 3.13 MiB):
   No `label` column (blind Kaggle/Tianchi submission file) → Excluded from modeling & evaluation.
```

- **溯源校验 / Source Provenance:**
  - Original Competition: Alibaba Tianchi IJCAI-15 (`https://tianchi.aliyun.com/dataset/42`)
  - Kaggle Mirror: `siddikaatiya/tmall-tianchi4` (`759,310,665` bytes / `724.1 MiB` ZIP)
  - SHA-256 Digest: `57c1b9d797d8c8b8c5fc2c12bc5db68307a6f0465582fa56a3e26846ea2b72d3`

### 1.3 字段级字典与原始编码规则 / Column-Level Dictionary & Encoding Rules

#### A. `user_log_format1.csv`（`54,925,330` 行 / `1,821.72 MiB`）
| 列名 / Column | 原始类型 | 精确含义 / Meaning | 已知原始缺陷 / Raw Quirk |
| :--- | :---: | :--- | :--- |
| `user_id` | `int` | 匿名买家 ID / Pseudonymized buyer ID | `0` nulls |
| `item_id` | `int` | 匿名商品 ID / Product ID | `0` nulls |
| `cat_id` | `int` | 商品品类 ID / Product category ID | `0` nulls |
| `seller_id` | `int` | 商家 ID / Merchant ID | 列名与主表 `merchant_id` 不一致，需在 Silver 层重命名 |
| `brand_id` | `int` | 品牌 ID / Brand ID | **`91,015` 条空值（NULL）** |
| `time_stamp` | `string` | `MMDD` 日期字符串（如 `"1111"` = 11月11日） | **无时分秒精度**；含 **46 条 `"1112"` 越界未来事件** |
| `action_type` | `int` | `0`=点击 Click、`1`=加购 Cart、`2`=购买 Purchase、`3`=收藏 Favourite | `0` 非法值（全部在 `{0,1,2,3}` 内） |

#### B. `user_info_format1.csv`（`424,170` 行 / `4.34 MiB`）
| 列名 / Column | 编码含义 / Encoding Dictionary | 实测缺失统计 / Observed Missingness |
| :--- | :--- | :--- |
| `user_id` | 匿名买家 ID | 清洗时执行 `dropDuplicates(["user_id"])` 防 join 膨胀 |
| `age_range` | `1`: <18 · `2`: 18–24 · `3`: 25–29 · `4`: 30–34 · `5`: 35–39 · `6`: 40–49 · `7, 8`: ≥50 · **`0`/null**: Unknown | **`2,217` null** + **`92,914` zero (`0`)** |
| `gender` | `0`: Female (女) · `1`: Male (男) · **`2`/null**: Unknown | **`6,436` null** + **`10,426` two (`2`)** |

### 1.4 原始数据七大核心挑战审计 / Seven Core Raw Data Challenges

| # | 原始问题 / Raw Challenge | 精确量化 / Quantified Fact | 对后续建模的潜在危害 / Risk If Ignored |
| :---: | :--- | :--- | :--- |
| 1 | **真大数据体量** / Big Data Scale | `54,925,330` 行 / `1,821.72 MiB` CSV（Excel 上限 `52×`，课程 `100K` 门槛 `549×`） | 单机 Excel 直接崩溃，普通 pandas 内存易爆 |
| 2 | **时间穿越泄露** / Temporal Leakage | **46 条** `1112`（11 月 12 日）点击（全部 `action_type=0`） | 未来信息混入训练特征，造成评估失真 |
| 3 | **品牌缺失** / Missing `brand_id` | **`91,015` 条** NULL 值 | 盲目 `dropna()` 会误删 9.1 万条真实交易/点击 |
| 4 | **无秒级重复日志** / Exact Duplicates | **`13,750,198` 条**（`25.03%`）完全相同行 | 盲目 `dropDuplicates()` 会抹掉同日反复浏览的高意向信号 |
| 5 | **人口属性混编缺失** / Messy Demographics | `age` 含 `null`/`0`；`gender` 含 `null`/`2` | 直接当数值输入会被误解为“年龄大小/性别排序” |
| 6 | **极度类别不平衡** / Class Imbalance | 仅 **`6.12%`** 正样本（测试集 `5.93%`） | 全猜 `0` 也能拿 `94.07%` 准确率，Accuracy 完全失效 |
| 7 | **跨店买家重叠** / Multi-Store Buyers | `260,864` 对仅来自 `212,062` 唯一买家（平均每人 `1.23` 家店） | 按行随机切分会把同一买家泄露进训练与测试集 |

---

## Chapter 2 — 数据处理每一步操作、工程原理与预期效果 / Step-by-Step ETL & Engineering Rationale

### 2.1 Stage 0 — 数据采集与哈希溯源（`download_dataset.py` · `11.78s`）
- **具体操作 / Action:** 通过 Kaggle API 下载 `tmall-tianchi4` 压缩包至 `data/raw/tmall_kaggle.zip`，解压 4 个 CSV 到 `data/raw/format1/`，逐文件记录字节大小与行数，计算整体 **SHA-256 校验和**写入 `outputs/metrics/download_manifest.json`。
- **为什么 / Why:** 保证数据来源可追溯、完全可复现，杜绝“来源不明或手动裁剪小样本”质疑。
- **达成效果 / Effect:** 确认完整下载 `54,925,330` 行全量数据，哈希值锁定为 `57c1b9d7...`。

### 2.2 Stage 1 — 分布式入湖（Bronze Parquet）与初始 NoSQL 入库（`ingest_to_lake_and_mongo.py` · `85.49s`）
- **具体操作 / Action:**
  1. 使用 PySpark **显式 `StructType`** 定义 7 列类型读取 CSV（禁止 `inferSchema=True`）。
  2. 从 `time_stamp` 字符串截取 `month` (`5..11`) 和 `day` (`1..31`)。
  3. 调用 `.repartition("month").write.mode("overwrite").partitionBy("month").parquet(...)` 写入 **Snappy 压缩 Bronze Parquet**。
  4. 将 `212,062` 条初始买家画像写入 MongoDB `user_profiles`（建 `user_id` 唯一索引），将 `1,993` 家商家 **7 个月 `monthly_traffic[]` 嵌套数组**写入 `merchant_kpis`（建 `merchant_id` 唯一索引），并写入 `pipeline_runs`。
- **为什么 / Why:**
  - `StructType` 避免二次全表扫描推断类型；
  - 列式 Snappy Parquet 压缩率远高于文本 CSV，分析时支持 **列裁剪（Column Projection）**；
  - 按 `month` 分区支持 **分区裁剪（Partition Pruning）**，查 11 月双十一可直接跳过 5–10 月文件夹；
  - 商家月流量用 NoSQL **嵌套数组（Embedded Array）**，查单店历史漏斗只需 1 次文档读取，免去 SQL JOIN。
- **达成效果 / Effect:** 体积从 **`1,821.72 MiB` 压缩至 `475.0 MiB`（`3.84×`，节省 `73.9%` 空间）**。

**7 个 Bronze 月度分区实测清单（来自 `stage1_storage_audit.json`）：**

| 分区目录 / Partition | 原始行数 / Rows | 压缩后大小 / Size (MiB) | 占全年比例 |
| :--- | ---: | ---: | ---: |
| `month=5` (May 11–31) | `2,765,666` | `23.08` | `5.0%` |
| `month=6` (Jun) | `6,356,739` | `55.92` | `11.6%` |
| `month=7` (Jul) | `4,884,718` | `45.23` | `8.9%` |
| `month=8` (Aug) | `5,180,187` | `45.85` | `9.4%` |
| `month=9` (Sep) | `6,437,179` | `58.55` | `11.7%` |
| `month=10` (Oct) | `8,698,747` | `80.80` | `15.8%` |
| **`month=11` (Nov 1–11)** | **`20,602,094`** *(含 46 条 `1112`)* | **`165.55`** | **`37.5%`** |

### 2.3 Stage 2A (Part 1) — Silver 层五大自动化清洗操作（`clean_and_feature_eng.py`）

| 清洗步骤 / Operation | 代码逻辑 / Exact Logic | 为什么这样处理 / Rationale | 若忽略的后果 / Consequence |
| :--- | :--- | :--- | :--- |
| **1. 剔除越界未来点击** | `filter(F.col("time_stamp") <= "1111")` | 预测截止点为双十一结束；`1112` 属于未来 6 个月目标窗口（共 **46 条** 点击，保留 **`54,925,284`** 条）。 | 构成时间穿越泄露（Temporal Look-Ahead Leakage）。 |
| **2. 字段规范与时间衍生** | `filter(action_type.isin(0,1,2,3))`；`seller_id → merchant_id`；构建 `event_date`, `event_day_num`, `days_before_d11`, `is_double11` | 对齐标签表主键，将字符串 `MMDD` 转为可计算天数差（`datediff`），区分“大促前习惯”与“双十一当天冲动”。 | 无法跨表 Join，无法计算活跃跨度与复访间隔。 |
| **3. 缺失 `brand_id` 保留标记** | 新增 `is_brand_missing` (0/1)；品牌数使用 `COUNT(DISTINCT CASE WHEN brand_id IS NOT NULL THEN brand_id END)` | 保留 `91,015` 条真实行为记录，同时避免把 `NULL` 误算作一个有效品牌。 | 盲删丢失 9.1 万条真实行为，破坏总事件/购买计数。 |
| **4. 同日完全重复行量化保留** | 精确统计 `13,750,198` (`25.03%`) 行并写入审计 JSON，**不执行 `dropDuplicates()`** | `time_stamp` 无时分秒；同一天多次浏览同一商品是强购买意向证据，不能视作脏数据。 | 盲目去重把高意向忠实买家抹平成“只点 1 次”路人。 |
| **5. `user_info` 去重与标准化** | `dropDuplicates(["user_id"])`；越界/空年龄→`0`，越界/空性别→`2`；新增 `has_demographic_info` | 防止一对多 Join 行数膨胀，统一缺失编码供后续 **One-Hot 编码**与消融实验使用。 | 产生重复行、丢失 `98.73%` 可覆盖人口统计信息。 |

**保留后的全平台 54,925,284 条行为结构分布（`2015-05-11` → `2015-11-11`）：**
- **Clicks (`0`)**: `48,550,667` (`88.4%`) ｜ **Purchases (`2`)**: `3,292,144` (`6.0%`) ｜ **Favourites (`3`)**: `3,005,723` (`5.5%`) ｜ **Add-to-Cart (`1`)**: `76,750` (`0.14%`)

### 2.4 Stage 2A (Part 2) — Gold 层 36 维特征工程完整字典（PySpark SQL · `131.39s`）

- **分布式优化技巧 / Spark Optimizations:**
  1. **`LEFT SEMI JOIN`：** 在聚合前先将 5,493 万行日志过滤至目标买家/商家/对，极大削减 Shuffle 数据量。
  2. **`F.broadcast(df_merchant_feats)`：** 商家表仅 `1,993` 行，直接广播到每个计算节点，消除大表跨节点网络重排。
- **关键工程修复 — 为什么要设计 `um_has_prior_touch`？**
  - *问题：* 很多买家在双十一前从未访问该商家，因此 `MIN(days_before_d11 WHERE is_double11=0)` 为 `NULL`。草稿方案粗暴填充哨兵值 `185`，这会误导线性模型（`LogisticRegression`）以为“没来过”等同于“185 天前沉睡”！
  - *修复：* 拆分为 **`um_has_prior_touch`（0/1，双十一前是否接触过该店）** + **`um_recency_days`（未接触填 `0`）**，从数学上彻底解耦“有无接触”与“间隔天数”。

#### 完整 36 维特征字典 / Complete 36-Feature Reference Table

**① Buyer 买家全平台习惯特征（9 个）**
| # | 特征名 / Feature | 计算公式 / SQL Logic | 业务意义 / Business Meaning |
| :-: | :--- | :--- | :--- |
| 1 | `u_total_events` | `COUNT(*)` | 买家全平台总活跃度（区分路人与重度网购者） |
| 2 | `u_clicks` | `SUM(action_type = 0)` | 浏览总次数 |
| 3 | `u_carts` | `SUM(action_type = 1)` | 加购总次数（较强购买意向） |
| 4 | `u_buys` | `SUM(action_type = 2)` | 全平台历史下单总次数（购买力/习惯） |
| 5 | `u_favs` | `SUM(action_type = 3)` | 收藏总次数（种草与复访倾向） |
| 6 | `u_active_days` | `COUNT(DISTINCT event_day_num)` | 活跃总天数（长期粘性） |
| 7 | `u_distinct_merchants` | `COUNT(DISTINCT merchant_id)` | 逛过的不同商家数（广泛比价 vs 专注） |
| 8 | `u_distinct_bought_merchants` | `COUNT(DISTINCT merchant_id WHERE buy)` | 下单过的不同商家数 |
| 9 | `u_buy_to_event_ratio` | `u_buys / GREATEST(u_total_events, 1)` | 决策效率（区分“佛系瞎逛”与“果断下单”） |

**② Merchant 商家全平台吸引力特征（6 个）**
| # | 特征名 / Feature | 计算公式 / SQL Logic | 业务意义 / Business Meaning |
| :-: | :--- | :--- | :--- |
| 10 | `m_total_events` | `COUNT(*)` | 商家总流量规模 |
| 11 | `m_clicks` | `SUM(action_type = 0)` | 商家总点击热度 |
| 12 | `m_buys` | `SUM(action_type = 2)` | 商家历史总订单量（大店效应） |
| 13 | `m_favs` | `SUM(action_type = 3)` | 商家受收藏欢迎度 |
| 14 | `m_distinct_buyers` | `COUNT(DISTINCT user_id)` | 覆盖的独立用户数（客群广度） |
| 15 | `m_buy_to_event_ratio` | `m_buys / GREATEST(m_total_events, 1)` | 商家综合转化率（反映商品力与复购土壤） |

**③ Buyer–Merchant Pair 专属互动特征（14 个 — 预测核心信号）**
| # | 特征名 / Feature | 计算公式 / SQL Logic | 业务意义 / Business Meaning |
| :-: | :--- | :--- | :--- |
| 16 | `um_total_events` | `COUNT(*)` | 该买家在此店总互动量 |
| 17 | `um_clicks` | `SUM(action_type = 0)` | 在此店点击次数 |
| 18 | `um_carts` | `SUM(action_type = 1)` | 在此店加购次数 |
| 19 | `um_buys` | `SUM(action_type = 2)` | 在此店购买事件数（双十一多件购信号强） |
| 20 | `um_favs` | `SUM(action_type = 3)` | 在此店收藏次数（后续回访强信号） |
| 21 | `um_distinct_items` | `COUNT(DISTINCT item_id)` | **GBT 重要性排名 #1 (`0.1148`)**：浏览商品丰富度 |
| 22 | `um_distinct_cats` | `COUNT(DISTINCT cat_id)` | 跨品类探索深度（越深越易成店铺忠粉） |
| 23 | `um_distinct_known_brands` | `COUNT(DISTINCT brand_id WHERE NOT NULL)` | 非空已知品牌探索数（规避 NULL 干扰） |
| 24 | `um_active_days` | `COUNT(DISTINCT event_day_num)` | 在此店活跃天数（多次回访） |
| 25 | `um_span_days` | `MAX(day_num) - MIN(day_num)` | 在此店关注周期跨度 |
| 26 | `um_pre_d11_events` | `SUM(is_double11 = 0)` | 双十一前提前蓄水互动量 |
| 27 | `um_d11_events` | `SUM(is_double11 = 1)` | 双十一当天爆发互动量 |
| 28 | **`um_has_prior_touch`** | `1 if pre-D11 exists else 0` | **关键修复特征**：是否双十一前已知晓该店 |
| 29 | **`um_recency_days`** | `COALESCE(MIN(days_before_d11), 0)` | 双十一前最近一次到店距今天数（无则填 0） |

**④ Affinity Ratios 亲密度占比特征（4 个）**
| # | 特征名 / Feature | 计算公式 / SQL Logic | 业务意义 / Business Meaning |
| :-: | :--- | :--- | :--- |
| 30 | `um_share_of_u_events` | `um_total_events / GREATEST(u_total_events, 1)` | 买家把多少比例的总精力给了这家店 |
| 31 | `um_share_of_u_buys` | `um_buys / GREATEST(u_buys, 1)` | 买家多少比例的订单贡献给了这家店 |
| 32 | `um_click_share` | `um_clicks / GREATEST(um_total_events, 1)` | 纯浏览占比（越高说明越“只看不买”） |
| 33 | `um_d11_event_share` | `um_d11_events / GREATEST(um_total_events, 1)` | 互动是否集中在双十一当天（大促羊毛党倾向） |

**⑤ Demographics 人口统计特征（3 个）**
| # | 特征名 / Feature | 计算公式 / SQL Logic | 业务意义 / Business Meaning |
| :-: | :--- | :--- | :--- |
| 34 | `age_range_clean` | `0..8` (`0` = Unknown) | 买家年龄段（在 Spark Pipeline 内做 One-Hot） |
| 35 | `gender_clean` | `0,1,2` (`2` = Unknown) | 买家性别（在 Spark Pipeline 内做 One-Hot） |
| 36 | `has_demographic_info` | `1 if age>0 or gender in {0,1} else 0` | 是否有真实人口统计信息（覆盖率 `98.73%`） |

- **自动化完整性断言 / Automated Assertions:**
  - `assert gold_rows == 260864` ✅
  - `assert total_feature_nulls == 0`（零 null、零 NaN）✅

---

## Chapter 3 — 建模前特征变换与防泄露切分设计 / Pre-Modeling Transforms & Split Design

### 3.1 特征变换管道（`build_feature_pipeline`）
1. **`log1p(max(x, 0))` 长尾对数变换（共 26 个计数/天数特征）**
   - **为什么 / Why:** 电商行为呈极强幂律长尾（大多数人点击 5 次，极少数黄牛/重度用户点击 5,000 次）。`log1p` 既保留 `0 -> 0` 的单调性，又压缩极端值，显著提升 `LogisticRegression` 和 `KMeans` 的数值稳定性与聚类均匀性。
2. **`OneHotEncoder`（针对 `age_range_clean`, `gender_clean`）**
   - **为什么 / Why:** 年龄段 `0`（未知）并不比 `1`（<18）小，性别 `0/1/2` 更无大小顺序；独热编码避免模型赋予虚假序关系（`dropLast=True` 防多重共线）。
3. **条件标准化 `StandardScaler(withMean=True, withStd=True)`**
   - **为什么仅对 `LogisticRegression` 和 `KMeans` 开启？** 线性回归系数正则化和欧氏距离聚类对量纲极其敏感（`m_total_events` 数十万 vs 比率 `0–1`）；而树模型（`RF` / `GBT`）按阈值切分，天然对单调缩放不变，无需浪费计算标准化。

### 3.2 严格按 `user_id` 的买方不重叠 60/20/20 切分（Buyer-Disjoint Split）

- **为什么绝不能随机按行切分？** `260,864` 对来自 `212,062` 名唯一买家；若按行切分，同一名买家可能同时出现在训练集与测试集，模型会“偷记”该买家的全局特征（`u_total_events`、`u_buys` 等），导致测试集虚高。
- **代码断言 / Zero-Overlap Assertion:** `assert len(b_train & b_val) == 0 and len(b_train & b_test) == 0 and len(b_val & b_test) == 0` ✅

| 数据集 / Split | 唯一买家数 / Buyers | 样本对数 / Pairs | 复购正样本 / Repeats | 复购率 / Rate | 用途 / Strict Role |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Training (60%)** | `127,238` | `156,548` | `9,654` | `6.17%` | 仅用于拟合模型参数与 Scaler |
| **Validation (20%)** | `42,412` | `52,253` | `3,210` | `6.14%` | 仅用于选冠军模型、GBT 调参及 F1 阈值搜索 |
| **Test (20%)** | `42,412` | `52,063` | `3,088` | **`5.93%`** | **最终锁死留出评估**（所有报告/看板指标均出于此） |

---

## Chapter 4 — 模型选择原因、调优逻辑与达成效果 / Model Selection, Tuning & Evaluation

### 4.1 为什么用 Spark MLlib 并对比 3 大监督模型家族？

| 模型 / Model | 核心参数设置 | 选择该模型的原因 / Why Included | 优缺点表现 / Strengths & Limits |
| :--- | :--- | :--- | :--- |
| **`LogisticRegression`** | `maxIter=100, regParam=0.01, elasticNetParam=0.0, scale=True` | **强可解释线性基线**：L2 正则稳定，验证“只靠线性加权能做到什么程度”。 | 训练最快（`14.45s`），概率校准好（Brier `0.05471`），但难以捕捉非线性交互（如“高买率 × 高收藏”）。 |
| **`RandomForestClassifier`** | `numTrees=80, maxDepth=10, minInstancesPerNode=40` | **Bagging 树集成代表**：并行独立建树、抗过拟合强，对照 Boosting 思路。 | 平均投票在极度不平衡（`6%` 正例）排序任务中信号被稀释，Test AP (`0.1050`) 低于 LR 与 GBT。 |
| **`GBTClassifier`（冠军）** | **`maxDepth=5, maxIter=80, stepSize=0.07, minInstancesPerNode=60`** | **Boosting 梯度提升树代表**：逐棵树拟合前一轮残差误差，对不平衡表格排序最擅长捕捉高阶特征交互。 | **全面第一**：Val AP、Test AP、ROC-AUC、Brier、F1 全部最优；`minInstancesPerNode=60` 与较低 `stepSize=0.07` 有效防止过拟合。 |

#### 完整实测对比表（来自 `model_metrics_summary.json`）

| 模型 / Model | Fit (s) | Val AP | **Test AP** | Val AUC | **Test AUC** | Test Brier | Thr | Precision | Recall | **F1** | Accuracy *(vs 94.07%)* | TP / FP / FN / TN |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `LogisticRegression` | `14.45` | `0.11971` | `0.11305` | `0.65449` | `0.64590` | `0.05471` | `0.0845` | `11.53%` | `28.60%` | `0.1644` | `82.75%` | `883 / 6,774 / 2,205 / 42,201` |
| `RandomForestClassifier` | `20.67` | `0.11550` | `0.10500` | `0.63923` | `0.62477` | `0.05519` | `0.0679` | `10.51%` | `30.47%` | `0.1563` | `80.49%` | `941 / 8,013 / 2,147 / 40,962` |
| `GBT_d4_i60` *(调参候选)* | `45.48` | `0.12147` | `0.11334` | `0.65739` | `0.64745` | `0.05477` | `0.0826` | `11.45%` | `33.94%` | `0.1712` | `80.52%` | `1,048 / 8,104 / 2,040 / 40,871` |
| **`GBT_d5_i80` (Champion)** | `71.42` | **`0.12376`** | **`0.11586`** | **`0.66380`** | **`0.65208`** | **`0.05468`** | **`0.0872`** | **`12.24%`** | **`30.80%`** | **`0.1752`** | `82.80%` | **`951 / 6,818 / 2,137 / 42,157`** |

> **为什么只用 Validation AP 选冠军？**  
> If you picked models or tuned thresholds on the Test set, Test metrics would be optimistically biased. `GBT_d5_i80` beat `GBT_d4_i60` on Validation AP (`0.12376` vs `0.12147`), so it was locked in **before** evaluating final test lift.

### 4.2 为什么不用 Accuracy？—— 六维严谨评估体系与达成效果

1. **揭露 Accuracy 悖论：** 测试集仅 `3,088 / 52,063`（`5.93%`）为正样本。一个永远输出 `0` 的无用模型准确率高达 **`94.07%`**，但复购召回率为 **`0%`**。因此我们以 **PR-AUC (Average Precision)** 选优，辅以 **Brier Score (`0.05468`)** 校验概率校准度。
2. **为什么 ROC-AUC 约 `0.652` 是合理的？**
   - 原始日志**不包含价格、优惠券力度、物流速度、客服满意度、竞品价格**等真实复购关键因素；在公开学术基准 IJCAI-15 上仅靠行为日志做半年预测，`0.652` 属于典型真实水平，核心商业价值体现在**头部排序浓缩倍数（Lift）**。
3. **全局 10 分位单调排序表现（D1–D10，精确来自 `model_metrics_summary.json`）：**

| 分位 / Decile | 样本数 / Pairs | 复购数 / Repeats | 复购率 / Rate | 单分位 Lift | 得分范围 (GBT Prob) | 累计捕获复购率 / Cum Capture | 累计 Lift |
| :---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| **D1 (最高)** | `5,207` | **`723`** | **`13.89%`** | **`2.341×`** | `0.1001 – 0.6036` | **`23.41%`** | **`2.341×`** |
| **D2** | `5,206` | `462` | `8.87%` | `1.496×` | `0.0784 – 0.1001` | `38.37%` | `1.919×` |
| **D3** | `5,206` | `407` | `7.82%` | `1.318×` | `0.0673 – 0.0784` | `51.55%` | `1.718×` |
| D4 | `5,207` | `290` | `5.57%` | `0.939×` | `0.0603 – 0.0673` | `60.95%` | `1.524×` |
| D5 | `5,206` | `275` | `5.28%` | `0.891×` | `0.0557 – 0.0603` | `69.85%` | `1.397×` |
| D6 | `5,206` | `221` | `4.25%` | `0.716×` | `0.0523 – 0.0557` | `77.01%` | `1.283×` |
| D7 | `5,207` | `210` | `4.03%` | `0.680×` | `0.0491 – 0.0523` | `83.81%` | `1.197×` |
| D8 | `5,206` | `183` | `3.52%` | `0.593×` | `0.0456 – 0.0491` | `89.73%` | `1.122×` |
| D9 | `5,206` | `160` | `3.07%` | `0.518×` | `0.0417 – 0.0456` | `94.92%` | `1.055×` |
| D10 (最低) | `5,206` | `157` | `3.02%` | `0.508×` | `0.0300 – 0.0417` | `100.00%` | `1.000×` |

> **关键发现 / Monotonicity Proof:** D1 → D10 复购率**严格单调递减**（`13.89%` → `3.02%`，首尾相差 **`4.6×`**）！证明 GBT 的概率排序高度可靠。

4. **1,000 次买方簇级 Bootstrap 95% 置信区间 & 跨店去重提示：**
   - 为什么要做 **买家级（cluster）** Bootstrap 而非逐行抽样？因为同一个买家出现在多行，逐行抽样会低估方差。
   - **结果：** Top-10%（`5,206` 对，随机预期仅 `308.78` 个复购）实得 **`723`** 个复购 → **`2.341×` Lift，95% CI: `2.194× – 2.483×`**。其中含 `4,943` 名唯一买家（**`263` 人同时落在多个商家的前 10% 名单**，全平台群发前必须去重防骚扰）。
5. **店内 10% 配额 Lift（反驳“大店/天然忠粉店偏差”）：**
   - 在 **`246` 家**至少拥有 50 个测试对的商家（共 `29,800` 对）内部**各自取前 10%**（合计 `2,984` 个配额），命中 **`374`** 个复购（随机预期 `195.18`）→ **`12.53%` 复购率，`1.916×` 店内 Lift**！证明模型真能在**同一家店内**分辨高潜买家。
6. **人口统计消融实验（Demographic Ablation）：**
   - 带 `user_info` vs 不带 `user_info`：Val AP `0.12376` vs `0.12458` (**`Δ = -0.00082`**)｜Test AP `0.11586` vs `0.11625` (**`Δ = -0.00039`**)｜Test AUC `0.65208` vs `0.65213` (**`Δ = -0.00005`**)。
   - **结论：** 微观购物行为信号远超年龄与性别；保留 `user_info` 供 CRM 画像与消融透明验证，体现科学严谨性。
7. **Top 5 关键特征驱动力解读（GBT Feature Importance）：**
   1. `um_distinct_items` (`0.1148`, Pair)：在店浏览商品越多 → 兴趣越广、越易复购。
   2. `m_buy_to_event_ratio` (`0.0794`, Merchant)：商家本身转化效率高 → 天然复购土壤好。
   3. `um_buys` (`0.0776`, Pair)：双十一期间在该店多次下单事件 → 极强即时认同。
   4. `m_distinct_buyers` (`0.0638`, Merchant)：大店/品牌店客群广、信任度高。
   5. `um_span_days` (`0.0553`, Pair)：在店关注跨度长 → 非纯冲动点击客。

### 4.3 无监督客户分群：Spark MLlib K-Means（`K = 2..6`）

- **为什么要做 K-Means？** 有监督 GBT 回答“*谁更可能复购*”，无监督 K-Means 回答“*他们是什么性格的买家、应该用什么营销话术*”。
- **特征与防泄露：** 仅用 6 个买方级习惯特征（`u_total_events`, `u_buys`, `u_active_days`, `u_distinct_merchants`, `u_favs`, `u_buy_to_event_ratio`），经 `log1p` + `StandardScaler` 处理（**Scaler 仅在 `127,238` 名训练买家上拟合**）。

**`K = 2..6` 轮廓系数与簇内误差平方和（WSSSE）：**

| `K` | Validation Silhouette | WSSSE | 解释 / Interpretation |
| :-: | :---: | ---: | :--- |
| **`K = 2`** | **`0.5243`** | `457,290.7` | **数学统计最优**（高低活跃二分，但运营颗粒度太粗） |
| `K = 3` | `0.3867` | `374,078.9` | 轮廓系数回落 |
| **`K = 4`** | **`0.4070`** | `312,407.4` | **局部峰值 + 业务最佳选中**：分出 4 个可落地 CRM 画像 |
| `K = 5` | `0.3703` | `276,124.1` | 切分过细、可解释性下降 |
| `K = 6` | `0.3777` | `249,870.8` | 边际收益低 |

**最终 4 大买家画像（测试集表现，来自 `model_metrics_summary.json`）：**

| 画像 / Persona | 测试买家数 | 中位事件 | 中位购买 | 平均购买比 | 复购率 | 均分 (GBT) | 推荐运营打法 / CRM Playbook |
| :--- | ---: | ---: | ---: | :---: | :---: | :---: | :--- |
| **Casual Browsers** *(随缘浏览)* | `13,146` | `34` | `2` | `8.49%` | **`4.64%`** | `5.54%` | 低成本自动提醒/品牌故事，**避免发高额券** |
| **Focused Buyers** *(精准快买)* | `4,470` | `28` | `7` | **`28.59%`** | `5.83%` | `6.26%` | 买得少但极果断 → 推送已购品类**补货提醒** |
| **Active Explorers** *(活跃探索)* | `16,367` | `97` | `7` | `7.90%` | `6.09%` | `6.65%` | 爱收藏多逛店 → 个性化**心愿单捆绑优惠** |
| **Power Shoppers** *(重度忠粉)* | `8,429` | **`268`** | **`12`** | `5.49%` | **`7.31%`** | **`7.77%`** | 最高复购人群 → **VIP 优先购 + 跨店频次控制** |

### 4.4 Tab 5 交互式 What-If 代理模型（Calibrated Logistic Surrogate）
- **为什么不直接用 Spark GBT 在线实时推断？** Streamlit Cloud 轻量容器**未安装 JVM 和 317 MB PySpark**；每次拖滑块重启 Spark 会卡顿 10 秒以上。
- **工程解法：** 使用 17 个核心行为特征拟合轻量逻辑回归代理模型（系数存放在 `outputs/metrics/whatif_surrogate.json`），拖动滑块时计算毫秒级增量 `Δ`，并**锚定叠加到真实的 MongoDB Spark MLlib GBT 得分上**。明确标注：“反映历史相关性方向敏感度，**不代表因果营销增益**。”

---

## Chapter 5 — 存储服务层设计与商业 ROI 经济逻辑 / Polyglot Persistence & ROI Economics

### 5.1 为什么采用 Polyglot Persistence（多模持久化）而不是单一数据库？
- **Parquet 分区湖（`475.0 MiB`）**：专攻 Spark **5,493 万行**离线列式扫描与 ML 训练。
- **MongoDB Atlas M0（`41.1 / 512.0 MiB`，仅占 `8.0%`）**：专攻前端毫秒级索引查询（**`266,123` 条结构化文档**，绝不用 GridFS 存无索引二进制压缩包）：
  - `scored_pairs`（`52,063` 文档）：`UNIQUE(user_id, merchant_id)`、`(gbt_prob DESC)`、`(merchant_id, gbt_prob DESC)`、`(segment_id, gbt_prob DESC)`
  - `user_profiles`（`212,062` 文档）：`UNIQUE(user_id)`、`(segment_id)`
  - `merchant_kpis`（`1,993` 文档）：`UNIQUE(merchant_id)` + 嵌套 **`monthly_traffic[]`** 数组
  - `model_metrics`（`2` 文档）& `pipeline_runs`（`3` 文档）

### 5.2 Tab 1 ROI 盈亏平衡公式与保守增量假设
$$\text{Break-Even Observed Repeat Rate} = \frac{\text{Cost per Outreach (RM)}}{\text{Margin per Repeat (RM)} \times \text{Incremental Attribution (\%)}}$$

- **实例测算（默认参数：`Cost = RM 2.00`, `Margin = RM 35.00`）：**
  - 若天真假设 **`100%`** 复购全是发券带来的：盈亏平衡线仅为 **`5.71%`**，导致 **D1–D3** 看似全部盈利。
  - 若采用保守 **`50%`** 增量归因（扣除自然复购）：有效毛利降为 `RM 17.50/单`，盈亏平衡线升至 **`11.43%`**——此时 **只有 D1（`13.89%`）盈利，D2–D10 全部亏损！**
- **商业落地结论 / Actionable Recommendation:** 历史观测日志无法证明因果增量；上线全量发券前，必须先对 D1 高潜人群执行 **随机对照 A/B 留出实验（Randomized Within-Store Holdout Trial）**，实测“真实增量复购率”是否高于盈亏平衡线，遵循课程第 7 章原则：**Start small → Prove value → Scale**。
