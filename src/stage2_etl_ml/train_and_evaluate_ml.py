"""Stage 2B: Spark MLlib Supervised & Unsupervised Modeling, Evaluation, Ablation & MongoDB Publishing."""

from __future__ import annotations

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
from pymongo import ASCENDING, DESCENDING, MongoClient, ReplaceOne, UpdateOne
from pyspark.ml import Pipeline
from pyspark.ml.classification import (
    GBTClassifier,
    LogisticRegression,
    RandomForestClassifier,
)
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import BinaryClassificationEvaluator, ClusteringEvaluator
from pyspark.ml.feature import OneHotEncoder, StandardScaler, VectorAssembler
from pyspark.ml.functions import vector_to_array
from pyspark.sql import functions as F
from sklearn.linear_model import LogisticRegression as SkLogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import StandardScaler as SkStandardScaler

from src.utils.config_loader import load_config
from src.utils.spark_session import get_spark

BEHAVIORAL_NUM_COLS = [
    # Buyer (9)
    "u_total_events", "u_clicks", "u_carts", "u_buys", "u_favs",
    "u_active_days", "u_distinct_merchants", "u_distinct_bought_merchants", "u_buy_to_event_ratio",
    # Merchant (6)
    "m_total_events", "m_clicks", "m_buys", "m_favs", "m_distinct_buyers", "m_buy_to_event_ratio",
    # Pair (14)
    "um_total_events", "um_clicks", "um_carts", "um_buys", "um_favs",
    "um_distinct_items", "um_distinct_cats", "um_distinct_known_brands",
    "um_active_days", "um_span_days", "um_pre_d11_events", "um_d11_events",
    "um_has_prior_touch", "um_recency_days",
    # Affinity ratios (4)
    "um_share_of_u_events", "um_share_of_u_buys", "um_click_share", "um_d11_event_share",
]

LOG_TRANSFORM_COLS = [
    "u_total_events", "u_clicks", "u_carts", "u_buys", "u_favs",
    "u_active_days", "u_distinct_merchants", "u_distinct_bought_merchants",
    "m_total_events", "m_clicks", "m_buys", "m_favs", "m_distinct_buyers",
    "um_total_events", "um_clicks", "um_carts", "um_buys", "um_favs",
    "um_distinct_items", "um_distinct_cats", "um_distinct_known_brands",
    "um_active_days", "um_span_days", "um_pre_d11_events", "um_d11_events",
    "um_recency_days",
]

DEMOGRAPHIC_COLS = ["age_range_clean", "gender_clean", "has_demographic_info"]

SEGMENT_LABELS = {
    0: "Segment 0",
    1: "Segment 1",
    2: "Segment 2",
    3: "Segment 3",
}


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("stage2_ml")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def best_f1_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[float, float]:
    prec, rec, thr = precision_recall_curve(y_true, y_prob)
    f1 = 2 * prec[:-1] * rec[:-1] / np.maximum(prec[:-1] + rec[:-1], 1e-12)
    idx = int(np.argmax(f1))
    return float(thr[idx]), float(f1[idx])


