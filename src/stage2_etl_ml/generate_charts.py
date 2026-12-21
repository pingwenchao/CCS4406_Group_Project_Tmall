"""Generate 6 publication-grade 300-DPI figures directly from pipeline metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

from src.utils.config_loader import load_config

# UPM-inspired executive palette
NAVY = "#0F2B46"
TEAL = "#0E7C7B"
CRIMSON = "#C83E4D"
AMBER = "#E09F3E"
SLATE = "#4A6572"
LIGHT_BG = "#F6F8FA"
GRID_COLOR = "#D8E0E8"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#B0BEC5",
    "axes.linewidth": 0.9,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "figure.facecolor": "white",
    "savefig.dpi": 300,
})


def make_fig1_architecture(out_path: Path, s1: dict, dq: dict, mm: dict) -> None:
    fig, ax = plt.subplots(figsize=(14, 7.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    # Title banner
    ax.add_patch(FancyBboxPatch((0.2, 6.2), 13.6, 0.8, boxstyle="round,pad=0.08", facecolor=NAVY, edgecolor="none"))
    ax.text(7.0, 6.68, "End-to-End Big Data Analytics Architecture Blueprint", ha="center", va="center",
            color="white", fontsize=15, fontweight="bold")
    ax.text(7.0, 6.38, "CCS4406 Tmall Double 11 Repeat-Buyer Prediction  |  Medallion Parquet Lake + MongoDB 7.0 + Apache Spark 3.5 + Live Streamlit BI",
            ha="center", va="center", color="#D0E1F0", fontsize=9.2)

    layers = [
        {
            "x": 0.35, "w": 2.9, "color": "#264653", "hdr": "LAYER 1: RAW INGESTION",
            "boxes": [
                ("Kaggle Source Archive", f"IJCAI-15 / Tianchi Mirror\nSHA-256 Verified ZIP"),
                ("user_log_format1.csv", f"{s1['row_counts']['user_log_raw']:,} rows\n{s1['storage_comparison']['raw_user_log_csv_mb']:,.1f} MiB"),
                ("user_info_format1.csv", f"{s1['row_counts']['user_info_raw']:,} buyer profiles\nAge & Gender"),
                ("train_format1.csv", f"{s1['row_counts']['train_labels_raw']:,} labeled pairs\n6.12% Repeat Rate"),
            ],
        },
        {
            "x": 3.7, "w": 3.1, "color": TEAL, "hdr": "LAYER 2: STORAGE & LAKE",
            "boxes": [
                ("Bronze Parquet Lake", f"Partitioned by month (7 dirs)\n{s1['storage_comparison']['bronze_user_log_parquet_mb']:,.1f} MiB ({s1['storage_comparison']['compression_ratio_x']}x smaller)"),
                ("Silver Cleaned Parquet", f"{dq['user_log_audit']['retained_row_count']:,} rows\n46 late events removed"),
                ("Gold Feature & Score Lake", f"260,864 × {dq['gold_features']['feature_count']} features\n{mm['split_stats'][2]['pairs']:,} scored test pairs"),
                ("MongoDB 7.0 (5 Collections)", "scored_pairs · merchant_kpis\nuser_profiles · model_metrics\npipeline_runs (indexed)"),
            ],
        },
        {
            "x": 7.25, "w": 3.1, "color": "#1D5B79", "hdr": "LAYER 3: PYSPARK & MLLIB",
            "boxes": [
                ("PySpark SQL ETL Engine", "Explicit StructType Schemas\nSemi-Join & Broadcast Opt.\nZero nulls verified"),
                ("Supervised MLlib Models", f"LR · RandomForest · GBT\nBest AP: {mm['models'][2]['test_ap']:.4f}\nROC-AUC: {mm['models'][2]['test_auc']:.4f}"),
                ("Demographic Ablation", "With vs Without user_info\nBuyer-disjoint 60/20/20\nZero leakage verified"),
                ("K-Means Segmentation", f"Spark MLlib K=2..6\n{mm['kmeans_business_selected_k']} buyer personas\n1,000× Bootstrap CI"),
            ],
        },
        {
            "x": 10.8, "w": 2.85, "color": CRIMSON, "hdr": "LAYER 4: LIVE BI DASHBOARD",
            "boxes": [
                ("Streamlit + Plotly App", "Live MongoDB pymongo\nSub-second filtering"),
                ("Campaign & ROI Planner", f"Top-10% Lift: {mm['bootstrap_top10']['lift_point']:.2f}×\nInteractive Break-Even"),
                ("Store & Segment Views", f"{mm['within_store_summary']['eligible_merchants']} Stores (≥50 pairs)\nWithin-store Lift: {mm['within_store_summary']['within_store_lift_x']:.2f}×"),
                ("What-If & Pipeline Audit", "Single-pair live lookup\nData quality & governance"),
            ],
        },
    ]

    for lyr in layers:
        x, w = lyr["x"], lyr["w"]
        # Container background
        ax.add_patch(FancyBboxPatch((x, 1.05), w, 4.85, boxstyle="round,pad=0.06",
                                    facecolor=LIGHT_BG, edgecolor=lyr["color"], linewidth=1.8))
        ax.add_patch(FancyBboxPatch((x, 5.42), w, 0.48, boxstyle="round,pad=0.02",
                                    facecolor=lyr["color"], edgecolor="none"))
        ax.text(x + w / 2, 5.66, lyr["hdr"], ha="center", va="center", color="white",
                fontsize=8.6, fontweight="bold")
        y_top = 4.95
        for title, desc in lyr["boxes"]:
            ax.add_patch(FancyBboxPatch((x + 0.14, y_top - 0.62), w - 0.28, 0.9,
                                        boxstyle="round,pad=0.04", facecolor="white",
                                        edgecolor="#CBD5E1", linewidth=1.0))
            ax.text(x + w / 2, y_top + 0.08, title, ha="center", va="center",
                    color=NAVY, fontsize=8.4, fontweight="bold")
            ax.text(x + w / 2, y_top - 0.27, desc, ha="center", va="center",
                    color="#334155", fontsize=7.4, linespacing=1.28)
            y_top -= 1.08

    # Connecting arrows between layers
    arrow_xs = [(3.27, 3.68), (6.82, 7.23), (10.37, 10.78)]
    for x0, x1 in arrow_xs:
        ax.annotate("", xy=(x1, 3.35), xytext=(x0, 3.35),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", lw=2.4, color=NAVY))

    # Cross-cutting governance bar
    ax.add_patch(FancyBboxPatch((0.35, 0.22), 13.3, 0.62, boxstyle="round,pad=0.05",
                                facecolor="#E8F1F5", edgecolor=SLATE, linewidth=1.1, linestyle="--"))
    ax.text(7.0, 0.53,
            "Cross-Cutting Governance & Reproducibility:  SHA-256 Checksum  ·  Pseudonymized IDs (PDPA-Aligned)  ·  Buyer-Disjoint Splits  ·  Portable JDK 17 + Winutils  ·  GitHub Repo",
            ha="center", va="center", color=NAVY, fontsize=8.7, fontweight="bold")

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def make_fig2_monthly_funnel(out_path: Path, funnel_df: pd.DataFrame, dq: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), gridspec_kw={"width_ratios": [1.35, 1.0]})

    month_names = {5: "May\n(11-31)", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov\n(1-11)"}
    labels = [month_names.get(int(m), str(m)) for m in funnel_df["month"]]
    x = np.arange(len(labels))
    clicks_m = funnel_df["clicks"] / 1e6
    buys_m = funnel_df["buys"] / 1e6
    favs_m = funnel_df["favs"] / 1e6

    w = 0.58
    ax1.bar(x, clicks_m, width=w, color=NAVY, label="Clicks")
    ax1.bar(x, favs_m, width=w, bottom=clicks_m, color=TEAL, label="Favourites (Saves)")
    ax1.bar(x, buys_m, width=w, bottom=clicks_m + favs_m, color=CRIMSON, label="Purchases")
    totals = (funnel_df["total_events"] / 1e6).to_numpy()
    for i, tot in enumerate(totals):
        ax1.text(i, tot + 0.35, f"{tot:.1f}M", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Events (Millions)")
    ax1.set_title("A. Monthly Activity Surge (Double 11 Peak)")
    ax1.grid(axis="y", color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax1.set_axisbelow(True)
    ax1.set_ylim(0, totals.max() * 1.16)
    ax1.legend(loc="upper left", frameon=True, facecolor="white")

    # Panel B: Action Type Distribution (log-readable horizontal bar with exact shares)
    act = dq["user_log_audit"]["action_totals_retained"]
    cats = ["Clicks (0)", "Purchases (2)", "Favourites (3)", "Add-to-Cart (1)"]
    vals = [act["clicks_0"], act["purchases_2"], act["favourites_3"], act["carts_1"]]
    colors = [NAVY, CRIMSON, TEAL, AMBER]
    total_act = sum(vals)
    y = np.arange(len(cats))
    bars = ax2.barh(y, [v / 1e6 for v in vals], color=colors, height=0.58)
    ax2.set_yticks(y)
    ax2.set_yticklabels(cats)
    ax2.invert_yaxis()
    ax2.set_xlabel("Events (Millions)")
    ax2.set_title("B. Retained Behavioral Action Breakdown")
    ax2.grid(axis="x", color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax2.set_axisbelow(True)
    ax2.set_xlim(0, max(vals) / 1e6 * 1.28)
    for b, v in zip(bars, vals):
        pct = v * 100.0 / total_act
        ax2.text(b.get_width() + 0.7, b.get_y() + b.get_height() / 2,
                 f"{v/1e6:.2f}M ({pct:.2f}%)", va="center", fontsize=8.3, color=NAVY, fontweight="bold")

    fig.suptitle("Tmall Double 11 Pre-Cutoff Event Volume & Behavioral Mix (54.93M Retained Events)",
                 fontsize=13, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def make_fig3_pr_roc(out_path: Path, mm: dict, curves: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9))
    palette = {
        "LogisticRegression": SLATE,
        "RandomForestClassifier": TEAL,
        "GBTClassifier": CRIMSON,
    }
    labels_pretty = {
        "LogisticRegression": "Logistic Regression",
        "RandomForestClassifier": "Random Forest",
        "GBTClassifier": "Spark GBT (Champion)",
    }
    m_map = {m["model"]: m for m in mm["models"]}
    baseline = mm["bootstrap_top10"]["baseline_repeat_rate_pct"] / 100.0

    for k in ["LogisticRegression", "RandomForestClassifier", "GBTClassifier"]:
        lw = 2.4 if k == "GBTClassifier" else 1.7
        ax1.plot(curves[k]["pr"]["recall"], curves[k]["pr"]["precision"],
                 color=palette[k], lw=lw,
                 label=f"{labels_pretty[k]} (AP={m_map[k]['test_ap']:.4f})")
        ax2.plot(curves[k]["roc"]["fpr"], curves[k]["roc"]["tpr"],
                 color=palette[k], lw=lw,
                 label=f"{labels_pretty[k]} (AUC={m_map[k]['test_auc']:.4f})")

    ax1.axhline(baseline, color="#94A3B8", linestyle="--", lw=1.3, label=f"No-Skill Baseline ({baseline*100:.2f}%)")
    ax1.set_xlabel("Recall")
    ax1.set_ylabel("Precision")
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 0.55)
    ax1.set_title("A. Precision–Recall Curve (Imbalanced Target)")
    ax1.grid(color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax1.legend(loc="upper right", frameon=True, facecolor="white")

    ax2.plot([0, 1], [0, 1], color="#94A3B8", linestyle="--", lw=1.3, label="Random Classifier (AUC=0.5000)")
    ax2.set_xlabel("False Positive Rate")
    ax2.set_ylabel("True Positive Rate (Recall)")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_title("B. ROC Curve (Test Set)")
    ax2.grid(color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax2.legend(loc="lower right", frameon=True, facecolor="white")

    fig.suptitle("Spark MLlib Supervised Model Comparison on Held-Out Test Buyers",
                 fontsize=13, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def make_fig4_confusion_deciles(out_path: Path, mm: dict, decile_df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9), gridspec_kw={"width_ratios": [1.0, 1.35]})

    gbt = [m for m in mm["models"] if m["model"] == "GBTClassifier"][0]
    cm = np.array([[gbt["tp"], gbt["fn"]], [gbt["fp"], gbt["tn"]]])
    im = ax1.imshow(cm, cmap="Blues", aspect="auto")
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["Flagged\n(Pred = 1)", "Unflagged\n(Pred = 0)"])
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(["Actual Repeat\n(Label = 1)", "No Repeat\n(Label = 0)"])
    ax1.set_title(f"A. GBT Confusion Matrix (Thr = {gbt['threshold']*100:.2f}%)")
    cell_labels = [["TP", "FN"], ["FP", "TN"]]
    thresh = cm.max() / 2
    for i in range(2):
        for j in range(2):
            col = "white" if cm[i, j] > thresh else NAVY
            pct = cm[i, j] * 100.0 / cm.sum()
            ax1.text(j, i, f"{cell_labels[i][j]}\n{cm[i, j]:,}\n({pct:.1f}%)",
                     ha="center", va="center", color=col, fontsize=10.2, fontweight="bold")
    fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    # Panel B: Decile repeat rate & Lift
    d = decile_df["decile"].astype(int).to_numpy()
    rates = decile_df["repeat_rate_pct"].to_numpy()
    lifts = decile_df["lift_x"].to_numpy()
    base = mm["bootstrap_top10"]["baseline_repeat_rate_pct"]
    bar_colors = [CRIMSON if i == 0 else TEAL if i < 3 else SLATE for i in range(len(d))]
    bars = ax2.bar(d, rates, color=bar_colors, width=0.68)
    ax2.axhline(base, color=NAVY, linestyle="--", lw=1.4, label=f"Overall Baseline ({base:.2f}%)")
    for b, r, lf in zip(bars, rates, lifts):
        ax2.text(b.get_x() + b.get_width() / 2, r + 0.25, f"{r:.1f}%\n({lf:.2f}×)",
                 ha="center", va="bottom", fontsize=7.6, color=NAVY, fontweight="bold")
    ax2.set_xticks(d)
    ax2.set_xticklabels([f"D{i}" for i in d])
    ax2.set_xlabel("Score Decile (D1 = Highest 10% Propensity)")
    ax2.set_ylabel("Observed Repeat Rate (%)")
    ax2.set_ylim(0, rates.max() * 1.28)
    ax2.set_title("B. Repeat Rate & Lift by GBT Score Decile")
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper right", frameon=True, facecolor="white")

    fig.suptitle("Champion Spark MLlib GBTClassifier: Threshold Errors & Operational Decile Lift",
                 fontsize=13, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def make_fig5_feature_importance(out_path: Path, imp_df: pd.DataFrame) -> None:
    top15 = imp_df.head(15).copy().iloc[::-1]
    cat_colors = {
        "Buyer": NAVY,
        "Merchant": TEAL,
        "Buyer-Merchant Pair": CRIMSON,
        "Affinity Ratio": AMBER,
        "Demographic": "#6D597A",
    }
    colors = [cat_colors.get(c, SLATE) for c in top15["category"]]

    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    bars = ax.barh(top15["feature"], top15["importance"], color=colors, height=0.68)
    for b, v in zip(bars, top15["importance"]):
        ax.text(v + 0.002, b.get_y() + b.get_height() / 2, f"{v:.4f}", va="center", fontsize=8.4, color=NAVY, fontweight="bold")
    ax.set_xlabel("Normalized Feature Importance (Spark MLlib GBT)")
    ax.set_title("Top 15 Predictors of Six-Month Repeat Purchase (Grouped by Feature Family)")
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlim(0, top15["importance"].max() * 1.18)

    handles = [patches.Patch(color=v, label=k) for k, v in cat_colors.items() if k in set(top15["category"])]
    ax.legend(handles=handles, title="Feature Group", loc="lower right", frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def make_fig6_kmeans(out_path: Path, sil_df: pd.DataFrame, seg_df: pd.DataFrame, mm: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9), gridspec_kw={"width_ratios": [1.0, 1.35]})

    ax1.plot(sil_df["k"], sil_df["silhouette"], marker="o", markersize=8, lw=2.2, color=NAVY)
    sel_k = int(mm["kmeans_business_selected_k"])
    stat_k = int(mm["kmeans_stat_optimal_k"])
    for r in sil_df.itertuples(index=False):
        ax1.text(r.k, r.silhouette + 0.008, f"{r.silhouette:.3f}", ha="center", fontsize=8.5, color=NAVY, fontweight="bold")
    ax1.axvline(stat_k, color=TEAL, linestyle="--", lw=1.2, label=f"Max Silhouette (K={stat_k})")
    ax1.axvline(sel_k, color=CRIMSON, linestyle=":", lw=1.6, label=f"Selected Personas (K={sel_k})")
    ax1.set_xticks(sil_df["k"])
    ax1.set_xlabel("Number of Clusters (K)")
    ax1.set_ylabel("Validation Silhouette Score")
    ax1.set_ylim(max(0, sil_df["silhouette"].min() - 0.05), sil_df["silhouette"].max() + 0.06)
    ax1.set_title("A. Spark MLlib K-Means Silhouette Evaluation")
    ax1.grid(color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax1.legend(loc="upper right", frameon=True, facecolor="white")

    # Panel B: Segment repeat rate & buyer count
    x = np.arange(len(seg_df))
    colors = [SLATE, TEAL, "#1D5B79", CRIMSON][: len(seg_df)]
    bars = ax2.bar(x, seg_df["repeat_rate_pct"], color=colors, width=0.58)
    base = mm["bootstrap_top10"]["baseline_repeat_rate_pct"]
    ax2.axhline(base, color=NAVY, linestyle="--", lw=1.3, label=f"Overall Baseline ({base:.2f}%)")
    for b, r in zip(bars, seg_df.itertuples(index=False)):
        ax2.text(b.get_x() + b.get_width() / 2, r.repeat_rate_pct + 0.18,
                 f"{r.repeat_rate_pct:.2f}%\n({r.test_buyers:,} buyers)",
                 ha="center", va="bottom", fontsize=7.8, color=NAVY, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([n.replace(" ", "\n") for n in seg_df["segment_name"]])
    ax2.set_ylabel("Observed 6-Month Repeat Rate (%)")
    ax2.set_ylim(0, seg_df["repeat_rate_pct"].max() * 1.28)
    ax2.set_title(f"B. Buyer Personas & Repeat Rates (K={sel_k})")
    ax2.grid(axis="y", color=GRID_COLOR, linestyle="--", alpha=0.8)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper left", frameon=True, facecolor="white")

    fig.suptitle("Unsupervised Buyer Segmentation Using Spark MLlib K-Means",
                 fontsize=13, fontweight="bold", color=NAVY, y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    cfg = load_config()
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    figures_dir: Path = cfg["abs_paths"]["figures_dir"]
    figures_dir.mkdir(parents=True, exist_ok=True)

    with (metrics_dir / "stage1_storage_audit.json").open("r", encoding="utf-8") as f:
        s1 = json.load(f)
    with (metrics_dir / "data_quality_audit.json").open("r", encoding="utf-8") as f:
        dq = json.load(f)
    with (metrics_dir / "model_metrics_summary.json").open("r", encoding="utf-8") as f:
        mm = json.load(f)
    with (metrics_dir / "model_curves.json").open("r", encoding="utf-8") as f:
        curves = json.load(f)

    funnel_df = pd.read_csv(metrics_dir / "monthly_funnel.csv")
    decile_df = pd.read_csv(metrics_dir / "decile_lifts.csv")
    imp_df = pd.read_csv(metrics_dir / "feature_importances.csv")
    sil_df = pd.read_csv(metrics_dir / "cluster_silhouette.csv")
    seg_df = pd.read_csv(metrics_dir / "segment_profiles.csv")

    make_fig1_architecture(figures_dir / "fig1_architecture_blueprint.png", s1, dq, mm)
    make_fig2_monthly_funnel(figures_dir / "fig2_monthly_traffic_funnel.png", funnel_df, dq)
    make_fig3_pr_roc(figures_dir / "fig3_pr_roc_curves.png", mm, curves)
    make_fig4_confusion_deciles(figures_dir / "fig4_confusion_and_lift_deciles.png", mm, decile_df)
    make_fig5_feature_importance(figures_dir / "fig5_feature_importance.png", imp_df)
    make_fig6_kmeans(figures_dir / "fig6_kmeans_segmentation.png", sil_df, seg_df, mm)

    print("[charts] Generated all 6 300-DPI figures in", figures_dir)
    for p in sorted(figures_dir.glob("fig*.png")):
        print(f"  {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
