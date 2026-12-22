"""Stage 3: Live Interactive Executive BI Dashboard (Streamlit + Plotly + MongoDB 7.0 / Atlas)."""

from __future__ import annotations

import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pymongo import DESCENDING, MongoClient

from src.utils.config_loader import load_config

NAVY = "#0F2B46"
TEAL = "#0E7C7B"
CRIMSON = "#C83E4D"
AMBER = "#E09F3E"
SLATE = "#4A6572"

MODEL_OPTIONS = {
    "GBTClassifier (Champion)": ("GBTClassifier", "gbt_prob"),
    "LogisticRegression": ("LogisticRegression", "lr_prob"),
    "RandomForestClassifier": ("RandomForestClassifier", "rf_prob"),
}

AGE_LABELS = {
    0: "Unknown",
    1: "<18",
    2: "18–24",
    3: "25–29",
    4: "30–34",
    5: "35–39",
    6: "40–49",
    7: "≥50",
    8: "≥50",
}
AGE_ORDER = ["Unknown", "<18", "18–24", "25–29", "30–34", "35–39", "40–49", "≥50"]

GENDER_LABELS = {
    0: "Female",
    1: "Male",
    2: "Unknown",
}
GENDER_ORDER = ["Female", "Male", "Unknown"]

MONTH_LABELS = {
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Oct",
    11: "Nov (1–11)",
}

