"""Offline repeat-order evaluation. Only aggregated measurements leave memory."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import LAUNCH_AT, ROOT

FEATURES = ["night_orders", "night_recency_days", "day_orders", "night_aov"]
WINDOW = pd.Timedelta(days=14)


def snapshot(orders, cutoff):
    """Restrict eligibility to prior night buyers. Use only settled history."""
    history = orders.loc[orders.created_at_ist.between(cutoff-WINDOW, cutoff, inclusive="left")]
    history = history.loc[history.created_at_ist + pd.to_timedelta(history.delivered_minutes, unit="m") < cutoff]
    night = history.loc[history.is_night]
    x = night.groupby("customer_id").agg(
        night_orders=("order_id", "nunique"), last=("created_at_ist", "max"),
        night_aov=("gmv", "mean"))
    x["night_recency_days"] = (cutoff-x.pop("last")) / pd.Timedelta(days=1)
    x["day_orders"] = history.loc[~history.is_night].groupby("customer_id").order_id.nunique().reindex(x.index, fill_value=0)
    future = orders.loc[orders.is_night & orders.created_at_ist.between(cutoff, cutoff+WINDOW, inclusive="left")]
    y = pd.Series(x.index.isin(future.customer_id).astype(int), index=x.index)
    return x[FEATURES], y


def explain(model, train, test):
    """Exact interventional linear SHAP in log odds, training background."""
    scale, classifier = model.steps[0][1], model.steps[1][1]
    center = scale.transform(train).mean(axis=0)
    weights = classifier.coef_[0]
    base = classifier.intercept_[0] + center @ weights
    phi = (scale.transform(test) - center) * weights
    np.testing.assert_allclose(base + phi.sum(axis=1), model.decision_function(test), atol=1e-10)
    return pd.DataFrame({"feature": train.columns, "mean_abs_shap_log_odds": np.abs(phi).mean(axis=0),
                         "coefficient_per_sd": weights}).sort_values("mean_abs_shap_log_odds", ascending=False)


def evaluate(orders):
    launch = pd.Timestamp(LAUNCH_AT)
    if orders.created_at_ist.max().normalize() + pd.Timedelta(days=1) < launch + 4*WINDOW:
        raise ValueError("Incomplete final outcome window")
    cutoffs = [launch + i*WINDOW for i in (1, 2, 3)]
    blocks = [snapshot(orders, c) for c in cutoffs]
    rows = []
    for i, split in [(1, "validation"), (2, "test")]:
        train = pd.concat([x for x, _ in blocks[:i]])
        target = pd.concat([y for _, y in blocks[:i]])
        x, y = blocks[i]
        scores = {"prior_rate": np.full(len(x), target.mean())}
        for name, columns in [("frequency", ["night_orders"]), ("full", FEATURES)]:
            model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
            model.fit(train[columns], target)
            scores[name] = model.predict_proba(x[columns])[:, 1]
            if split == "test" and name == "full":
                importance = explain(model, train, x)
        for name, p in scores.items():
            rows.append(dict(split=split, cutoff_ist=cutoffs[i].isoformat(), model=name,
                             training_rows=len(train), eligible=len(y), returning=int(y.sum()),
                             observed_rate=y.mean(), predicted_rate=p.mean(), roc_auc=roc_auc_score(y,p),
                             average_precision=average_precision_score(y,p), brier=brier_score_loss(y,p)))
    # Paired holdout comparison, one row per eligible customer.
    rng = np.random.default_rng(42)
    delta = (scores["full"]-y.to_numpy())**2 - (scores["frequency"]-y.to_numpy())**2
    ci = np.quantile([rng.choice(delta, len(delta)).mean() for _ in range(2000)], [.025,.975])
    bins = pd.cut(scores["full"], np.linspace(0,1,11), include_lowest=True)
    calibration = pd.DataFrame({"band":bins, "predicted":scores["full"], "actual":y.to_numpy()})
    calibration = calibration.groupby("band", observed=True).agg(customers=("actual","size"),
        predicted=("predicted","mean"), observed=("actual","mean")).reset_index()
    return pd.DataFrame(rows), importance, calibration, ci


def main():
    path = ROOT / "outputs"
    data = pd.read_csv(path/"cleaned_orders.csv", usecols=["customer_id","created_at_ist","order_id",
                                                          "is_night","gmv","delivered_minutes"])
    data["created_at_ist"] = pd.to_datetime(data.created_at_ist, utc=True).dt.tz_convert("Asia/Kolkata")
    metrics, importance, calibration, ci = evaluate(data)
    print(metrics.to_string(index=False), importance, calibration, ci, sep="\n")
    dest = ROOT / "reports" / "night_repeat"
    dest.mkdir(exist_ok=True)
    for name, frame in [("metrics",metrics), ("linear_shap",importance), ("calibration",calibration)]:
        frame.to_csv(dest / f"{name}.csv", index=False)
    pd.DataFrame([dict(lower=ci[0], upper=ci[1])]).to_csv(dest/"brier_difference_ci.csv",index=False)


if __name__ == "__main__":
    main()
