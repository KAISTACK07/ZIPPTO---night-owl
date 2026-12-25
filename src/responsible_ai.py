"""Read only the published summary columns. No model or customer data at runtime."""
from pathlib import Path

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st


REPORT = Path(__file__).resolve().parents[1] / "reports" / "night_repeat"
FEATURES = {
    "night_orders": "Night order count",
    "night_recency_days": "Days since last night order",
    "night_aov": "Average night basket (₹)",
    "day_orders": "Day order count",
}
MODELS = {"prior_rate": "Historical rate", "frequency": "Night count only", "full": "Four features"}
SHIFT_LIMIT = 0.20
GAP_LIMIT = 0.05
FILES = {
    "metrics": "split model eligible returning observed_rate predicted_rate roc_auc average_precision brier",
    "linear_shap": "feature mean_abs_shap_log_odds coefficient_per_sd",
    "group_audit": "dimension group eligible observed predicted gap gap_se brier roc_auc",
    "feature_shift": "feature training_mean test_mean shift_sd",
    "calibration": "band customers predicted observed",
    "brier_difference_ci": "lower upper",
}


def load_reports():
    data = {}
    for name, fields in FILES.items():
        frame = pd.read_csv(REPORT / f"{name}.csv", usecols=fields.split())
        if frame.empty:
            raise ValueError("Missing summary")
        data[name] = frame
    metrics = data["metrics"]
    final = metrics.loc[metrics.split == "test"].set_index("model", verify_integrity=True)
    data["test"] = final.loc[list(MODELS)]
    count = final.loc["full", "eligible"]
    if (count <= 0 or not final.eligible.eq(count).all() or final.returning.nunique() != 1
            or data["calibration"].customers.sum() != count):
        raise ValueError("Inconsistent cohort")
    for name in ("linear_shap", "feature_shift"):
        if data[name].feature.duplicated().any() or set(data[name].feature) != set(FEATURES):
            raise ValueError("Unknown feature set")
    groups = data["group_audit"]
    if (groups.duplicated(["dimension", "group"]).any()
            or not groups.eligible.ge(100).all()
            or (groups.groupby("dimension").eligible.sum() > count).any()
            or not groups[["observed", "predicted", "brier"]].apply(lambda s: s.between(0, 1)).all().all()
            or not np.isfinite(groups.gap_se).all() or (groups.gap_se < 0).any()
            or not np.allclose(groups.gap, groups.predicted - groups.observed)):
        raise ValueError("Invalid group coverage")
    allowed = {"City": {"Bengaluru", "Hyderabad", "Gurugram", "Mumbai"},
               "Night activity": {"1 order", "2 orders", "3+ orders"}}
    if any(row.group not in allowed.get(row.dimension, ()) for row in groups.itertuples()):
        raise ValueError("Unrecognized group")
    return data


def model_evidence(data):
    full = data["test"].loc["full"]
    top = data["linear_shap"].nlargest(1, "mean_abs_shap_log_odds").iloc[0]
    groups = data["group_audit"]
    largest = groups.loc[groups.gap.abs().idxmax()]
    return {
        "Model reliability and responsible use": (
            f"{full.returning:,.0f} of {full.eligible:,.0f} prior night customers returned in the following "
            f"14 days ({full.observed_rate:.2%}). The four-feature model scored {full.roc_auc:.4f} ROC AUC "
            "against a 0.5000 chance reference. Use cohort rates for planning. Do not rank individuals for offers.",
            "reports/night_repeat/metrics.csv · final fortnight"),
        "SHAP feature influence": (
            f"{FEATURES[top.feature]} had the largest average absolute contribution "
            f"({top.mean_abs_shap_log_odds:.4f} log odds). SHAP describes this model's scores. "
            "It cannot establish what causes returns or who will respond to an offer.",
            "reports/night_repeat/linear_shap.csv"),
        "Fairness and subgroup errors": (
            f"The largest absolute mean error was for {largest.group} ({largest.dimension}). "
            f"Predicted minus observed return rate was {100*largest.gap:+.2f} percentage points. "
            "Compare uncertainty intervals in Responsible AI. "
            "These operational comparisons cannot establish demographic fairness. Individual targeting is unsupported.",
            "reports/night_repeat/group_audit.csv"),
    }