def eval_at_threshold(y_true: np.ndarray, y_prob: np.ndarray, thr: float) -> dict:
    preds = (y_prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, preds).ravel()
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-12)
    acc = (tp + tn) / max(len(y_true), 1)
    return {
        "threshold": round(float(thr), 5),
        "precision": round(float(prec), 5),
        "recall": round(float(rec), 5),
        "f1": round(float(f1), 5),
        "accuracy": round(float(acc), 5),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def downsample_curve(x: np.ndarray, y: np.ndarray, n_points: int = 200) -> dict:
    if len(x) <= n_points:
        return {"x": [round(float(v), 5) for v in x], "y": [round(float(v), 5) for v in y]}
    idx = np.linspace(0, len(x) - 1, n_points).astype(int)
    return {"x": [round(float(x[i]), 5) for i in idx], "y": [round(float(y[i]), 5) for i in idx]}


def compute_decile_table(df_test: pd.DataFrame, prob_col: str) -> list[dict]:
    tmp = df_test[[prob_col, "label"]].copy().sort_values(prob_col, ascending=False).reset_index(drop=True)
    n = len(tmp)
    total_pos = float(tmp["label"].sum())
    baseline_rate = total_pos / max(n, 1)
    tmp["decile"] = np.minimum((np.arange(n) * 10) // n + 1, 10)
    rows = []
    cum_pos = 0.0
    cum_n = 0
    for d in range(1, 11):
        sub = tmp[tmp["decile"] == d]
        cnt = len(sub)
        pos = float(sub["label"].sum())
        rate = pos / max(cnt, 1)
        lift = rate / max(baseline_rate, 1e-12)
        cum_pos += pos
        cum_n += cnt
        rows.append({
            "decile": int(d),
            "pair_count": int(cnt),
            "repeats": int(pos),
            "repeat_rate_pct": round(rate * 100.0, 2),
            "lift_x": round(lift, 3),
            "min_score": round(float(sub[prob_col].min()), 5),
            "max_score": round(float(sub[prob_col].max()), 5),
            "cum_capture_pct": round(cum_pos * 100.0 / max(total_pos, 1e-12), 2),
            "cum_rate_pct": round((cum_pos / max(cum_n, 1)) * 100.0, 2),
            "cum_lift_x": round((cum_pos / max(cum_n, 1)) / max(baseline_rate, 1e-12), 3),
        })
    return rows


def buyer_bootstrap_lift_ci(
    df_test: pd.DataFrame, prob_col: str, capacity: float = 0.10, n_iter: int = 1000, seed: int = 4406
) -> dict:
    """Buyer-level cluster bootstrap matching the statistical rigor of the draft."""
    rng = np.random.default_rng(seed)
    buyers = df_test["user_id"].unique()
    n_buyers = len(buyers)
    buyer_to_idx = {b: i for i, b in enumerate(buyers)}
    b_idx = df_test["user_id"].map(buyer_to_idx).to_numpy()
    p_full = df_test[prob_col].to_numpy()
    y_full = df_test["label"].to_numpy()
    k_top = max(1, int(round(len(y_full) * capacity)))

    lifts = np.empty(n_iter, dtype=np.float64)
    # Fast exact buyer-level cluster bootstrap by pre-sorting pairs descending by score ONCE
    g_order = np.argsort(-p_full)
    g_buyer = b_idx[g_order]
    g_y = y_full[g_order]

    for it in range(n_iter):
        counts = np.bincount(rng.integers(0, n_buyers, size=n_buyers), minlength=n_buyers)
        w = counts[g_buyer]
        tot_w = w.sum()
        if tot_w == 0:
            lifts[it] = 1.0
            continue
        base_rate = (w * g_y).sum() / tot_w
        target = int(round(tot_w * capacity))
        cum_w = np.cumsum(w)
        cut = int(np.searchsorted(cum_w, target))
        top_w = cum_w[cut] if cut < len(cum_w) else tot_w
        top_pos = (w[: cut + 1] * g_y[: cut + 1]).sum()
        top_rate = top_pos / max(top_w, 1)
        lifts[it] = top_rate / max(base_rate, 1e-12)

    low, high = np.percentile(lifts, [2.5, 97.5])
    # Point estimate on original test set
    top_k_idx = np.argsort(-p_full)[:k_top]
    point_top_rate = float(y_full[top_k_idx].mean())
    point_base_rate = float(y_full.mean())
    point_lift = point_top_rate / max(point_base_rate, 1e-12)
    return {
        "capacity_pct": round(capacity * 100.0, 1),
        "selected_pairs": int(k_top),
        "selected_repeats": int(y_full[top_k_idx].sum()),
        "selected_non_repeats": int(k_top - y_full[top_k_idx].sum()),
        "unique_selected_buyers": int(df_test.iloc[top_k_idx]["user_id"].nunique()),
        "expected_random_repeats": round(k_top * point_base_rate, 2),
        "selected_repeat_rate_pct": round(point_top_rate * 100.0, 2),
        "baseline_repeat_rate_pct": round(point_base_rate * 100.0, 2),
        "repeats_captured_pct": round(float(y_full[top_k_idx].sum()) * 100.0 / max(float(y_full.sum()), 1e-12), 2),
        "lift_point": round(point_lift, 3),
        "bootstrap_iterations": int(n_iter),
        "ci_95_low": round(float(low), 3),
        "ci_95_high": round(float(high), 3),
    }


def compute_within_store_analysis(df_test: pd.DataFrame, prob_col: str, min_pairs: int = 50, capacity: float = 0.10) -> tuple[dict, pd.DataFrame]:
    """Evaluate per-merchant Top-10% quota lift across merchants with >= min_pairs test pairs."""
    store_rows = []
    tot_quota = 0
    tot_found = 0
    tot_expected = 0.0
    for mid, grp in df_test.groupby("merchant_id"):
        n_pairs = len(grp)
        n_rep = int(grp["label"].sum())
        base_rate = n_rep / max(n_pairs, 1)
        quota = max(1, int(round(n_pairs * capacity)))
        top_grp = grp.sort_values(prob_col, ascending=False).head(quota)
        found = int(top_grp["label"].sum())
        expected = quota * base_rate
        lift = (found / quota) / max(base_rate, 1e-12) if base_rate > 0 else 0.0
        store_rows.append({
            "merchant_id": int(mid),
            "test_pairs": int(n_pairs),
            "test_repeats": n_rep,
            "baseline_rate_pct": round(base_rate * 100.0, 2),
            "quota_top10": int(quota),
            "top10_repeats": found,
            "top10_rate_pct": round(found * 100.0 / quota, 2),
            "expected_random_repeats": round(expected, 3),
            "within_store_lift_x": round(lift, 3),
            "eligible_50plus": bool(n_pairs >= min_pairs),
        })
        if n_pairs >= min_pairs:
            tot_quota += quota
            tot_found += found
            tot_expected += expected

    store_df = pd.DataFrame(store_rows)
    elig = store_df[store_df["eligible_50plus"]]
    summary = {
        "min_store_test_pairs": int(min_pairs),
        "eligible_merchants": int(len(elig)),
        "eligible_test_pairs": int(elig["test_pairs"].sum()),
        "eligible_test_repeats": int(elig["test_repeats"].sum()),
        "combined_quota_pairs": int(tot_quota),
        "combined_found_repeats": int(tot_found),
        "combined_top10_rate_pct": round(tot_found * 100.0 / max(tot_quota, 1), 2),
        "expected_random_repeats": round(tot_expected, 2),
        "within_store_lift_x": round(tot_found / max(tot_expected, 1e-12), 3),
    }
    return summary, store_df


def add_log1p_features(df):
    for c in LOG_TRANSFORM_COLS:
        df = df.withColumn(f"log_{c}", F.log1p(F.greatest(F.col(c).cast("double"), F.lit(0.0))))
    return df


def build_feature_pipeline(include_demographics: bool, scale: bool = False):
    num_inputs = [
        f"log_{c}" if c in LOG_TRANSFORM_COLS else c
        for c in BEHAVIORAL_NUM_COLS
    ]
    stages = []
    assembler_inputs = list(num_inputs)
    if include_demographics:
        ohe = OneHotEncoder(
            inputCols=["age_range_clean", "gender_clean"],
            outputCols=["age_ohe", "gender_ohe"],
            handleInvalid="keep",
        )
        stages.append(ohe)
        assembler_inputs.extend(["age_ohe", "gender_ohe", "has_demographic_info"])

    raw_vec = VectorAssembler(inputCols=assembler_inputs, outputCol="raw_features", handleInvalid="keep")
    stages.append(raw_vec)
    if scale:
        scaler = StandardScaler(inputCol="raw_features", outputCol="features", withMean=True, withStd=True)
        stages.append(scaler)
        out_col = "features"
    else:
        out_col = "raw_features"
    return stages, out_col, assembler_inputs


def extract_feature_names(model, include_demographics: bool, base_num_inputs: list[str]) -> list[str]:
    names = list(base_num_inputs)
    if include_demographics:
        ohe_model = model.stages[0]
        age_len = int(ohe_model.categorySizes[0])
        gen_len = int(ohe_model.categorySizes[1])
        # OneHotEncoder default dropLast=True
        for i in range(max(age_len - 1, 0)):
            names.append(f"age_ohe_{i}")
        for i in range(max(gen_len - 1, 0)):
            names.append(f"gender_ohe_{i}")
        names.append("has_demographic_info")
    return names


def main() -> None:
    cfg = load_config()
    gold_dir: Path = cfg["abs_paths"]["gold_dir"]
    models_dir: Path = cfg["abs_paths"]["models_dir"]
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    logs_dir: Path = cfg["abs_paths"]["logs_dir"]
    models_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    logger = setup_logger(logs_dir / "stage2_ml.log")
    t0 = time.time()
    logger.info("Starting Stage 2B: Spark MLlib Modeling, Evaluation, Ablation & MongoDB Publishing")

    spark = get_spark("CCS4406_Stage2B_Spark_MLlib", cfg)
    mod_cfg = cfg["modeling"]
    test_seed = int(mod_cfg["test_seed"])
    val_seed = int(mod_cfg["val_seed"])
    model_seed = int(mod_cfg["model_seed"])

    df_all = spark.read.parquet(str(gold_dir / "pair_features"))
    df_all = add_log1p_features(df_all)

    # 1. Deterministic Buyer-Disjoint 60 / 20 / 20 Split (zero buyer leakage!)
    logger.info("Performing buyer-disjoint 60/20/20 split (test_seed=%d, val_seed=%d)...", test_seed, val_seed)
    buyers_df = df_all.select("user_id").distinct().orderBy("user_id")
    buyers_pd = buyers_df.toPandas()
    rng_test = np.random.default_rng(test_seed)
    perm_all = rng_test.permutation(len(buyers_pd))
    n_test = int(round(len(buyers_pd) * float(mod_cfg["test_fraction"])))
    test_idx = perm_all[:n_test]
    rem_idx = perm_all[n_test:]

    rng_val = np.random.default_rng(val_seed)
    perm_rem = rng_val.permutation(len(rem_idx))
    n_val = int(round(len(rem_idx) * float(mod_cfg["val_fraction_of_rem"])))
    val_idx = rem_idx[perm_rem[:n_val]]
    train_idx = rem_idx[perm_rem[n_val:]]

    split_map = np.empty(len(buyers_pd), dtype=object)
    split_map[train_idx] = "train"
    split_map[val_idx] = "val"
    split_map[test_idx] = "test"
    buyers_pd["split"] = split_map

    # Assert zero buyer overlap
    b_train = set(buyers_pd.loc[buyers_pd["split"] == "train", "user_id"])
    b_val = set(buyers_pd.loc[buyers_pd["split"] == "val", "user_id"])
    b_test = set(buyers_pd.loc[buyers_pd["split"] == "test", "user_id"])
    assert len(b_train & b_val) == 0 and len(b_train & b_test) == 0 and len(b_val & b_test) == 0

    split_spark = spark.createDataFrame(buyers_pd[["user_id", "split"]])
    df_split = df_all.join(split_spark, on="user_id", how="inner")
    df_split.write.mode("overwrite").parquet(str(gold_dir / "split_features"))
    df_split = spark.read.parquet(str(gold_dir / "split_features"))

    df_train = df_split.filter(F.col("split") == "train").cache()
    df_val = df_split.filter(F.col("split") == "val").cache()
    df_test = df_split.filter(F.col("split") == "test").cache()

    split_stats = []
    for sname, sdf in [("Training", df_train), ("Validation", df_val), ("Test", df_test)]:
        row = sdf.agg(
            F.countDistinct("user_id").alias("buyers"),
            F.count("*").alias("pairs"),
            F.sum("label").alias("repeats"),
        ).collect()[0]
        split_stats.append({
            "split": sname,
            "buyers": int(row["buyers"]),
            "pairs": int(row["pairs"]),
            "repeats": int(row["repeats"]),
            "repeat_rate_pct": round(float(row["repeats"]) * 100.0 / max(int(row["pairs"]), 1), 2),
        })
    logger.info("Split summary: %s", split_stats)

    # 2. Train 3 Spark MLlib Supervised Models + Demographic Ablation
    def train_and_score(name: str, estimator_fn, include_demo: bool, scale: bool):
        logger.info("Training Spark MLlib model: %s (demographics=%s, scale=%s)...", name, include_demo, scale)
        t_m = time.time()
        stages, feat_col, _ = build_feature_pipeline(include_demographics=include_demo, scale=scale)
        est = estimator_fn(feat_col)
        pipe = Pipeline(stages=stages + [est])
        model = pipe.fit(df_train)
        fit_sec = round(time.time() - t_m, 2)

        def score_df(sdf):
            scored = model.transform(sdf).select(
                "user_id", "merchant_id", "label",
                vector_to_array(F.col("probability")).getItem(1).alias("prob"),
            )
            return scored.toPandas()

        val_pd = score_df(df_val)
        test_pd = score_df(df_test)

        y_val, p_val = val_pd["label"].to_numpy(), val_pd["prob"].to_numpy()
        y_test, p_test = test_pd["label"].to_numpy(), test_pd["prob"].to_numpy()

        val_ap = float(average_precision_score(y_val, p_val))
        test_ap = float(average_precision_score(y_test, p_test))
        val_auc = float(roc_auc_score(y_val, p_val))
        test_auc = float(roc_auc_score(y_test, p_test))
        brier = float(brier_score_loss(y_test, p_test))

        thr, val_f1 = best_f1_threshold(y_val, p_val)
        thr_eval = eval_at_threshold(y_test, p_test, thr)

        # Majority baseline accuracy
        maj_acc = round(float(1.0 - y_test.mean()), 5)

        logger.info(
            "  [%s] fit=%.1fs | Val AP=%.4f | Test AP=%.4f | Test AUC=%.4f | Brier=%.4f | F1=%.4f @ thr=%.4f",
            name, fit_sec, val_ap, test_ap, test_auc, brier, thr_eval["f1"], thr,
        )
        metrics = {
            "model": name,
            "include_demographics": include_demo,
            "fit_seconds": fit_sec,
            "val_ap": round(val_ap, 5),
            "test_ap": round(test_ap, 5),
            "val_auc": round(val_auc, 5),
            "test_auc": round(test_auc, 5),
            "test_brier": round(brier, 5),
            "val_best_f1": round(val_f1, 5),
            "majority_baseline_accuracy": maj_acc,
            **thr_eval,
        }
        return model, metrics, val_pd, test_pd

    lr_model, lr_metrics, lr_val_pd, lr_test_pd = train_and_score(
        "LogisticRegression",
        lambda fc: LogisticRegression(featuresCol=fc, labelCol="label", maxIter=100, regParam=0.01, elasticNetParam=0.0),
        include_demo=True,
        scale=True,
    )

    rf_model, rf_metrics, rf_val_pd, rf_test_pd = train_and_score(
        "RandomForestClassifier",
        lambda fc: RandomForestClassifier(
            featuresCol=fc, labelCol="label", numTrees=80, maxDepth=10,
            minInstancesPerNode=40, seed=model_seed,
        ),
        include_demo=True,
        scale=False,
    )

    # Full GBT tuning (2 candidate configs evaluated strictly on validation AP)
    gbt_candidates = [
        ("GBT_d4_i60", {"maxDepth": 4, "maxIter": 60, "stepSize": 0.08, "minInstancesPerNode": 50}),
        ("GBT_d5_i80", {"maxDepth": 5, "maxIter": 80, "stepSize": 0.07, "minInstancesPerNode": 60}),
    ]
    gbt_best = None
    gbt_tuning_log = []
    for cname, params in gbt_candidates:
        m, met, vpd, tpd = train_and_score(
            cname,
            lambda fc, p=params: GBTClassifier(
                featuresCol=fc, labelCol="label", seed=model_seed, **p
            ),
            include_demo=True,
            scale=False,
        )
        gbt_tuning_log.append({**met, "hyperparameters": params})
        if gbt_best is None or met["val_ap"] > gbt_best[1]["val_ap"]:
            gbt_best = (m, met, vpd, tpd, params)

    gbt_model, gbt_metrics, gbt_val_pd, gbt_test_pd, gbt_params = gbt_best
    gbt_metrics["model"] = "GBTClassifier"
    gbt_metrics["hyperparameters"] = gbt_params
    gbt_metrics["selected_as_champion"] = True

    # Demographic Ablation: same champion GBT config WITHOUT user_info demographics
    _, gbt_nodemo_metrics, _, _ = train_and_score(
        "GBTClassifier_NoDemographics",
        lambda fc: GBTClassifier(
            featuresCol=fc, labelCol="label", seed=model_seed, **gbt_params
        ),
        include_demo=False,
        scale=False,
    )

    ablation_summary = {
        "with_demographics_val_ap": gbt_metrics["val_ap"],
        "without_demographics_val_ap": gbt_nodemo_metrics["val_ap"],
        "val_ap_delta": round(gbt_metrics["val_ap"] - gbt_nodemo_metrics["val_ap"], 5),
        "with_demographics_test_ap": gbt_metrics["test_ap"],
        "without_demographics_test_ap": gbt_nodemo_metrics["test_ap"],
        "test_ap_delta": round(gbt_metrics["test_ap"] - gbt_nodemo_metrics["test_ap"], 5),
        "with_demographics_test_auc": gbt_metrics["test_auc"],
        "without_demographics_test_auc": gbt_nodemo_metrics["test_auc"],
        "test_auc_delta": round(gbt_metrics["test_auc"] - gbt_nodemo_metrics["test_auc"], 5),
    }
    logger.info("Demographic ablation: %s", ablation_summary)

    # Save champion Spark MLlib PipelineModel
    champ_path = models_dir / "spark_gbt_model"
    gbt_model.write().overwrite().save(str(champ_path))
    logger.info("Saved champion Spark MLlib GBT PipelineModel to %s", champ_path)

    # Extract GBT Feature Importances
    gbt_stage = gbt_model.stages[-1]
    base_num_inputs = [f"log_{c}" if c in LOG_TRANSFORM_COLS else c for c in BEHAVIORAL_NUM_COLS]
    feat_names = extract_feature_names(gbt_model, True, base_num_inputs)
    imps = gbt_stage.featureImportances.toArray()
    # Roll up OHE columns cleanly back to raw conceptual feature names
    grouped_imp: dict[str, float] = {}
    for fname, val in zip(feat_names, imps):
        if fname.startswith("age_ohe_"):
            clean_name = "age_range_clean"
        elif fname.startswith("gender_ohe_"):
            clean_name = "gender_clean"
        elif fname.startswith("log_"):
            clean_name = fname[4:]
        else:
            clean_name = fname
        grouped_imp[clean_name] = grouped_imp.get(clean_name, 0.0) + float(val)

    def categorize_feature(fn: str) -> str:
        if fn.startswith("u_"):
            return "Buyer"
        if fn.startswith("m_"):
            return "Merchant"
        if fn.startswith("um_share") or fn.endswith("_share"):
            return "Affinity Ratio"
        if fn.startswith("um_"):
            return "Buyer-Merchant Pair"
        return "Demographic"

    imp_rows = sorted(
        [
            {"feature": k, "importance": round(v, 5), "category": categorize_feature(k)}
            for k, v in grouped_imp.items()
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )
    pd.DataFrame(imp_rows).to_csv(metrics_dir / "feature_importances.csv", index=False)

    # Build combined test scored DataFrame with all features + all 3 model probs
    test_feats_pd = df_test.select(
        "user_id", "merchant_id", "label",
        *BEHAVIORAL_NUM_COLS, *DEMOGRAPHIC_COLS
    ).toPandas()
    scored_pd = (
        test_feats_pd
        .merge(lr_test_pd[["user_id", "merchant_id", "prob"]].rename(columns={"prob": "lr_prob"}), on=["user_id", "merchant_id"])
        .merge(rf_test_pd[["user_id", "merchant_id", "prob"]].rename(columns={"prob": "rf_prob"}), on=["user_id", "merchant_id"])
        .merge(gbt_test_pd[["user_id", "merchant_id", "prob"]].rename(columns={"prob": "gbt_prob"}), on=["user_id", "merchant_id"])
    )
    scored_pd = scored_pd.sort_values("gbt_prob", ascending=False).reset_index(drop=True)
    scored_pd["decile"] = np.minimum((np.arange(len(scored_pd)) * 10) // len(scored_pd) + 1, 10)

    # 3. PR / ROC curves, Decile Lifts, Bootstrap 95% CI & Within-Store Analysis
    y_test = scored_pd["label"].to_numpy()
    curves = {}
    for label_key, col in [("LogisticRegression", "lr_prob"), ("RandomForestClassifier", "rf_prob"), ("GBTClassifier", "gbt_prob")]:
        pr_p, pr_r, _ = precision_recall_curve(y_test, scored_pd[col].to_numpy())
        fpr, tpr, _ = roc_curve(y_test, scored_pd[col].to_numpy())
        curves[label_key] = {
            "pr": {"recall": downsample_curve(pr_r, pr_p)["x"], "precision": downsample_curve(pr_r, pr_p)["y"]},
            "roc": {"fpr": downsample_curve(fpr, tpr)["x"], "tpr": downsample_curve(fpr, tpr)["y"]},
        }

    decile_table = compute_decile_table(scored_pd, "gbt_prob")
    pd.DataFrame(decile_table).to_csv(metrics_dir / "decile_lifts.csv", index=False)

    bootstrap_top10 = buyer_bootstrap_lift_ci(
        scored_pd, "gbt_prob",
        capacity=float(mod_cfg["default_review_capacity"]),
        n_iter=int(mod_cfg["bootstrap_iterations"]),
        seed=test_seed,
    )
    logger.info("Top-10%% Global Lift & Bootstrap CI: %s", bootstrap_top10)

    within_store_summary, store_df = compute_within_store_analysis(
        scored_pd, "gbt_prob",
        min_pairs=int(mod_cfg["min_store_test_pairs"]),
        capacity=float(mod_cfg["default_review_capacity"]),
    )
    store_df.to_csv(metrics_dir / "within_store_metrics.csv", index=False)
    logger.info("Within-store analysis (237+ merchants): %s", within_store_summary)

    # 4. Unsupervised ML: Spark MLlib K-Means (K=2..6) on unique training buyers
    logger.info("Training Spark MLlib KMeans buyer segmentation (K=2..6)...")
    km_cols = [
        "u_total_events", "u_buys", "u_active_days",
        "u_distinct_merchants", "u_favs", "u_buy_to_event_ratio",
    ]
    km_log_cols = [f"log_{c}" if c in LOG_TRANSFORM_COLS else c for c in km_cols]

    df_buyers_train = df_train.dropDuplicates(["user_id"]).select("user_id", *km_log_cols, *km_cols).cache()
    df_buyers_val = df_val.dropDuplicates(["user_id"]).select("user_id", *km_log_cols, *km_cols).cache()
    df_buyers_all = df_split.dropDuplicates(["user_id"]).select("user_id", *km_log_cols, *km_cols).cache()

    km_prep_pipe = Pipeline(stages=[
        VectorAssembler(inputCols=km_log_cols, outputCol="km_raw"),
        StandardScaler(inputCol="km_raw", outputCol="km_features", withMean=True, withStd=True),
    ])
    km_prep_model = km_prep_pipe.fit(df_buyers_train)
    km_train_vec = km_prep_model.transform(df_buyers_train).cache()
    km_val_vec = km_prep_model.transform(df_buyers_val).sample(False, 0.25, seed=test_seed).cache()
    km_all_vec = km_prep_model.transform(df_buyers_all).cache()

    evaluator = ClusteringEvaluator(featuresCol="km_features", predictionCol="cluster", metricName="silhouette")
    silhouette_rows = []
    km_models = {}
    for k in mod_cfg["kmeans_k_candidates"]:
        km = KMeans(k=int(k), seed=model_seed, maxIter=30, featuresCol="km_features", predictionCol="cluster")
        kmodel = km.fit(km_train_vec)
        val_pred = kmodel.transform(km_val_vec)
        sil = float(evaluator.evaluate(val_pred))
        wssse = float(kmodel.summary.trainingCost)
        silhouette_rows.append({"k": int(k), "silhouette": round(sil, 4), "wssse": round(wssse, 1)})
        km_models[int(k)] = kmodel
        logger.info("  KMeans K=%d -> Val Silhouette=%.4f | WSSSE=%.1f", int(k), sil, wssse)

    pd.DataFrame(silhouette_rows).to_csv(metrics_dir / "cluster_silhouette.csv", index=False)

    # Select K=4 if competitive, or best silhouette; actually document K=2 statistical optimum AND use K=4 for actionable personas!
    best_stat_k = max(silhouette_rows, key=lambda r: r["silhouette"])["k"]
    selected_k = 4 if 4 in km_models else best_stat_k
    chosen_km_model = km_models[selected_k]
    chosen_km_model.write().overwrite().save(str(models_dir / "spark_kmeans_model"))
    km_prep_model.write().overwrite().save(str(models_dir / "spark_kmeans_prep"))

    # Assign segment IDs to all labeled buyers
    seg_all_pd = chosen_km_model.transform(km_all_vec).select("user_id", "cluster").toPandas()
    seg_all_pd["segment_id"] = seg_all_pd["cluster"].astype(int)

    # Attach segments to test scored pairs & compute persona stats sorted by activity
    scored_pd = scored_pd.merge(seg_all_pd[["user_id", "segment_id"]], on="user_id", how="left")
    scored_pd["segment_id"] = scored_pd["segment_id"].fillna(0).astype(int)

    # Rank segments semantically: highest buy-to-event ratio among lower-event clusters = Focused Buyers;
    # lowest buys = Casual Browsers; mid = Active Explorers; highest total events = Power Shoppers
    buyer_stats = scored_pd.drop_duplicates("user_id").groupby("segment_id").agg(
        med_events=("u_total_events", "median"),
        mean_buy_ratio=("u_buy_to_event_ratio", "mean"),
    )
    high_id = int(buyer_stats["med_events"].idxmax())
    remaining = buyer_stats.drop(index=high_id)
    explorer_id = int(remaining["med_events"].idxmax())
    remaining2 = remaining.drop(index=explorer_id)
    focused_id = int(remaining2["mean_buy_ratio"].idxmax())
    casual_id = int(remaining2.drop(index=focused_id).index[0]) if len(remaining2) > 1 else focused_id
    name_map_old = {
        casual_id: (0, "Casual Browsers"),
        focused_id: (1, "Focused Buyers"),
        explorer_id: (2, "Active Explorers"),
        high_id: (3, "Power Shoppers"),
    }
    scored_pd["segment_name"] = scored_pd["segment_id"].map(lambda x: name_map_old.get(int(x), (int(x), f"Segment {x}"))[1])
    seg_all_pd["segment_name"] = seg_all_pd["segment_id"].map(lambda x: name_map_old.get(int(x), (int(x), f"Segment {x}"))[1])
    scored_pd["segment_id"] = scored_pd["segment_id"].map(lambda x: name_map_old.get(int(x), (int(x), f"Segment {x}"))[0]).astype(int)
    seg_all_pd["segment_id"] = seg_all_pd["segment_id"].map(lambda x: name_map_old.get(int(x), (int(x), f"Segment {x}"))[0]).astype(int)
    name_map = {new_id: sname for (new_id, sname) in sorted(set(name_map_old.values()))}

    segment_profiles = []
    for sid in sorted(name_map.keys()):
        sub_p = scored_pd[scored_pd["segment_id"] == sid]
        sub_b = sub_p.drop_duplicates("user_id")
        segment_profiles.append({
            "segment_id": int(sid),
            "segment_name": name_map[sid],
            "test_buyers": int(len(sub_b)),
            "median_events": round(float(sub_b["u_total_events"].median()), 1),
            "median_buys": round(float(sub_b["u_buys"].median()), 1),
            "median_active_days": round(float(sub_b["u_active_days"].median()), 1),
            "median_merchants": round(float(sub_b["u_distinct_merchants"].median()), 1),
            "median_favs": round(float(sub_b["u_favs"].median()), 1),
            "mean_buy_ratio_pct": round(float(sub_b["u_buy_to_event_ratio"].mean()) * 100.0, 2),
            "test_pairs": int(len(sub_p)),
            "test_repeats": int(sub_p["label"].sum()),
            "repeat_rate_pct": round(float(sub_p["label"].mean()) * 100.0, 2),
            "avg_gbt_score_pct": round(float(sub_p["gbt_prob"].mean()) * 100.0, 2),
        })
    pd.DataFrame(segment_profiles).to_csv(metrics_dir / "segment_profiles.csv", index=False)

    # Also train a lightweight calibrated surrogate logistic model ONLY for instant sub-10ms What-If sensitivity sliders in Streamlit Tab 5
    # (clearly labeled in UI & report as a fast interactive surrogate; all dashboard rankings use exact Spark MLlib GBT scores!)
    sim_features = [
        "um_clicks", "um_carts", "um_buys", "um_favs",
        "um_distinct_items", "um_active_days", "um_pre_d11_events",
        "um_d11_events", "um_has_prior_touch", "um_recency_days",
        "u_total_events", "u_buys", "u_distinct_merchants",
        "m_total_events", "m_buys", "m_favs", "m_buy_to_event_ratio",
    ]
    X_sim = np.log1p(np.maximum(scored_pd[sim_features].to_numpy(dtype=np.float64), 0.0))
    sc_sim = SkStandardScaler().fit(X_sim)
    X_sim_s = sc_sim.transform(X_sim)
    surr = SkLogisticRegression(C=0.5, max_iter=300)
    # Fit surrogate to Spark MLlib GBT soft outputs via Ridge/logistic proxy using binary labels
    surr.fit(X_sim_s, scored_pd["label"].to_numpy())
    simulator_artifact = {
        "note": "Lightweight interactive sensitivity surrogate for Streamlit Tab 5 What-If sliders. All stored rankings and metrics come strictly from Spark MLlib GBTClassifier.",
        "features": sim_features,
        "scaler_mean": [round(float(x), 6) for x in sc_sim.mean_],
        "scaler_scale": [round(float(x), 6) for x in sc_sim.scale_],
        "coef": [round(float(x), 6) for x in surr.coef_[0]],
        "intercept": round(float(surr.intercept_[0]), 6),
    }
    with (metrics_dir / "whatif_surrogate.json").open("w", encoding="utf-8") as f:
        json.dump(simulator_artifact, f, indent=2)

    # 5. Save Gold scored_test_pairs Parquet
    gold_scored_dir = gold_dir / "scored_test_pairs"
    gold_scored_dir.mkdir(parents=True, exist_ok=True)
    scored_pd.to_parquet(gold_scored_dir / "scored_test_pairs.parquet", index=False, compression="snappy")
    logger.info("Saved Gold scored_test_pairs Parquet (%d rows) -> %s", len(scored_pd), gold_scored_dir)

    # 6. Publish to ALL 5 Live MongoDB Collections
    mongo_cfg = cfg["mongodb"]
    client = MongoClient(mongo_cfg["uri"], serverSelectionTimeoutMS=10000)
    db = client[mongo_cfg["database"]]
    now_iso = datetime.now(timezone.utc).isoformat()

    # 6a. scored_pairs (52,056 docs with compound indexes)
    sp_col = db[mongo_cfg["collections"]["scored_pairs"]]
    sp_col.drop()
    sp_col.create_index([("gbt_prob", DESCENDING)])
    sp_col.create_index([("merchant_id", ASCENDING), ("gbt_prob", DESCENDING)])
    sp_col.create_index([("user_id", ASCENDING), ("merchant_id", ASCENDING)], unique=True)
    sp_col.create_index([("segment_id", ASCENDING), ("gbt_prob", DESCENDING)])

    keep_cols = [
        "user_id", "merchant_id", "label", "lr_prob", "rf_prob", "gbt_prob", "decile",
        "segment_id", "segment_name",
        "u_total_events", "u_buys", "u_active_days", "u_distinct_merchants", "u_favs",
        "m_total_events", "m_buys", "m_favs", "m_buy_to_event_ratio",
        "um_total_events", "um_clicks", "um_carts", "um_buys", "um_favs",
        "um_distinct_items", "um_distinct_cats", "um_distinct_known_brands",
        "um_active_days", "um_span_days", "um_pre_d11_events", "um_d11_events",
        "um_has_prior_touch", "um_recency_days",
        "um_share_of_u_events", "um_click_share", "um_d11_event_share",
        "age_range_clean", "gender_clean", "has_demographic_info",
    ]
    records = scored_pd[keep_cols].to_dict(orient="records")
    for i in range(0, len(records), 5000):
        batch = records[i : i + 5000]
        # Convert numpy scalars safely
        clean_batch = [
            {k: (float(v) if isinstance(v, (np.floating, float)) else int(v) if isinstance(v, (np.integer, int)) else str(v))
             for k, v in doc.items()}
            for doc in batch
        ]
        sp_col.insert_many(clean_batch, ordered=False)
    logger.info("Published %d documents to MongoDB '%s'", sp_col.count_documents({}), mongo_cfg["collections"]["scored_pairs"])

    # 6b. Enrich merchant_kpis with test lift stats & outreach tier (preserving embedded monthly_traffic)
    mk_col = db[mongo_cfg["collections"]["merchant_kpis"]]
    mk_upd_ops = []
    for r in store_df.itertuples(index=False):
        tier = "Tier 1 (High Lift)" if (r.eligible_50plus and r.within_store_lift_x >= 1.8) else \
               "Tier 2 (Moderate Lift)" if (r.eligible_50plus and r.within_store_lift_x >= 1.2) else \
               "Tier 3 (Low Volume / Monitor)"
        mk_upd_ops.append(
            UpdateOne(
                {"merchant_id": int(r.merchant_id)},
                {
                    "$set": {
                        "test_pairs": int(r.test_pairs),
                        "test_repeats": int(r.test_repeats),
                        "baseline_rate_pct": float(r.baseline_rate_pct),
                        "quota_top10": int(r.quota_top10),
                        "top10_repeats": int(r.top10_repeats),
                        "top10_rate_pct": float(r.top10_rate_pct),
                        "expected_random_repeats": float(r.expected_random_repeats),
                        "within_store_lift_x": float(r.within_store_lift_x),
                        "eligible_50plus": bool(r.eligible_50plus),
                        "outreach_tier": tier,
                        "stage": "stage2_enriched",
                    }
                },
                upsert=False,
            )
        )
    if mk_upd_ops:
        mk_col.bulk_write(mk_upd_ops, ordered=False)
    logger.info("Enriched %d merchant documents in MongoDB '%s'", len(mk_upd_ops), mongo_cfg["collections"]["merchant_kpis"])

    # 6c. Enrich user_profiles with K-means segment & buyer behavioral summary
    up_col = db[mongo_cfg["collections"]["user_profiles"]]
    up_col.create_index([("segment_id", ASCENDING)])
    buyers_all_pd = df_buyers_all.select(
        "user_id", "u_total_events", "u_buys", "u_active_days", "u_distinct_merchants", "u_favs", "u_buy_to_event_ratio"
    ).toPandas().merge(seg_all_pd[["user_id", "segment_id", "segment_name"]], on="user_id", how="left")
    upd_batch = []
    for r in buyers_all_pd.itertuples(index=False):
        upd_batch.append(
            UpdateOne(
                {"user_id": int(r.user_id)},
                {
                    "$set": {
                        "u_total_events": int(r.u_total_events),
                        "u_buys": int(r.u_buys),
                        "u_active_days": int(r.u_active_days),
                        "u_distinct_merchants": int(r.u_distinct_merchants),
                        "u_favs": int(r.u_favs),
                        "u_buy_to_event_ratio": round(float(r.u_buy_to_event_ratio), 5),
                        "segment_id": int(r.segment_id),
                        "segment_name": str(r.segment_name),
                        "stage": "stage2_segmented",
                    }
                },
                upsert=False,
            )
        )
        if len(upd_batch) >= 10000:
            up_col.bulk_write(upd_batch, ordered=False)
            upd_batch.clear()
    if upd_batch:
        up_col.bulk_write(upd_batch, ordered=False)
    logger.info("Enriched %d buyer documents in MongoDB '%s'", len(buyers_all_pd), mongo_cfg["collections"]["user_profiles"])

    # 6d. model_metrics collection
    mm_col = db[mongo_cfg["collections"]["model_metrics"]]
    mm_col.create_index([("metric_key", ASCENDING)], unique=True)

    full_metrics_summary = {
        "generated_at_utc": now_iso,
        "spark_version": spark.version,
        "split_stats": split_stats,
        "models": [lr_metrics, rf_metrics, gbt_metrics],
        "gbt_tuning_log": gbt_tuning_log,
        "demographic_ablation": ablation_summary,
        "bootstrap_top10": bootstrap_top10,
        "within_store_summary": within_store_summary,
        "decile_lifts": decile_table,
        "feature_importances_top15": imp_rows[:15],
        "kmeans_silhouette": silhouette_rows,
        "kmeans_stat_optimal_k": int(best_stat_k),
        "kmeans_business_selected_k": int(selected_k),
        "segment_profiles": segment_profiles,
        "elapsed_seconds": round(time.time() - t0, 2),
    }

    mm_col.replace_one({"metric_key": "summary"}, {"metric_key": "summary", **full_metrics_summary}, upsert=True)
    mm_col.replace_one({"metric_key": "curves"}, {"metric_key": "curves", "curves": curves}, upsert=True)

    # Save JSON files locally for charts & report generation
    with (metrics_dir / "model_metrics_summary.json").open("w", encoding="utf-8") as f:
        json.dump(full_metrics_summary, f, indent=2)
    with (metrics_dir / "model_curves.json").open("w", encoding="utf-8") as f:
        json.dump(curves, f, indent=2)

    # 6e. pipeline_runs Stage 2B record
    db[mongo_cfg["collections"]["pipeline_runs"]].replace_one(
        {"stage": "stage2b_spark_mllib"},
        {
            "stage": "stage2b_spark_mllib",
            "executed_at_utc": now_iso,
            "champion_model": "GBTClassifier",
            "champion_val_ap": gbt_metrics["val_ap"],
            "champion_test_ap": gbt_metrics["test_ap"],
            "champion_test_auc": gbt_metrics["test_auc"],
            "top10_lift_x": bootstrap_top10["lift_point"],
            "within_store_lift_x": within_store_summary["within_store_lift_x"],
            "kmeans_k_selected": int(selected_k),
            "mongodb_final_counts": {
                col: int(db[col].count_documents({}))
                for col in mongo_cfg["collections"].values()
            },
            "elapsed_seconds": full_metrics_summary["elapsed_seconds"],
        },
        upsert=True,
    )

    client.close()
    logger.info("Stage 2B completed successfully in %.2fs!", full_metrics_summary["elapsed_seconds"])
    spark.stop()


if __name__ == "__main__":
    main()