st.set_page_config(
    page_title="Tmall Double 11 Repeat-Buyer Analytics | CCS4406",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Executive styling
st.markdown(
    f"""
    <style>
    .block-container {{ padding-top: 3.1rem; padding-bottom: 1.5rem; }}
    .kpi-card {{
        background: #FFFFFF;
        border: 1px solid #DDE5ED;
        border-top: 4px solid {NAVY};
        border-radius: 10px;
        padding: 14px 16px;
        box-shadow: 0 2px 6px rgba(15,43,70,0.05);
    }}
    .kpi-card.accent {{ border-top-color: {CRIMSON}; }}
    .kpi-card.teal {{ border-top-color: {TEAL}; }}
    .kpi-label {{ color: #52667A; font-size: 0.78rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-value {{ color: {NAVY}; font-size: 1.85rem; font-weight: 800; margin: 2px 0; }}
    .kpi-sub {{ color: #6B7C8D; font-size: 0.78rem; }}
    .mini-card {{
        background: #FFFFFF;
        border: 1px solid #DDE5ED;
        border-top: 3px solid {TEAL};
        border-radius: 8px;
        padding: 10px 12px;
        min-height: 70px;
    }}
    .mini-label {{ color: #52667A; font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; margin-bottom: 4px; }}
    .mini-value {{ font-size: 1.05rem; font-weight: 700; color: {NAVY}; line-height: 1.25; white-space: normal; }}
    .lineage-grid {{
        display: flex;
        flex-wrap: wrap;
        align-items: stretch;
        gap: 6px;
        margin: 12px 0 16px 0;
    }}
    .lineage-step {{
        flex: 1 1 150px;
        background: #FFFFFF;
        border: 1px solid #DDE5ED;
        border-top: 4px solid {NAVY};
        border-radius: 9px;
        padding: 10px 12px;
        box-shadow: 0 1px 4px rgba(15,43,70,0.04);
    }}
    .lineage-step.teal {{ border-top-color: {TEAL}; }}
    .lineage-step.crimson {{ border-top-color: {CRIMSON}; }}
    .lineage-step.amber {{ border-top-color: {AMBER}; }}
    .lineage-tag {{ font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: #52667A; }}
    .lineage-title {{ font-size: 0.92rem; font-weight: 800; color: {NAVY}; margin: 2px 0; }}
    .lineage-meta {{ font-size: 0.74rem; color: #6B7C8D; line-height: 1.3; }}
    .lineage-arrow {{
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
        font-weight: 800;
        color: #7D91A4;
        padding: 0 1px;
    }}
    .banner {{
        background: linear-gradient(90deg, {NAVY} 0%, #1D5B79 100%);
        color: white;
        padding: 14px 20px;
        border-radius: 10px;
        margin-bottom: 14px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_config():
    return load_config()


def resolve_mongo_settings(mongo_cfg: dict) -> tuple[str, str]:
    """Resolve MongoDB URI & DB: st.secrets -> environment variables -> pipeline_config.yaml."""
    uri = mongo_cfg["uri"]
    db_name = mongo_cfg["database"]
    if os.environ.get("MONGODB_URI"):
        uri = os.environ["MONGODB_URI"]
    if os.environ.get("MONGODB_DB"):
        db_name = os.environ["MONGODB_DB"]
    try:
        if "MONGODB_URI" in st.secrets:
            uri = str(st.secrets["MONGODB_URI"])
        if "MONGODB_DB" in st.secrets:
            db_name = str(st.secrets["MONGODB_DB"])
    except Exception:
        # No secrets.toml present in local run
        pass
    return uri, db_name


@st.cache_resource
def get_mongo_handle():
    """Return a cached pooled (MongoClient, db, mongo_cfg) handle for live indexed lookups."""
    cfg = get_config()
    mongo_cfg = cfg["mongodb"]
    mongo_uri, mongo_db = resolve_mongo_settings(mongo_cfg)
    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=6000)
        db = client[mongo_db]
        return client, db, mongo_cfg
    except Exception:
        return None, None, mongo_cfg


def live_mongo_lookup(user_id: int, merchant_id: int, scored_fallback: pd.DataFrame) -> dict:
    """Execute timed indexed MongoDB queries against user_profiles (212k) and scored_pairs (52k)."""
    _, db, mongo_cfg = get_mongo_handle()
    uid = int(user_id)
    mid = int(merchant_id)

    if db is not None:
        t0 = time.perf_counter()
        try:
            up_col = db[mongo_cfg["collections"]["user_profiles"]]
            sp_col = db[mongo_cfg["collections"]["scored_pairs"]]
            user_doc = up_col.find_one({"user_id": uid}, {"_id": 0})
            pair_query = {"user_id": uid}
            if mid > 0:
                pair_query["merchant_id"] = mid
            pair_docs = list(sp_col.find(pair_query, {"_id": 0}).sort("gbt_prob", DESCENDING).limit(10))
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "user_profile": user_doc,
                "pairs": pair_docs,
                "latency_ms": latency_ms,
                "live_mongo": True,
                "error": None,
            }
        except Exception as exc:
            err_name = type(exc).__name__
    else:
        err_name = "ClientUnavailable"

    # Graceful in-memory fallback when MongoDB is offline
    t0 = time.perf_counter()
    matched = scored_fallback[scored_fallback["user_id"] == uid]
    if mid > 0:
        matched = matched[matched["merchant_id"] == mid]
    pair_docs = matched.sort_values("gbt_prob", ascending=False).head(10).to_dict(orient="records")
    latency_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "user_profile": None,
        "pairs": pair_docs,
        "latency_ms": latency_ms,
        "live_mongo": False,
        "error": err_name,
    }


def live_mongo_inspect_collection(collection_key: str) -> dict:
    """Fetch live count, index definitions, and one representative document from MongoDB."""
    _, db, mongo_cfg = get_mongo_handle()
    col_name = mongo_cfg["collections"][collection_key]

    if db is not None:
        t0 = time.perf_counter()
        try:
            col = db[col_name]
            count = int(col.count_documents({}))
            raw_indexes = list(col.list_indexes())
            idx_rows = [
                {
                    "Index Name": str(idx.get("name", "")),
                    "Key Spec": str(dict(idx.get("key", {}))),
                    "Unique": bool(idx.get("unique", False)),
                }
                for idx in raw_indexes
            ]
            if collection_key == "merchant_kpis":
                doc = col.find_one(
                    {"eligible_50plus": True, "monthly_traffic": {"$exists": True}},
                    {"_id": 0},
                )
            elif collection_key == "scored_pairs":
                doc = col.find_one({}, {"_id": 0}, sort=[("gbt_prob", DESCENDING)])
            elif collection_key == "user_profiles":
                doc = col.find_one({"stage": "stage2_segmented"}, {"_id": 0})
            elif collection_key == "model_metrics":
                full_doc = col.find_one({"metric_key": "summary"}, {"_id": 0}) or {}
                doc = {
                    k: v
                    for k, v in full_doc.items()
                    if k in ("metric_key", "generated_at_utc", "spark_version", "kmeans_stat_optimal_k", "kmeans_business_selected_k", "demographic_ablation", "bootstrap_top10", "within_store_summary")
                }
                if "models" in full_doc:
                    doc["models_preview"] = [
                        {mk: m.get(mk) for mk in ("model", "val_ap", "test_ap", "test_auc", "test_brier", "f1")}
                        for m in full_doc["models"]
                    ]
            else:
                doc = col.find_one({}, {"_id": 0}, sort=[("executed_at_utc", DESCENDING)])
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "live_mongo": True,
                "collection": col_name,
                "latency_ms": latency_ms,
                "count": count,
                "indexes": idx_rows,
                "sample_doc": doc or {},
                "error": None,
            }
        except Exception as exc:
            err_name = type(exc).__name__
    else:
        err_name = "ClientUnavailable"

    return {
        "live_mongo": False,
        "collection": col_name,
        "latency_ms": 0.0,
        "count": 0,
        "indexes": [],
        "sample_doc": {},
        "error": err_name,
    }


def fmt_age_label(raw_val) -> str:
    if raw_val is None or (isinstance(raw_val, float) and math.isnan(raw_val)):
        return "Unknown"
    try:
        return AGE_LABELS.get(int(raw_val), "Unknown")
    except (TypeError, ValueError):
        return "Unknown"


def fmt_gender_label(raw_val) -> str:
    if raw_val is None or (isinstance(raw_val, float) and math.isnan(raw_val)):
        return "Unknown"
    try:
        return GENDER_LABELS.get(int(raw_val), "Unknown")
    except (TypeError, ValueError):
        return "Unknown"


@st.cache_data(ttl=120, show_spinner=False)
def load_all_data() -> dict:
    """Load live data from MongoDB Atlas/Local; transparently fall back to Gold Parquet if offline."""
    cfg = get_config()
    metrics_dir: Path = cfg["abs_paths"]["metrics_dir"]
    gold_dir: Path = cfg["abs_paths"]["gold_dir"]
    mongo_cfg = cfg["mongodb"]
    mongo_uri, mongo_db = resolve_mongo_settings(mongo_cfg)

    is_cloud_atlas = ("mongodb+srv://" in mongo_uri) or ("127.0.0.1" not in mongo_uri and "localhost" not in mongo_uri)
    source_mode = "MongoDB Atlas (Cloud Live)" if is_cloud_atlas else "MongoDB 7.0 (Local Live)"
    mongo_counts: dict[str, int] = {}
    pipeline_runs: list[dict] = []
    scored_df = pd.DataFrame()
    merchants_df = pd.DataFrame()
    summary: dict = {}
    curves: dict = {}

    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=8000)
        client.admin.command("ping")
        db = client[mongo_db]
        for cname in mongo_cfg["collections"].values():
            mongo_counts[cname] = int(db[cname].count_documents({}))

        pipeline_runs = list(db[mongo_cfg["collections"]["pipeline_runs"]].find({}, {"_id": 0}))
        sum_doc = db[mongo_cfg["collections"]["model_metrics"]].find_one({"metric_key": "summary"}, {"_id": 0})
        cur_doc = db[mongo_cfg["collections"]["model_metrics"]].find_one({"metric_key": "curves"}, {"_id": 0})
        if sum_doc:
            summary = sum_doc
        if cur_doc:
            curves = cur_doc.get("curves", {})

        sp_cursor = db[mongo_cfg["collections"]["scored_pairs"]].find(
            {},
            {"_id": 0},
        ).batch_size(5000)
        scored_df = pd.DataFrame(list(sp_cursor))

        mk_cursor = db[mongo_cfg["collections"]["merchant_kpis"]].find({}, {"_id": 0}).batch_size(500)
        merchants_df = pd.DataFrame(list(mk_cursor))
        client.close()
    except Exception as exc:
        source_mode = f"Gold Parquet Fallback (MongoDB offline: {type(exc).__name__})"

    # Load fallback artifacts where needed
    if scored_df.empty:
        pq_path = gold_dir / "scored_test_pairs" / "scored_test_pairs.parquet"
        if pq_path.exists():
            scored_df = pd.read_parquet(pq_path)

    if not summary and (metrics_dir / "model_metrics_summary.json").exists():
        with (metrics_dir / "model_metrics_summary.json").open("r", encoding="utf-8") as f:
            summary = json.load(f)

    if not curves and (metrics_dir / "model_curves.json").exists():
        with (metrics_dir / "model_curves.json").open("r", encoding="utf-8") as f:
            curves = json.load(f)

    s1_audit = {}
    if (metrics_dir / "stage1_storage_audit.json").exists():
        with (metrics_dir / "stage1_storage_audit.json").open("r", encoding="utf-8") as f:
            s1_audit = json.load(f)

    dq_audit = {}
    if (metrics_dir / "data_quality_audit.json").exists():
        with (metrics_dir / "data_quality_audit.json").open("r", encoding="utf-8") as f:
            dq_audit = json.load(f)

    surrogate = {}
    if (metrics_dir / "whatif_surrogate.json").exists():
        with (metrics_dir / "whatif_surrogate.json").open("r", encoding="utf-8") as f:
            surrogate = json.load(f)

    dl_manifest = {}
    if (metrics_dir / "download_manifest.json").exists():
        with (metrics_dir / "download_manifest.json").open("r", encoding="utf-8") as f:
            dl_manifest = json.load(f)

    raw_samples = {}
    if (metrics_dir / "raw_data_samples.json").exists():
        with (metrics_dir / "raw_data_samples.json").open("r", encoding="utf-8") as f:
            raw_samples = json.load(f)

    funnel_df = pd.read_csv(metrics_dir / "monthly_funnel.csv") if (metrics_dir / "monthly_funnel.csv").exists() else pd.DataFrame()
    imp_df = pd.read_csv(metrics_dir / "feature_importances.csv") if (metrics_dir / "feature_importances.csv").exists() else pd.DataFrame()
    sil_df = pd.read_csv(metrics_dir / "cluster_silhouette.csv") if (metrics_dir / "cluster_silhouette.csv").exists() else pd.DataFrame()
    seg_df = pd.read_csv(metrics_dir / "segment_profiles.csv") if (metrics_dir / "segment_profiles.csv").exists() else pd.DataFrame()
    store_csv = pd.read_csv(metrics_dir / "within_store_metrics.csv") if (metrics_dir / "within_store_metrics.csv").exists() else pd.DataFrame()

    if merchants_df.empty and not store_csv.empty:
        merchants_df = store_csv.copy()

    return {
        "source_mode": source_mode,
        "mongo_counts": mongo_counts,
        "pipeline_runs": pipeline_runs,
        "scored_df": scored_df,
        "merchants_df": merchants_df,
        "summary": summary,
        "curves": curves,
        "s1_audit": s1_audit,
        "dq_audit": dq_audit,
        "surrogate": surrogate,
        "dl_manifest": dl_manifest,
        "raw_samples": raw_samples,
        "funnel_df": funnel_df,
        "imp_df": imp_df,
        "sil_df": sil_df,
        "seg_df": seg_df,
    }


def kpi_card(label: str, value: str, sub: str, accent: str = "") -> str:
    cls = f"kpi-card {accent}".strip()
    return f"""
    <div class="{cls}">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-sub">{sub}</div>
    </div>
    """


def mini_card(label: str, value: str) -> str:
    return f"""
    <div class="mini-card">
        <div class="mini-label">{label}</div>
        <div class="mini-value">{value}</div>
    </div>
    """


def main() -> None:
    data = load_all_data()
    scored_df: pd.DataFrame = data["scored_df"]
    merchants_df: pd.DataFrame = data["merchants_df"]
    summary: dict = data["summary"]
    curves: dict = data["curves"]

    if scored_df.empty or not summary:
        st.error("Pipeline outputs not found. Please run `scripts/run_all.ps1` first.")
        return

    # Header banner
    st.markdown(
        """
        <div class="banner">
            <div style="font-size:1.35rem;font-weight:800;">11.11 Tmall Repeat-Buyer Analytics Dashboard</div>
            <div style="font-size:0.86rem;opacity:0.9;">
                CCS4406 Big Data Analytics (UPM) &nbsp;|&nbsp; Medallion Parquet Lake + MongoDB 7.0 + Apache Spark 3.5 MLlib
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar — Live connection badge & true global filters
    with st.sidebar:
        st.markdown("### System Status")
        if data["source_mode"].startswith("MongoDB"):
            st.success(f"● {data['source_mode']}")
            for col, cnt in data["mongo_counts"].items():
                st.caption(f"• `{col}`: **{cnt:,}** docs")
        else:
            st.warning(data["source_mode"])

        st.divider()
        st.markdown("### Global Cohort Filter")
        seg_options = ["All Buyers"] + sorted(scored_df["segment_name"].dropna().unique().tolist())
        selected_seg = st.selectbox("K-Means Buyer Persona", seg_options, index=0)
        selected_model_label = st.selectbox("Ranking Model", list(MODEL_OPTIONS.keys()), index=0)
        active_model, prob_col = MODEL_OPTIONS[selected_model_label]

        # Ensure fallback safety if a column is missing
        if prob_col not in scored_df.columns:
            active_model, prob_col = "GBTClassifier", "gbt_prob"

        # Apply global cohort filter & active ranking model
        df_view = scored_df if selected_seg == "All Buyers" else scored_df[scored_df["segment_name"] == selected_seg].copy()
        df_view = df_view.sort_values(prob_col, ascending=False).reset_index(drop=True)
        df_view["active_decile"] = np.minimum((np.arange(len(df_view)) * 10) // max(len(df_view), 1) + 1, 10)

        st.divider()
        st.markdown("### Quick Stats")
        st.caption(f"Active Model: **{active_model}**")
        if selected_seg == "All Buyers":
            st.caption(f"Total Test Pairs: **{len(scored_df):,}**")
        else:
            st.caption(f"Filtered Pairs: **{len(df_view):,}** / {len(scored_df):,}")
        st.caption(f"Unique Buyers (View): **{df_view['user_id'].nunique():,}**")
        st.caption(f"Unique Merchants (View): **{df_view['merchant_id'].nunique():,}**")
        st.caption(f"Last Loaded: `{datetime.now().strftime('%H:%M:%S')}`")
        if st.button("Refresh Live Data"):
            st.cache_data.clear()
            st.rerun()

    filter_note = (
        f"Active filter: **{selected_seg}** ({len(df_view):,} pairs) · Model: **{active_model}**"
        if (selected_seg != "All Buyers" or active_model != "GBTClassifier")
        else ""
    )

    tabs = st.tabs([
        "1. Campaign & ROI Planner",
        "2. Customer Segments",
        "3. Merchant Drill-Down",
        "4. Model Performance",
        "5. Pair Lookup & What-If",
        "6. Pipeline & Governance",
    ])

    # ==================== TAB 1: EXECUTIVE OVERVIEW & ROI ====================
    with tabs[0]:
        if filter_note:
            st.caption(filter_note)
        c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4 = st.columns([1.25, 0.9, 0.9, 1.0])
        with c_ctrl1:
            capacity_pct = st.slider("Outreach Capacity (%)", 5, 50, 10, step=1)
        with c_ctrl2:
            contact_cost = st.number_input("Voucher Cost (RM)", min_value=0.1, max_value=50.0, value=2.0, step=0.5)
        with c_ctrl3:
            repeat_margin = st.number_input("Repeat Margin (RM)", min_value=1.0, max_value=500.0, value=35.0, step=1.0)
        with c_ctrl4:
            inc_attr_pct = st.slider(
                "Incremental Attribution (%)",
                10,
                100,
                50,
                step=5,
                help="Share of observed repeats assumed to be caused by outreach rather than organic return.",
            )

        n_total = len(df_view)
        total_pos = int(df_view["label"].sum())
        base_rate = total_pos / max(n_total, 1)
        k_sel = max(1, int(round(n_total * (capacity_pct / 100.0))))
        selected_df = df_view.head(k_sel)
        sel_pos = int(selected_df["label"].sum())
        sel_rate = sel_pos / max(k_sel, 1)
        lift = sel_rate / max(base_rate, 1e-12)
        capture_pct = sel_pos * 100.0 / max(total_pos, 1)
        rand_expected = k_sel * base_rate

        boot = summary.get("bootstrap_top10", {})
        is_gbt_full_top10 = (
            selected_seg == "All Buyers"
            and active_model == "GBTClassifier"
            and capacity_pct == 10
            and bool(boot)
        )
        ci_note = (
            f"95% CI: {boot['ci_95_low']:.2f}× – {boot['ci_95_high']:.2f}×"
            if is_gbt_full_top10
            else f"vs. {rand_expected:,.0f} random repeats"
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(kpi_card("Selected Repeat Rate", f"{sel_rate*100:.2f}%", f"{sel_pos:,} repeats in {k_sel:,} pairs", "accent"), unsafe_allow_html=True)
        k2.markdown(kpi_card("Baseline Repeat Rate", f"{base_rate*100:.2f}%", f"{total_pos:,} repeats in {n_total:,} pairs"), unsafe_allow_html=True)
        k3.markdown(kpi_card("Lift Over Random", f"{lift:.2f}×", ci_note, "teal"), unsafe_allow_html=True)
        k4.markdown(kpi_card("Repeats Captured", f"{capture_pct:.1f}%", f"{k_sel - sel_pos:,} non-repeats in list"), unsafe_allow_html=True)

        st.write("")
        # Build dynamic decile table for current cohort & model
        tmp = df_view[["active_decile", "label"]].rename(columns={"active_decile": "decile"})
        dec_df = (
            tmp.groupby("decile", as_index=False)
            .agg(pairs=("label", "count"), repeats=("label", "sum"))
        )
        dec_df["rate_pct"] = dec_df["repeats"] * 100.0 / dec_df["pairs"]
        dec_df["lift_x"] = (dec_df["rate_pct"] / 100.0) / max(base_rate, 1e-12)
        dec_df["est_cost_rm"] = dec_df["pairs"] * contact_cost
        dec_df["est_gross_margin_rm"] = dec_df["repeats"] * (inc_attr_pct / 100.0) * repeat_margin
        dec_df["est_net_rm"] = dec_df["est_gross_margin_rm"] - dec_df["est_cost_rm"]
        dec_df["cum_net_rm"] = dec_df["est_net_rm"].cumsum()
        dec_df["label_str"] = dec_df["decile"].apply(lambda d: f"D{d}")

        col_l, col_r = st.columns([1.2, 1.0])
        with col_l:
            full_deciles = capacity_pct // 10
            rem_pct = capacity_pct % 10
            bar_colors = []
            for d in dec_df["decile"]:
                if d <= full_deciles:
                    bar_colors.append(CRIMSON)
                elif rem_pct > 0 and d == full_deciles + 1:
                    bar_colors.append(AMBER)
                else:
                    bar_colors.append(SLATE)

            fig_dec = go.Figure()
            fig_dec.add_bar(
                x=dec_df["label_str"],
                y=dec_df["rate_pct"],
                marker_color=bar_colors,
                text=[f"{r:.1f}% ({lf:.2f}×)" for r, lf in zip(dec_df["rate_pct"], dec_df["lift_x"])],
                textposition="outside",
                name="Observed Repeat Rate",
            )
            fig_dec.add_hline(
                y=base_rate * 100.0,
                line_dash="dash",
                line_color=NAVY,
                annotation_text=f"Baseline {base_rate*100:.2f}%",
            )
            fig_dec.update_layout(
                title=dict(text=f"Observed Repeat Rate by {active_model} Decile", y=0.97, yanchor="top", font=dict(size=14)),
                xaxis_title="Score Decile (D1 = Highest Propensity)",
                yaxis_title="Repeat Rate (%)",
                height=405,
                margin=dict(l=30, r=20, t=54, b=40),
                plot_bgcolor="white",
                yaxis=dict(range=[0, max(dec_df["rate_pct"].max(), 1.0) * 1.25], gridcolor="#E5ECF2"),
            )
            st.plotly_chart(fig_dec, use_container_width=True)

        with col_r:
            fig_roi = go.Figure()
            fig_roi.add_bar(
                x=dec_df["label_str"],
                y=dec_df["est_net_rm"],
                marker_color=[TEAL if v >= 0 else CRIMSON for v in dec_df["est_net_rm"]],
                name="Decile Net (RM)",
            )
            fig_roi.add_trace(go.Scatter(
                x=dec_df["label_str"],
                y=dec_df["cum_net_rm"],
                mode="lines+markers",
                line=dict(color=NAVY, width=2.5),
                name="Cumulative Net (RM)",
            ))
            fig_roi.add_hline(y=0, line_color="#94A3B8", line_width=1)
            fig_roi.update_layout(
                title=dict(text="Scenario ROI & Break-Even (Planning Only)", y=0.97, yanchor="top", font=dict(size=14)),
                xaxis_title="Score Decile",
                yaxis_title="Estimated RM",
                height=405,
                margin=dict(l=30, r=20, t=86, b=40),
                plot_bgcolor="white",
                yaxis=dict(gridcolor="#E5ECF2"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            )
            st.plotly_chart(fig_roi, use_container_width=True)

        eff_margin = repeat_margin * (inc_attr_pct / 100.0)
        breakeven_obs_rate = (contact_cost / max(eff_margin, 1e-12)) * 100.0
        missed_pos = total_pos - sel_pos
        st.info(
            f"**Break-Even & Trade-Off Check:** At RM {contact_cost:.2f} cost, RM {repeat_margin:.2f} margin, and "
            f"**{inc_attr_pct}%** assumed incremental attribution (effective RM {eff_margin:.2f}/repeat), a decile requires "
            f"**≥ {breakeven_obs_rate:.2f}%** observed repeat rate to break even. "
            f"At **{capacity_pct}%** capacity: **{k_sel - sel_pos:,}** contacted pairs did not repeat; "
            f"**{missed_pos:,}** historical repeats fall outside the top {capacity_pct}%. "
            f"*Caveat: validate incremental lift via a randomized A/B holdout trial before scaling spend.*"
        )

        # Deduplication warning + model-aware CSV download
        uniq_buyers = int(selected_df["user_id"].nunique())
        col_dl1, col_dl2 = st.columns([2.2, 1.0])
        with col_dl1:
            st.caption(
                f"Selected top **{k_sel:,}** buyer–merchant pairs involve **{uniq_buyers:,}** unique buyers "
                f"({k_sel - uniq_buyers:,} buyers appear in >1 merchant's top list — deduplicate before platform-wide messaging)."
            )
        with col_dl2:
            exp_df = selected_df[["user_id", "merchant_id", prob_col, "active_decile", "segment_name"]].copy()
            exp_df = exp_df.rename(columns={prob_col: f"{active_model.lower()}_prob", "active_decile": "decile"})
            csv_bytes = exp_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Export Top Target List (CSV)",
                data=csv_bytes,
                file_name=f"tmall_{active_model.lower()}_top_{capacity_pct}pct.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # ==================== TAB 2: CUSTOMER SEGMENTS ====================
    with tabs[1]:
        st.subheader("Unsupervised Buyer Personas (Spark MLlib K-Means)")
        sil_df: pd.DataFrame = data["sil_df"]
        seg_df: pd.DataFrame = data["seg_df"]

        if not sil_df.empty and not seg_df.empty:
            c1, c2 = st.columns([1.0, 1.3])
            with c1:
                fig_sil = px.line(
                    sil_df, x="k", y="silhouette", markers=True,
                    title="Validation Silhouette Score (K = 2 to 6)",
                )
                fig_sil.update_traces(line=dict(color=NAVY, width=2.8), marker=dict(size=9, color=CRIMSON))
                fig_sil.update_layout(plot_bgcolor="white", yaxis=dict(gridcolor="#E5ECF2"), height=350, title_font_size=14)
                st.plotly_chart(fig_sil, use_container_width=True)
                st.caption(
                    f"Statistical max Silhouette: **K={summary.get('kmeans_stat_optimal_k', 2)}**. "
                    f"Selected for actionable CRM personas: **K={summary.get('kmeans_business_selected_k', 4)}**."
                )

            with c2:
                fig_seg = px.bar(
                    seg_df,
                    x="segment_name",
                    y="repeat_rate_pct",
                    color="segment_name",
                    color_discrete_sequence=[SLATE, TEAL, "#1D5B79", CRIMSON],
                    text="repeat_rate_pct",
                    title="6-Month Repeat Rate by Buyer Persona",
                )
                fig_seg.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                fig_seg.update_layout(
                    showlegend=False,
                    plot_bgcolor="white",
                    height=350,
                    title_font_size=14,
                    yaxis=dict(title="Repeat Rate (%)", range=[0, seg_df["repeat_rate_pct"].max() * 1.25], gridcolor="#E5ECF2"),
                    xaxis_title="Buyer Persona",
                )
                st.plotly_chart(fig_seg, use_container_width=True)

            st.markdown("#### Persona Behavioral Profiles & Recommended Playbooks")
            playbooks = {
                "Casual Browsers": "Low-touch automated reminder or brand-story email only; avoid high-cost vouchers.",
                "Focused Buyers": "Strong buy-to-event ratio — offer targeted replenishment nudge on bought category.",
                "Active Explorers": "High saves/store discovery — personalize bundle recommendations to convert wishlists.",
                "Power Shoppers": "Highest loyalty & activity — VIP early-access perks and cross-store coordinated caps.",
            }
            seg_display = seg_df.copy()
            seg_display["Recommended Action"] = seg_display["segment_name"].map(playbooks).fillna("Tailor by test outcome.")
            st.dataframe(seg_display, use_container_width=True, hide_index=True)

        # Demographic repeat-rate breakdown (responds to global cohort filter)
        if "age_range_clean" in df_view.columns and "gender_clean" in df_view.columns:
            st.write("")
            st.markdown("#### Demographic Repeat-Rate Breakdown (`user_info_format1.csv`)")
            if selected_seg != "All Buyers":
                st.caption(f"Filtered to persona: **{selected_seg}** ({len(df_view):,} pairs)")
            d1, d2 = st.columns([1.3, 1.0])
            with d1:
                age_tmp = df_view[["age_range_clean", "label"]].copy()
                age_tmp["age_group"] = age_tmp["age_range_clean"].apply(fmt_age_label)
                age_grp = (
                    age_tmp.groupby("age_group", as_index=False)
                    .agg(pairs=("label", "count"), repeats=("label", "sum"))
                )
                age_grp["repeat_rate_pct"] = age_grp["repeats"] * 100.0 / age_grp["pairs"]
                age_grp["order"] = age_grp["age_group"].apply(lambda g: AGE_ORDER.index(g) if g in AGE_ORDER else 99)
                age_grp = age_grp.sort_values("order")
                fig_age = px.bar(
                    age_grp,
                    x="age_group",
                    y="repeat_rate_pct",
                    text="repeat_rate_pct",
                    hover_data={"pairs": ":,", "repeats": ":,", "order": False},
                    title="Repeat Rate by Age Group",
                    color_discrete_sequence=[NAVY],
                )
                fig_age.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                fig_age.update_layout(
                    height=320,
                    title_font_size=14,
                    margin=dict(l=30, r=15, t=48, b=35),
                    plot_bgcolor="white",
                    xaxis_title="Age Group",
                    yaxis=dict(title="Repeat Rate (%)", range=[0, max(age_grp["repeat_rate_pct"].max(), 1.0) * 1.28], gridcolor="#E5ECF2"),
                )
                st.plotly_chart(fig_age, use_container_width=True)

            with d2:
                gen_tmp = df_view[["gender_clean", "label"]].copy()
                gen_tmp["gender_label"] = gen_tmp["gender_clean"].apply(fmt_gender_label)
                gen_grp = (
                    gen_tmp.groupby("gender_label", as_index=False)
                    .agg(pairs=("label", "count"), repeats=("label", "sum"))
                )
                gen_grp["repeat_rate_pct"] = gen_grp["repeats"] * 100.0 / gen_grp["pairs"]
                gen_grp["order"] = gen_grp["gender_label"].apply(lambda g: GENDER_ORDER.index(g) if g in GENDER_ORDER else 99)
                gen_grp = gen_grp.sort_values("order")
                fig_gen = px.bar(
                    gen_grp,
                    x="gender_label",
                    y="repeat_rate_pct",
                    text="repeat_rate_pct",
                    hover_data={"pairs": ":,", "repeats": ":,", "order": False},
                    title="Repeat Rate by Gender",
                    color="gender_label",
                    color_discrete_map={"Female": CRIMSON, "Male": TEAL, "Unknown": SLATE},
                )
                fig_gen.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                fig_gen.update_layout(
                    showlegend=False,
                    height=320,
                    title_font_size=14,
                    margin=dict(l=30, r=15, t=48, b=35),
                    plot_bgcolor="white",
                    xaxis_title="Gender",
                    yaxis=dict(title="Repeat Rate (%)", range=[0, max(gen_grp["repeat_rate_pct"].max(), 1.0) * 1.28], gridcolor="#E5ECF2"),
                )
                st.plotly_chart(fig_gen, use_container_width=True)

            abl = summary.get("demographic_ablation", {})
            if abl:
                st.caption(
                    f"Demographics show modest variation across buckets — consistent with Tab 4's formal ablation "
                    f"(Test AP Δ = **{abl['test_ap_delta']:+.5f}**, Test AUC Δ = **{abl['test_auc_delta']:+.5f}**)."
                )

    # ==================== TAB 3: MERCHANT DRILL-DOWN ====================
    with tabs[2]:
        st.subheader("Merchant-Level Performance & Within-Store Quota Lift")
        if filter_note:
            st.caption(filter_note)
        ws = summary.get("within_store_summary", {})
        if ws:
            w1, w2, w3, w4 = st.columns(4)
            w1.markdown(kpi_card("Eligible Stores (≥50 pairs)", f"{ws['eligible_merchants']:,}", f"{ws['eligible_test_pairs']:,} test pairs"), unsafe_allow_html=True)
            w2.markdown(kpi_card("Within-Store Top-10% Rate", f"{ws['combined_top10_rate_pct']:.2f}%", f"{ws['combined_found_repeats']:,} / {ws['combined_quota_pairs']:,} pairs", "accent"), unsafe_allow_html=True)
            w3.markdown(kpi_card("Random Expected", f"{ws['expected_random_repeats']:.1f}", "Sum of store quotas × store rate"), unsafe_allow_html=True)
            w4.markdown(kpi_card("Within-Store Lift", f"{ws['within_store_lift_x']:.2f}×", "Removes global store-size bias", "teal"), unsafe_allow_html=True)

        st.write("")
        if not merchants_df.empty:
            elig_col = (
                merchants_df["eligible_50plus"].fillna(False).astype(bool)
                if "eligible_50plus" in merchants_df.columns
                else pd.Series([True] * len(merchants_df), index=merchants_df.index)
            )
            merchants_df["test_pairs"] = merchants_df["test_pairs"].fillna(0).astype(int) if "test_pairs" in merchants_df.columns else 0
            elig_merchants = merchants_df[elig_col].copy().sort_values("test_pairs", ascending=False)

            # Portfolio scatter overview + Top-10 lift leaderboard
            if not elig_merchants.empty and "within_store_lift_x" in elig_merchants.columns:
                sc_df = elig_merchants.copy()
                if "outreach_tier" not in sc_df.columns:
                    sc_df["outreach_tier"] = "Eligible"
                ov1, ov2 = st.columns([1.22, 1.08])
                with ov1:
                    fig_ms = px.scatter(
                        sc_df,
                        x="test_pairs",
                        y="within_store_lift_x",
                        color="outreach_tier",
                        hover_data=["merchant_id", "baseline_rate_pct", "top10_rate_pct", "test_pairs"],
                        log_x=True,
                        color_discrete_map={
                            "Tier 1 (High Lift)": TEAL,
                            "Tier 2 (Moderate Lift)": AMBER,
                            "Tier 3 (Low Volume / Monitor)": SLATE,
                        },
                        title="Eligible Stores: Volume vs. Within-Store Lift",
                    )
                    fig_ms.add_hline(y=1.0, line_dash="dash", line_color=NAVY, annotation_text="Random (1.0×)")
                    fig_ms.update_layout(
                        height=330,
                        title=dict(text="Eligible Stores: Volume vs. Within-Store Lift", y=0.97, yanchor="top", font=dict(size=14)),
                        margin=dict(l=30, r=15, t=76, b=35),
                        plot_bgcolor="white",
                        xaxis_title="Test Pairs (Log Scale)",
                        yaxis_title="Within-Store Lift (×)",
                        yaxis=dict(gridcolor="#E5ECF2"),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
                    )
                    st.plotly_chart(fig_ms, use_container_width=True)

                with ov2:
                    st.markdown("#### Top 10 Eligible Stores by Lift")
                    lb_cols = ["merchant_id", "test_pairs", "baseline_rate_pct", "top10_rate_pct", "within_store_lift_x"]
                    lb_df = sc_df.sort_values("within_store_lift_x", ascending=False)[[c for c in lb_cols if c in sc_df.columns]].head(10).copy()
                    for rcol in ["baseline_rate_pct", "top10_rate_pct", "within_store_lift_x"]:
                        if rcol in lb_df.columns:
                            lb_df[rcol] = lb_df[rcol].astype(float).round(2)
                    lb_df = lb_df.rename(columns={
                        "merchant_id": "Merchant",
                        "test_pairs": "Pairs",
                        "baseline_rate_pct": "Base %",
                        "top10_rate_pct": "Top10 %",
                        "within_store_lift_x": "Lift (×)",
                    })
                    st.dataframe(lb_df, use_container_width=True, hide_index=True, height=280)

            st.divider()
            only_elig = st.checkbox("Show only eligible merchants (≥50 test pairs)", value=True)
            pool = elig_merchants if only_elig else merchants_df.sort_values("test_pairs", ascending=False)
            mid_list = pool["merchant_id"].astype(int).tolist()

            selected_mid = st.selectbox(f"Select Merchant ID ({len(mid_list):,} available)", mid_list, index=0)
            mrow = pool[pool["merchant_id"] == selected_mid].iloc[0]

            mc1, mc2 = st.columns([1.15, 1.0])
            with mc1:
                st.markdown(f"#### Merchant `{selected_mid}` Summary")
                m_metrics = {
                    "Test Pairs": int(mrow.get("test_pairs", 0)),
                    "Baseline Repeat Rate (%)": float(mrow.get("baseline_rate_pct", 0)),
                    "Top-10% Quota": int(mrow.get("quota_top10", 0)),
                    "Top-10% Repeat Rate (%)": float(mrow.get("top10_rate_pct", 0)),
                    "Within-Store Lift (×)": float(mrow.get("within_store_lift_x", 0)),
                    "Outreach Tier": str(mrow.get("outreach_tier", "N/A")),
                }
                st.json(m_metrics)

            with mc2:
                # Embedded monthly_traffic array straight from MongoDB document!
                mt = mrow.get("monthly_traffic", None)
                if isinstance(mt, list) and len(mt) > 0:
                    mt_df = pd.DataFrame(mt).sort_values("month")
                    fig_mt = px.bar(
                        mt_df, x="month", y=["clicks", "favs", "buys"],
                        barmode="stack", title=f"Merchant {selected_mid} Monthly Traffic (MongoDB)",
                    )
                    fig_mt.update_layout(
                        height=300,
                        title_font_size=14,
                        margin=dict(l=30, r=15, t=48, b=35),
                        plot_bgcolor="white",
                        yaxis=dict(gridcolor="#E5ECF2"),
                    )
                    st.plotly_chart(fig_mt, use_container_width=True)
                else:
                    st.caption("Monthly traffic array available when connected to live MongoDB `merchant_kpis`.")

            store_buyers_all = df_view[df_view["merchant_id"] == selected_mid].sort_values(prob_col, ascending=False)
            sb_hdr1, sb_hdr2 = st.columns([2.2, 1.0])
            with sb_hdr1:
                st.markdown(f"#### Top Ranked New Buyers for Merchant `{selected_mid}` ({len(store_buyers_all):,} pairs in view)")
            with sb_hdr2:
                if not store_buyers_all.empty:
                    m_exp = store_buyers_all[["user_id", "merchant_id", prob_col, "active_decile", "segment_name", "label"]].copy()
                    m_exp = m_exp.rename(columns={prob_col: f"{active_model.lower()}_prob", "active_decile": "decile"})
                    st.download_button(
                        f"Export Merchant {selected_mid} Targets (CSV)",
                        data=m_exp.to_csv(index=False).encode("utf-8"),
                        file_name=f"merchant_{selected_mid}_{active_model.lower()}_targets.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )

            if store_buyers_all.empty:
                st.info(f"No test pairs for Merchant `{selected_mid}` in persona `{selected_seg}`. Switch Global Cohort Filter to `All Buyers` to inspect all buyers.")
            else:
                cols_show = ["user_id", prob_col, "active_decile", "segment_name", "um_total_events", "um_clicks", "um_favs", "um_buys", "label"]
                st.dataframe(
                    store_buyers_all[cols_show].head(25),
                    use_container_width=True,
                    hide_index=True,
                )

    # ==================== TAB 4: MODEL PERFORMANCE ====================
    with tabs[3]:
        st.subheader("Spark MLlib Model Comparison, Ablation & Feature Importance")
        models_tbl = pd.DataFrame(summary["models"])
        display_cols = ["model", "val_ap", "test_ap", "test_auc", "test_brier", "precision", "recall", "f1", "accuracy", "majority_baseline_accuracy", "fit_seconds"]
        st.dataframe(models_tbl[[c for c in display_cols if c in models_tbl.columns]], use_container_width=True, hide_index=True)

        # Demographic ablation callout
        abl = summary.get("demographic_ablation", {})
        if abl:
            st.info(
                f"**Demographic Ablation (`user_info_format1.csv`):** Including cleaned age/gender + missingness flag changed "
                f"Validation AP by **{abl['val_ap_delta']:+.5f}**, Test AP by **{abl['test_ap_delta']:+.5f}**, "
                f"and Test ROC-AUC by **{abl['test_auc_delta']:+.5f}**."
            )

        if curves:
            cc1, cc2 = st.columns(2)
            pal = {"LogisticRegression": SLATE, "RandomForestClassifier": TEAL, "GBTClassifier": CRIMSON}
            with cc1:
                fig_pr = go.Figure()
                for mname, d in curves.items():
                    fig_pr.add_trace(go.Scatter(x=d["pr"]["recall"], y=d["pr"]["precision"], name=mname, line=dict(color=pal.get(mname, NAVY), width=2.3)))
                fig_pr.add_hline(y=float(scored_df["label"].mean()), line_dash="dash", line_color="#94A3B8")
                fig_pr.update_layout(
                    title="Precision–Recall Curve",
                    xaxis_title="Recall",
                    yaxis_title="Precision",
                    height=360,
                    plot_bgcolor="white",
                    yaxis=dict(range=[0, 0.55], gridcolor="#E5ECF2"),
                )
                st.plotly_chart(fig_pr, use_container_width=True)
            with cc2:
                fig_roc = go.Figure()
                for mname, d in curves.items():
                    fig_roc.add_trace(go.Scatter(x=d["roc"]["fpr"], y=d["roc"]["tpr"], name=mname, line=dict(color=pal.get(mname, NAVY), width=2.3)))
                fig_roc.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="Random", line=dict(dash="dash", color="#94A3B8")))
                fig_roc.update_layout(
                    title="ROC Curve",
                    xaxis_title="False Positive Rate",
                    yaxis_title="True Positive Rate",
                    height=360,
                    plot_bgcolor="white",
                    yaxis=dict(gridcolor="#E5ECF2"),
                )
                st.plotly_chart(fig_roc, use_container_width=True)

        st.markdown(f"#### Interactive Decision Threshold Explorer ({active_model} · {selected_seg})")
        if filter_note:
            st.caption(filter_note)
        matched_models = [m for m in summary["models"] if m["model"] == active_model]
        model_info = matched_models[0] if matched_models else summary["models"][0]
        default_thr = float(model_info.get("threshold", 0.09))
        thr = st.slider(
            f"Probability Classification Threshold ({active_model})",
            0.02,
            0.40,
            min(max(default_thr, 0.02), 0.40),
            step=0.005,
            key=f"thr_{active_model}",
        )
        preds = (df_view[prob_col] >= thr).astype(int)
        y = df_view["label"].astype(int)
        tp = int(((preds == 1) & (y == 1)).sum())
        fp = int(((preds == 1) & (y == 0)).sum())
        fn = int(((preds == 0) & (y == 1)).sum())
        tn = int(((preds == 0) & (y == 0)).sum())
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        f1 = 2 * prec * rec / max(prec + rec, 1e-12)
        acc = (tp + tn) / max(len(y), 1)
        maj_acc = max(float(y.mean()), 1.0 - float(y.mean()))
        t1, t2, t3, t4, t5 = st.columns(5)
        t1.metric("Flagged Pairs", f"{tp + fp:,}")
        t2.metric("Precision", f"{prec*100:.2f}%")
        t3.metric("Recall", f"{rec*100:.2f}%")
        t4.metric("F1 Score", f"{f1:.4f}")
        t5.metric("Accuracy", f"{acc*100:.2f}%", f"vs {maj_acc*100:.2f}% majority")
        st.caption(f"Confusion Matrix ({len(y):,} pairs) -> TP: **{tp:,}** | FP: **{fp:,}** | FN: **{fn:,}** | TN: **{tn:,}**")

        imp_df: pd.DataFrame = data["imp_df"]
        if not imp_df.empty:
            fig_imp = px.bar(
                imp_df.head(15).iloc[::-1],
                x="importance",
                y="feature",
                color="category",
                orientation="h",
                title="Top 15 Spark MLlib GBT Feature Importances",
                color_discrete_map={"Buyer": NAVY, "Merchant": TEAL, "Buyer-Merchant Pair": CRIMSON, "Affinity Ratio": AMBER, "Demographic": "#6D597A"},
            )
            fig_imp.update_layout(height=440, plot_bgcolor="white", xaxis=dict(gridcolor="#E5ECF2"))
            st.plotly_chart(fig_imp, use_container_width=True)

    # ==================== TAB 5: SINGLE-PAIR LOOKUP & WHAT-IF ====================
    with tabs[4]:
        st.subheader("Single Buyer–Merchant Lookup & Interactive What-If Simulator")
        st.caption(
            "Stored scores come directly from **Spark MLlib** in MongoDB (`scored_pairs`). "
            "Custom searches execute live indexed queries against **both** `user_profiles` (212,062 buyers) and `scored_pairs` (52,063 test pairs)."
        )
        if filter_note:
            st.caption(filter_note)

        lookup_mode = st.radio("Lookup Mode", ["Browse by Score Decile", "Search Custom user_id / merchant_id"], horizontal=True)
        user_profile_doc = None
        if lookup_mode == "Browse by Score Decile":
            bd1, bd2 = st.columns([1.0, 2.2])
            with bd1:
                dec_labels = {
                    1: "D1 (Highest)", 2: "D2", 3: "D3", 4: "D4", 5: "D5 (Median)",
                    6: "D6", 7: "D7", 8: "D8", 9: "D9", 10: "D10 (Lowest)",
                }
                chosen_dec = st.selectbox("Score Decile", list(range(1, 11)), index=0, format_func=lambda d: dec_labels[d])
            dec_pool = df_view[df_view["active_decile"] == chosen_dec].head(50).reset_index(drop=True)
            if dec_pool.empty:
                dec_pool = df_view.head(50).reset_index(drop=True)
            with bd2:
                pair_labels = [
                    f"Buyer {int(r.user_id)} × Store {int(r.merchant_id)} ({active_model}: {getattr(r, prob_col)*100:.1f}%)"
                    for r in dec_pool.itertuples(index=False)
                ]
                chosen_idx = st.selectbox("Pick a representative pair", range(len(dec_pool)), format_func=lambda i: pair_labels[i])
            base_row = dec_pool.iloc[chosen_idx]
        else:
            cs1, cs2 = st.columns(2)
            with cs1:
                q_uid = st.number_input("Buyer user_id (any of 212,062 labeled buyers)", min_value=1, value=int(df_view.iloc[0]["user_id"]), step=1)
            with cs2:
                q_mid = st.number_input("Merchant merchant_id (0 = any store)", min_value=0, value=int(df_view.iloc[0]["merchant_id"]), step=1)

            lres = live_mongo_lookup(int(q_uid), int(q_mid), scored_df)
            if lres["live_mongo"]:
                st.success(f"● Live MongoDB Indexed Query completed in **{lres['latency_ms']:.1f} ms**")
            else:
                st.warning(f"MongoDB live query unavailable ({lres['error']}); searched in-memory Parquet fallback in {lres['latency_ms']:.1f} ms.")

            user_profile_doc = lres["user_profile"]
            if user_profile_doc:
                st.markdown(f"#### MongoDB `user_profiles` Document — Buyer `{int(q_uid)}` (All 212,062 Buyers)")
                u_c1, u_c2, u_c3, u_c4, u_c5 = st.columns(5)
                u_c1.markdown(mini_card("Persona", str(user_profile_doc.get("segment_name", "N/A"))), unsafe_allow_html=True)
                u_c2.markdown(mini_card("Age / Gender", f"{fmt_age_label(user_profile_doc.get('age_range_raw'))} / {fmt_gender_label(user_profile_doc.get('gender_raw'))}"), unsafe_allow_html=True)
                u_c3.markdown(mini_card("Lifetime Events", f"{int(user_profile_doc.get('u_total_events', 0)):,}"), unsafe_allow_html=True)
                u_c4.markdown(mini_card("Lifetime Buys", f"{int(user_profile_doc.get('u_buys', 0)):,}"), unsafe_allow_html=True)
                u_c5.markdown(mini_card("Active Days / Stores", f"{int(user_profile_doc.get('u_active_days', 0))}d / {int(user_profile_doc.get('u_distinct_merchants', 0))}"), unsafe_allow_html=True)

            if lres["pairs"]:
                base_row = pd.Series(lres["pairs"][0])
                st.caption(
                    f"Matched held-out test pair in `scored_pairs`: Buyer `{int(base_row['user_id'])}` × Merchant `{int(base_row['merchant_id'])}` "
                    f"({len(lres['pairs'])} pair(s) returned)."
                )
            else:
                if user_profile_doc:
                    st.info(
                        f"Buyer `{int(q_uid)}` exists in MongoDB `user_profiles` (assigned to the **train/validation split** under our "
                        f"buyer-disjoint 60/20/20 design). Showing top held-out test pair below for the What-If simulator."
                    )
                else:
                    st.warning(
                        f"No record found for user_id={int(q_uid)}"
                        + (f", merchant_id={int(q_mid)}" if int(q_mid) > 0 else "")
                        + ". Showing top-ranked test pair below instead."
                    )
                base_row = df_view.iloc[0]

        st.write("")
        col_a, col_b = st.columns([1.0, 1.2])
        with col_a:
            st.markdown("#### Stored Spark MLlib Profile")
            stored_active_prob = float(base_row[prob_col])
            dec_display = int(base_row["active_decile"]) if "active_decile" in base_row.index else int(base_row["decile"])
            st.metric(
                f"Spark MLlib {active_model} Score",
                f"{stored_active_prob*100:.2f}%",
                f"Decile D{dec_display} · {base_row['segment_name']}",
            )
            st.write(f"**Pair:** Buyer `{int(base_row['user_id'])}` × Merchant `{int(base_row['merchant_id'])}`")
            st.write(f"**Historical 6-Month Outcome:** `{'REPEAT (1)' if int(base_row['label']) == 1 else 'NO REPEAT (0)'}`")
            st.write(
                f"**GBT:** `{float(base_row['gbt_prob'])*100:.2f}%` | "
                f"**LR:** `{float(base_row['lr_prob'])*100:.2f}%` | "
                f"**RF:** `{float(base_row['rf_prob'])*100:.2f}%`"
            )
            st.json({
                "um_clicks": int(base_row["um_clicks"]),
                "um_carts": int(base_row["um_carts"]),
                "um_buys": int(base_row["um_buys"]),
                "um_favs": int(base_row["um_favs"]),
                "um_distinct_items": int(base_row["um_distinct_items"]),
                "um_active_days": int(base_row["um_active_days"]),
                "um_has_prior_touch": int(base_row["um_has_prior_touch"]),
                "um_recency_days": int(base_row["um_recency_days"]),
            })

        with col_b:
            st.markdown("#### What-If Behavioral Sensitivity Simulator")
            d_clicks = st.slider("Additional Clicks (+)", -10, 50, 0)
            d_favs = st.slider("Additional Favourites / Saves (+)", 0, 10, 0)
            d_carts = st.slider("Additional Add-to-Cart (+)", 0, 5, 0)
            d_items = st.slider("Additional Distinct Items Viewed (+)", 0, 20, 0)

            sur = data["surrogate"]
            if sur:
                def score_surr(row_dict: dict) -> float:
                    vals = np.array([max(float(row_dict.get(f, 0.0)), 0.0) for f in sur["features"]], dtype=np.float64)
                    z = (np.log1p(vals) - np.array(sur["scaler_mean"])) / np.array(sur["scaler_scale"])
                    logit = float(np.dot(z, np.array(sur["coef"])) + float(sur["intercept"]))
                    return 1.0 / (1.0 + np.exp(-logit))

                rd_base = base_row.to_dict()
                rd_mod = dict(rd_base)
                rd_mod["um_clicks"] = max(0, rd_base["um_clicks"] + d_clicks)
                rd_mod["um_favs"] = max(0, rd_base["um_favs"] + d_favs)
                rd_mod["um_carts"] = max(0, rd_base["um_carts"] + d_carts)
                rd_mod["um_distinct_items"] = max(1, rd_base["um_distinct_items"] + d_items)
                rd_mod["u_total_events"] = max(1, rd_base["u_total_events"] + d_clicks + d_favs + d_carts)

                p_b = score_surr(rd_base)
                p_m = score_surr(rd_mod)
                delta = p_m - p_b
                delta_pp = delta * 100.0
                anchored_prob = float(np.clip(stored_active_prob + delta, 0.0, 1.0))

                st.metric(
                    f"Simulated {active_model} Score (Anchored)",
                    f"{anchored_prob*100:.2f}%",
                    f"{delta_pp:+.2f} pp surrogate Δ",
                )
                st.caption(
                    f"Calibrated logistic surrogate moved from **{p_b*100:.2f}%** → **{p_m*100:.2f}%** ({delta_pp:+.2f} pp); "
                    f"delta anchored onto stored Spark MLlib **{active_model}** score ({stored_active_prob*100:.2f}%). "
                    f"Sensitivity illustrates directional correlation, **not** causal marketing impact."
                )

    # ==================== TAB 6: PIPELINE & GOVERNANCE ====================
    with tabs[5]:
        st.subheader("End-to-End Pipeline Audit, Visual Data Lineage & Live MongoDB Inspector")
        s1 = data["s1_audit"]
        dq = data["dq_audit"]
        dl_manifest: dict = data["dl_manifest"]
        raw_samples: dict = data["raw_samples"]

        if s1:
            sc = s1["storage_comparison"]
            p1, p2, p3, p4 = st.columns(4)
            p1.markdown(kpi_card("Raw CSV Size", f"{sc['raw_user_log_csv_mb']:,.1f} MiB", f"{s1['row_counts']['user_log_raw']:,} raw rows"), unsafe_allow_html=True)
            p2.markdown(kpi_card("Bronze Parquet", f"{sc['bronze_user_log_parquet_mb']:,.1f} MiB", f"{sc['compression_ratio_x']}× compression ({sc['space_saving_pct']:.1f}% saved)", "teal"), unsafe_allow_html=True)
            p3.markdown(kpi_card("Retained Silver Rows", f"{dq['user_log_audit']['retained_row_count']:,}", f"{dq['user_log_audit']['late_events_post_1111_excluded']} late events excluded"), unsafe_allow_html=True)
            p4.markdown(kpi_card("Gold Feature Matrix", f"{dq['gold_features']['row_count']:,} × {dq['gold_features']['feature_count']}", "0 nulls / NaNs verified", "accent"), unsafe_allow_html=True)

        # 5-Stage Visual Data Lineage Stepper
        total_mongo_docs = sum(data["mongo_counts"].values()) if data["mongo_counts"] else 266123
        st.markdown(
            f"""
            <div class="lineage-grid">
                <div class="lineage-step">
                    <div class="lineage-tag">Stage 0 · Source</div>
                    <div class="lineage-title">Raw Kaggle CSV</div>
                    <div class="lineage-meta">54.93M log rows<br>1,821.7 MiB · SHA-256</div>
                </div>
                <div class="lineage-arrow">➜</div>
                <div class="lineage-step teal">
                    <div class="lineage-tag">Stage 1 · Lake</div>
                    <div class="lineage-title">Bronze Parquet</div>
                    <div class="lineage-meta">month=5..11 Snappy<br>475.0 MiB (3.84×)</div>
                </div>
                <div class="lineage-arrow">➜</div>
                <div class="lineage-step amber">
                    <div class="lineage-tag">Stage 2A · ETL</div>
                    <div class="lineage-title">Silver &amp; Gold</div>
                    <div class="lineage-meta">-46 late clicks<br>260,864 × 36 (0 null)</div>
                </div>
                <div class="lineage-arrow">➜</div>
                <div class="lineage-step crimson">
                    <div class="lineage-tag">Stage 2B · ML</div>
                    <div class="lineage-title">Spark MLlib</div>
                    <div class="lineage-meta">LR / RF / GBT + K-Means<br>Buyer-disjoint 60/20/20</div>
                </div>
                <div class="lineage-arrow">➜</div>
                <div class="lineage-step teal">
                    <div class="lineage-tag">Stage 3 · Serving</div>
                    <div class="lineage-title">MongoDB Atlas</div>
                    <div class="lineage-meta">5 indexed collections<br>{total_mongo_docs:,} live docs</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Interactive 4-Step Visual Data Explorer
        st.markdown("#### Interactive Visual Data Explorer (Before → Processing → After → Live MongoDB)")
        explorer_step = st.radio(
            "Inspect Pipeline Stage",
            [
                "① Raw Data (Before)",
                "② Cleansing & 36-Feature ETL",
                "③ Processed Gold & Scored Data (After)",
                "④ Live MongoDB NoSQL Inspector",
            ],
            horizontal=True,
            label_visibility="collapsed",
        )

        if explorer_step == "① Raw Data (Before)":
            r1, r2 = st.columns([1.0, 1.3])
            with r1:
                if s1:
                    sc = s1["storage_comparison"]
                    fig_comp = go.Figure(
                        go.Bar(
                            x=[sc["raw_user_log_csv_mb"], sc["bronze_user_log_parquet_mb"]],
                            y=["Raw CSV", "Bronze Parquet"],
                            orientation="h",
                            marker_color=[SLATE, TEAL],
                            text=[f"{sc['raw_user_log_csv_mb']:,.1f} MiB", f"{sc['bronze_user_log_parquet_mb']:,.1f} MiB ({sc['compression_ratio_x']}× smaller)"],
                            textposition="outside",
                        )
                    )
                    fig_comp.update_layout(
                        height=210,
                        title=dict(text="Storage Compression: CSV vs. Snappy Parquet", y=0.95, yanchor="top", font=dict(size=13)),
                        margin=dict(l=20, r=30, t=42, b=28),
                        plot_bgcolor="white",
                        xaxis=dict(title="Size (MiB)", range=[0, sc["raw_user_log_csv_mb"] * 1.28], gridcolor="#E5ECF2"),
                    )
                    st.plotly_chart(fig_comp, use_container_width=True)
                if dl_manifest:
                    st.caption(
                        f"**Provenance SHA-256:** `{dl_manifest.get('archive_sha256', '')[:24]}...`  \n"
                        f"**Source:** `{dl_manifest.get('kaggle_slug', 'siddikaatiya/tmall-tianchi4')}` "
                        f"({dl_manifest.get('archive_size_bytes', 0)/1048576:,.1f} MiB ZIP)"
                    )
            with r2:
                st.markdown("**Extracted Raw Files Inventory**")
                if dl_manifest and "extracted_files" in dl_manifest:
                    inv_rows = []
                    for ef in dl_manifest["extracted_files"]:
                        fname = ef["file"]
                        role = "Excluded (Unlabeled Blind Test)" if fname == "test_format1.csv" else "Used in Pipeline"
                        inv_rows.append({
                            "File": fname,
                            "Rows": f"{ef['row_count_excl_header']:,}",
                            "Size (MiB)": f"{ef['size_mb']:,.2f}",
                            "Role": role,
                        })
                    st.dataframe(pd.DataFrame(inv_rows), use_container_width=True, hide_index=True)

            if raw_samples:
                sample_choice = st.selectbox(
                    "Preview Real Anonymized Raw Sample Rows",
                    ["user_log_format1.csv (10 rows)", "user_info_format1.csv (10 rows)", "train_format1.csv (10 rows)"],
                )
                if sample_choice.startswith("user_log"):
                    st.dataframe(pd.DataFrame(raw_samples.get("user_log_sample", [])), use_container_width=True, hide_index=True)
                    st.caption("Notice raw quirks: `action_type` encoded `0=Click, 1=Cart, 2=Buy, 3=Fav`, string `MMDD` timestamps (`1111` = Nov 11), and missing `brand_id` (`None`).")
                elif sample_choice.startswith("user_info"):
                    st.dataframe(pd.DataFrame(raw_samples.get("user_info_sample", [])), use_container_width=True, hide_index=True)
                    st.caption("Notice raw demographic gaps: `age_range` uses `0` and `null` for unknown; `gender` uses `2` and `null` for unknown — cleaned explicitly in Silver ETL.")
                else:
                    st.dataframe(pd.DataFrame(raw_samples.get("train_sample", [])), use_container_width=True, hide_index=True)
                    st.caption("Ground-truth labels: `label = 1` means the new buyer repurchased from the same merchant within 6 months after Double 11 (`6.12%` overall).")
            else:
                st.info("Sample preview file `outputs/metrics/raw_data_samples.json` not found.")

        elif explorer_step == "② Cleansing & 36-Feature ETL":
            c_left, c_right = st.columns([1.22, 1.0])
            with c_left:
                st.markdown("**Data Quality & Automated Cleansing Audit**")
                if dq:
                    ul = dq["user_log_audit"]
                    ui = dq["user_info_audit"]
                    gf = dq["gold_features"]
                    audit_rows = [
                        {"Check": "Post-Nov-11 Leakage", "Raw Finding": f"{ul['late_events_post_1111_excluded']} clicks on 12 Nov", "Action Taken": "Strictly excluded before aggregation"},
                        {"Check": "Missing brand_id", "Raw Finding": f"{ul['null_counts_by_column'].get('brand_id', 0):,} nulls", "Action Taken": "Retained; flagged + distinct known-brand count"},
                        {"Check": "Exact Duplicate Logs", "Raw Finding": f"{ul['exact_duplicate_rows_retained']:,} ({ul['exact_duplicate_pct']}%)", "Action Taken": "Quantified & retained (no sub-day timestamps)"},
                        {"Check": "Invalid action_type", "Raw Finding": f"{ul['invalid_action_type_rows']} rows", "Action Taken": "Filtered strictly to {0,1,2,3}"},
                        {"Check": "user_info Missingness", "Raw Finding": f"Age null:{ui['age_null']:,}/0:{ui['age_zero_unknown']:,} | Gen null:{ui['gender_null']:,}/2:{ui['gender_two_unknown']:,}", "Action Taken": f"Cleaned + OHE + flag ({ui['labeled_pair_demographic_coverage_pct']}% coverage)"},
                        {"Check": "Gold Matrix Integrity", "Raw Finding": f"{gf['row_count']:,} × {gf['feature_count']} features", "Action Taken": f"Verified {gf['total_null_or_nan_values']} nulls / NaNs"},
                    ]
                    st.dataframe(pd.DataFrame(audit_rows), use_container_width=True, hide_index=True)
            with c_right:
                imp_df: pd.DataFrame = data["imp_df"]
                if not imp_df.empty:
                    cat_cnt = imp_df.groupby("category", as_index=False).size().rename(columns={"size": "count"}).sort_values("count", ascending=True)
                    fig_cat = px.bar(
                        cat_cnt,
                        x="count",
                        y="category",
                        orientation="h",
                        text="count",
                        color="category",
                        color_discrete_map={"Buyer": NAVY, "Merchant": TEAL, "Buyer-Merchant Pair": CRIMSON, "Affinity Ratio": AMBER, "Demographic": "#6D597A"},
                        title="36 Engineered Features by Group",
                    )
                    fig_cat.update_traces(textposition="outside")
                    fig_cat.update_layout(
                        showlegend=False,
                        height=250,
                        title_font_size=13,
                        margin=dict(l=15, r=30, t=42, b=28),
                        plot_bgcolor="white",
                        xaxis=dict(title="Feature Count", range=[0, cat_cnt["count"].max() * 1.28], gridcolor="#E5ECF2"),
                        yaxis_title="",
                    )
                    st.plotly_chart(fig_cat, use_container_width=True)

            imp_df = data["imp_df"]
            if not imp_df.empty:
                st.markdown("**Complete 36-Feature Catalog & Spark MLlib GBT Importance**")
                st.dataframe(imp_df[["feature", "category", "importance"]], use_container_width=True, hide_index=True, height=235)

        elif explorer_step == "③ Processed Gold & Scored Data (After)":
            st.success(
                "**Before → After Transformation:** `7` messy event columns (`54,925,330` rows) → "
                "`36` leak-free engineered features (`260,864` buyer–merchant pairs, `0` nulls/NaNs) → "
                "`3` Spark MLlib probabilities (`GBT`, `LR`, `RF`) + `K-Means` buyer persona."
            )
            after_view = st.radio(
                "View Processed Layer",
                ["Gold 36-Feature Matrix Sample (10 rows)", "Final Scored Test Pairs — Live MongoDB (Top 15)"],
                horizontal=True,
            )
            if after_view.startswith("Gold"):
                g_rows = raw_samples.get("gold_sample", []) if raw_samples else []
                if g_rows:
                    st.dataframe(pd.DataFrame(g_rows), use_container_width=True, hide_index=True)
                    st.caption("Sample pulled directly from `data/lake/gold/pair_features` (includes explicit `um_has_prior_touch` indicator to avoid recency sentinel bias).")
                else:
                    st.info("Gold sample rows unavailable.")
            else:
                show_cols = [
                    "user_id", "merchant_id", "label", "gbt_prob", "lr_prob", "rf_prob",
                    "decile", "segment_name", "um_total_events", "um_buys", "um_favs",
                    "um_has_prior_touch", "age_range_clean", "gender_clean",
                ]
                present_cols = [c for c in show_cols if c in scored_df.columns]
                st.dataframe(scored_df.sort_values("gbt_prob", ascending=False)[present_cols].head(15), use_container_width=True, hide_index=True)
                st.caption("Served directly from MongoDB `scored_pairs` (52,063 held-out buyer-disjoint test pairs).")

        else:
            st.caption("Live query sent straight to MongoDB Atlas/Local using `count_documents()`, `list_indexes()`, and `find_one()` — proving structured NoSQL modeling (no GridFS blobs).")
            col_options = ["merchant_kpis", "scored_pairs", "user_profiles", "model_metrics", "pipeline_runs"]
            sel_col = st.selectbox("Select MongoDB Collection to Inspect Live", col_options, index=0)
            ires = live_mongo_inspect_collection(sel_col)
            if ires["live_mongo"]:
                st.success(f"● Live MongoDB Atlas Inspection (`{ires['collection']}`): **{ires['count']:,}** docs · **{ires['latency_ms']:.1f} ms**")
                mi1, mi2 = st.columns([0.95, 1.35])
                with mi1:
                    st.markdown("**Active Indexes (`list_indexes()`)**")
                    st.dataframe(pd.DataFrame(ires["indexes"]), use_container_width=True, hide_index=True)
                    if sel_col == "merchant_kpis":
                        st.caption("Embeds a 7-month `monthly_traffic[]` array directly inside each merchant document for single-query drill-downs.")
                    elif sel_col == "scored_pairs":
                        st.caption("4 custom compound/unique indexes power instant Tab 1 ranking, Tab 3 store lookup, and Tab 5 custom search.")
                with mi2:
                    st.markdown("**Live Sample Document (JSON)**")
                    st.json(ires["sample_doc"])
            else:
                st.warning(f"Live MongoDB inspection unavailable ({ires['error']}). Verify connection in the sidebar.")

        st.divider()

        # Platform-wide monthly behavioral funnel (from monthly_funnel.csv)
        funnel_df: pd.DataFrame = data["funnel_df"]
        if not funnel_df.empty:
            fn = funnel_df.copy().sort_values("month")
            fn["month_label"] = fn["month"].map(MONTH_LABELS).fillna(fn["month"].astype(str))
            fig_fun = px.bar(
                fn,
                x="month_label",
                y=["clicks", "favs", "buys", "carts"],
                barmode="stack",
                color_discrete_map={"clicks": SLATE, "favs": AMBER, "buys": CRIMSON, "carts": TEAL},
                title="Platform-Wide Monthly Behavioral Funnel (54.93M Retained Events)",
            )
            fig_fun.update_layout(
                height=340,
                title=dict(text="Platform-Wide Monthly Behavioral Funnel (54.93M Retained Events)", y=0.97, yanchor="top", font=dict(size=14)),
                margin=dict(l=30, r=20, t=76, b=35),
                plot_bgcolor="white",
                xaxis_title="Month (2015)",
                yaxis_title="Events",
                yaxis=dict(gridcolor="#E5ECF2"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
            )
            st.plotly_chart(fig_fun, use_container_width=True)

        if s1:
            st.write("")
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                st.markdown("#### Bronze Parquet Monthly Partitions")
                part_df = pd.DataFrame(s1["bronze_partitions"]).rename(
                    columns={"month": "Month", "partition_dir": "Partition", "row_count": "Rows", "size_bytes": "Size (Bytes)", "size_mb": "Size (MiB)"}
                )
                st.dataframe(part_df, use_container_width=True, hide_index=True)
            with col_p2:
                st.markdown("#### Pipeline Execution Timings")
                if data["pipeline_runs"]:
                    run_rows = [{"Stage": r.get("stage"), "Elapsed (s)": r.get("elapsed_seconds"), "Executed (UTC)": str(r.get("executed_at_utc", ""))[:19]} for r in data["pipeline_runs"]]
                    st.dataframe(pd.DataFrame(run_rows), use_container_width=True, hide_index=True)
                else:
                    st.caption("Connect live MongoDB to inspect `pipeline_runs` collection.")

        st.markdown("#### Data Governance, Privacy & De-Identification Compliance (PDPA-Aligned)")
        st.markdown(
            "- **Pseudonymization:** All `user_id`, `merchant_id`, `item_id`, `cat_id`, and `brand_id` fields are anonymized integer tokens; no names, IC numbers, emails, or addresses exist.\n"
            "- **Temporal Leakage Prevention:** 46 post-cutoff events (12 November) were strictly filtered out in Silver ETL before feature aggregation.\n"
            "- **Buyer-Disjoint Evaluation:** Strict 60/20/20 split by `user_id` ensures zero buyer profile leakage across train, validation, and test cohorts.\n"
            "- **Source Provenance:** Kaggle IJCAI-15 archive verified by SHA-256 checksum recorded in `outputs/metrics/download_manifest.json`."
        )


if __name__ == "__main__":
    main()