def render_review(data, chart):
    final = data["test"]
    full = final.loc["full"]
    st.subheader("Can we predict who will return?")
    st.warning("Research only · Do not use these scores to target customers. "
               "The model ranks returners about as well as chance. Use cohort rates for planning.")
    st.caption("Night repeat v1.0 · Customers with a settled night order from 26 Oct to 8 Nov 2026. "
               "A return is another night order from 9 to 22 Nov, IST.")
    a, b, c, d = st.columns(4)
    a.metric("Eligible customers", f"{full.eligible:,.0f}")
    b.metric("Returned in 14 days", f"{full.observed_rate:.2%}")
    c.metric("Mean prediction", f"{full.predicted_rate:.2%}")
    d.metric("Ranking · ROC AUC", f"{full.roc_auc:.4f}", help="0.5 is chance. 1.0 ranks every returner ahead of every non-returner.")

    left, right = st.columns([1, 1.1], gap="large")
    with left:
        st.markdown("#### Reliability")
        table = final[["roc_auc", "average_precision", "brier"]].rename(index=MODELS)
        table.columns = ["ROC AUC", "Avg precision", "Brier"]
        st.dataframe(table.rename_axis("Method").style.format("{:.6f}"), width="stretch")
        ci = data["brier_difference_ci"].iloc[0]
        st.caption("Higher AUC and average precision indicate better ranking. Lower Brier scores mean smaller probability errors.")
        st.write(f"The full model's Brier score differs from the count model by "
                 f"{full.brier - final.loc['frequency', 'brier']:+.6f}. The paired 95% interval "
                 f"runs from {ci.lower:+.6f} to {ci.upper:+.6f}. "
                 + ("It includes zero." if ci.lower <= 0 <= ci.upper else "It excludes zero."))
        if len(data["calibration"]) == 1:
            band = data["calibration"].iloc[0].band
            st.info(f"All predictions fell in one probability band {band}. "
                    "The average can look accurate even when individual rankings are unreliable.")
    with right:
        st.markdown("#### What influenced the score?")
        shap = data["linear_shap"].sort_values("mean_abs_shap_log_odds")
        fig = go.Figure(go.Bar(x=shap.mean_abs_shap_log_odds, y=shap.feature.map(FEATURES),
                               orientation="h", marker_color="#08747A", texttemplate="%{x:.4f}",
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>Mean |SHAP| %{x:.5f}<extra></extra>"))
        fig.update_xaxes(title="Mean absolute SHAP value · log odds", range=[0, max(.001, fig.data[0].x[-1]*1.4)])
        chart(fig, 230)
        feature = st.selectbox("Explain a feature", shap.feature.tolist()[::-1], format_func=FEATURES.get)
        coef = shap.set_index("feature").loc[feature, "coefficient_per_sd"]
        st.write(f"With other inputs held constant, a one standard deviation increase in "
                 f"{FEATURES[feature].lower()} changes predicted log odds by {coef:+.4f}. "
                 "The bars show average magnitude. Neither measure establishes causation.")

    st.markdown("#### Does prediction error vary across groups?")
    dimension = st.radio("Compare groups by", ["City", "Night activity"], horizontal=True)
    groups = data["group_audit"]
    g = groups.loc[groups.dimension == dimension].copy()
    st.caption("City uses the most recent settled night order before the cutoff. Activity counts prior night orders in 14 days. "
               "Groups below 100 customers are omitted. These comparisons cannot establish demographic fairness.")
    if g.empty:
        st.info("No groups meet the reporting minimum.")
    else:
        g["gap_pp"] = 100*g.gap
        largest = g.loc[g.gap.abs().idxmax()]
        st.write(f"**{largest.group}** has the largest absolute gap in this view. "
                 f"The model predicted {largest.predicted:.2%} and {largest.observed:.2%} returned "
                 f"({largest.gap_pp:+.2f} percentage points).")
        fig = go.Figure(go.Scatter(x=g.gap_pp, y=g.group, mode="markers", marker=dict(size=11, color="#08747A"),
                                   error_x=dict(type="data", array=196*g.gap_se, thickness=2),
                                   hovertemplate="%{y} · %{x:+.2f} pp<extra></extra>"))
        fig.add_vline(x=0, line_dash="dot", line_color="#64748B")
        fig.update_xaxes(title="Predicted minus observed return rate · percentage points")
        chart(fig, 225)
        st.caption("Positive gaps indicate overprediction. Bars show approximate 95% intervals for each mean error, "
                   "conditional on this model and fortnight. Comparisons are exploratory and unadjusted for multiple testing.")
        table = g.set_index("group")[["eligible", "observed", "predicted", "gap_pp", "roc_auc", "brier"]]
        table.columns = ["Customers", "Returned", "Predicted", "Gap (pp)", "ROC AUC", "Brier"]
        st.dataframe(table.rename_axis(dimension).style.format(
            {"Customers": "{:,}", "Returned": "{:.2%}", "Predicted": "{:.2%}", "Gap (pp)": "{:+.2f}",
             "ROC AUC": "{:.4f}", "Brier": "{:.6f}"}, na_rep="Unavailable"), width="stretch")

    with st.expander("Model card · monitoring, privacy and human review"):
        st.markdown("**Offline monitoring**")
        shift = data["feature_shift"].set_index("feature").rename(index=FEATURES)
        shift.columns = ["Training mean", "Final mean", "Shift (training SD)"]
        st.dataframe(shift.rename_axis("Feature").style.format("{:.4f}", na_rep="Unavailable"), width="stretch")
        st.caption("Compare the final fortnight with the two training snapshots. Mean shifts can miss distribution changes. "
                   "These proposed review thresholds are internal checks. They cannot certify fairness.")
        signals = [
            ("Largest absolute mean shift", data["feature_shift"].shift_sd.abs().max(), SHIFT_LIMIT, " SD"),
            ("Largest absolute group gap", groups.gap.abs().max()*100, GAP_LIMIT*100, " pp"),
            ("Brier score versus historical benchmark", full.brier, final.loc["prior_rate", "brier"], ""),
        ]
        for label, value, limit, unit in signals:
            flag = "Review" if pd.isna(value) or value >= limit else "Below threshold"
            precision = 3 if unit else 6
            st.write(f"**{flag}** · {label} · {value:.{precision}f}{unit} "
                     f"against {limit:.{precision}f}{unit}")
        st.write("Before any use beyond research, analytics and business owners should review fresh time windows, "
                 "subgroup errors and privacy risks. Require a randomized impact study before targeting promotions.")
        st.write("Only aggregate evaluation reports feed this panel. Customer identifiers and individual scores stay out "
                 "of the dashboard. Ask Night Owl uses local evidence. Optional online mode sends the question and "
                 "topic names for selection. Never enter personal information.")
        st.caption("Source · reports/night_repeat · Offline evaluation during the free-delivery experiment. "
                   "New customers and different pricing policies were outside the evaluation.")
