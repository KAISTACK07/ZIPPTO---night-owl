# Zippto Night Owl | Midnight delivery economics

**[Open the live dashboard](https://zippto-night-owl-kaistack07.streamlit.app/)** · Public access · No API key required

The Overview includes a pilot KPI explorer with city, store, ISO week, local hour band and experiment group. Each published slice has its own distinct-buyer and repeat-buyer counts. Select All to cover the full period for a dimension. The figures use delivered orders after launch, gross GMV before refunds and contribution after allocated night costs. Slices below 20 buyers are omitted. The Experiment tab includes customer-level conversion inference and ratio-linearized AOV inference with 95% intervals and two-sided p-values. The pipeline generates these aggregate tables from local inputs.

**Should Zippto expand midnight delivery?** The first eight weeks brought 29,343 night orders and a ₹6.32 lakh contribution loss. Bengaluru was closest to break-even, needing 361 more orders at the observed city economics. Free delivery increased night orders per assigned customer by 14.855% while reducing day and night variable contribution by ₹7.47 per assigned customer.

**Recommendation** — Keep the pilot focused on existing stores. Test Bengaluru first and hold off on a wider fee waiver.

[Business answers and SQL](reports/business_answers.md) · [Methods](docs/methodology.md) · [Experiment results](outputs/experiment_summary.json) · [Model card](reports/night_repeat/MODEL_CARD.md)

## Final submission report

**[Complete Round 2 report (PDF)](reports/Zippto_Night_Owl_Final_Report.pdf)** — executive report, one-page CFO decision memo and indexed SQL appendix in one document with navigable PDF bookmarks.

- [Executive report (PDF)](reports/Zippto_Night_Owl_Executive_Report.pdf)
- [CFO decision memo (PDF)](reports/Zippto_Night_Owl_CFO_Memo.pdf)
- [Indexed SQL evidence (PDF)](reports/Zippto_Night_Owl_SQL_Evidence.pdf) · [Text version and exact queries](reports/sql_evidence.md)
- [All 12 SQL queries](sql/answers.sql) · [SQL–Pandas reconciliation (12/12 PASS)](outputs/sql_pandas_reconciliation.csv)
- [SQL index creation](run_pipeline.py#L43) · [AI usage and validation log](docs/ai_usage_log.md)

All financial comparisons in the executive report use the post-launch window unless explicitly labeled otherwise. Daytime contribution per delivered order is ₹97.17 since launch (₹97.33 across all 16 weeks). Reports use the validated analytical snapshot `83faf25`; this documentation commit does not alter the underlying calculations.

## Run the dashboard from a clean checkout

Use Python 3.12 in a fresh environment. The repository includes the aggregate results. No private datasets, trained models or API keys are needed for the demo.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### Two-minute walkthrough

1. **Overview** — Check the eight-week contribution loss and the gap between revenue and cost per night order.
2. **Free delivery experiment** — Compare the order lift with the change in contribution across 42,000 randomized customers.
3. **City & store economics** — Select Bengaluru and compare its 3.6% volume gap with Hyderabad’s 105.0%.
4. **Scenario explorer** — Select All cities and raise volume by 25%. The loss falls to about ₹2.74 lakh. Now increase basket value by 5% and reduce rider and fixed costs by 10% each. The hypothetical result moves to +₹3.32 lakh. Reset the controls to return to observed results.
5. **Ask Night Owl** — Select “Can we trust the model?” and open **Responsible AI** to see why the model is unsuitable for individual offers.

### Deployment and validation

On [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), select `KAISTACK07/ZIPPTO---night-owl`, branch `main`, entry point `app.py` and Python 3.12. Leave secrets empty for the free public demo. Keep the reviewed CSV and JSON files under `outputs/` and the six evaluation tables under `reports/night_repeat/`.

Run the public checks with `python -m pytest -q --ignore=tests/test_dataset_regression.py`. The supplied-data regression requires the private inputs. The optional model tests require scikit-learn.

To regenerate results locally with authorized source files under `data/`, run `python run_pipeline.py`, then `python -m pytest -q`. Review aggregate changes before publishing. Keep private inputs, customer-level exports and SQLite files local.

## Dashboard

The dashboard separates observed operating economics, randomized experiment estimates, descriptive city and store comparisons, and hypothetical scenarios. City and weekly filters affect their own views. Sidebar downloads always contain complete approved aggregate tables. The interactive simulator and the separate 108-row scenario grid illustrate assumptions without forecasting demand.

### Phase 7 — Ask Night Owl

Expand **Ask Night Owl** above the dashboard tabs. Try “Why is Hyderabad losing money?” or “Explain my current scenario”. Answers cite the dashboard aggregates. Each question stands alone. The last five answers stay in session memory until cleared or the session ends. Historical scenario answers retain their original slider settings.

Free mode matches keywords on the app server. For a private deployment with trusted users only, set both `NIGHT_OWL_ENABLE_OPENAI=1` and `OPENAI_API_KEY` on the server before launch. The default model is `gpt-4.1-mini`, configurable with `OPENAI_MODEL`. Enable the OpenAI toggle for the session. Each submitted question in online mode sends the question and topic names to the Responses API with storage disabled. Avoid sensitive text. API usage may incur charges. Keep the key server-side.

The model selects supported topics using a constrained JSON schema. Python builds the answer and citations from local aggregates. The assistant has no access to SQL execution or individual scores. If the service fails, the panel labels the local fallback. Topic selection can misinterpret questions, so check the displayed topic and source. For hypothetical changes, set the sliders in Scenario explorer first.

### Phase 7B — Responsible AI

Open **Responsible AI** for the held-out model comparison, calibration, linear SHAP explanations, subgroup error intervals and offline monitoring. Ask Night Owl supports questions about model reliability, fairness and SHAP. These views use aggregate files in `reports/night_repeat/` and run without scikit-learn or API credentials. See the [model card](reports/night_repeat/MODEL_CARD.md) for intended use, review criteria and regeneration instructions.

## Definitions

Night is 00:00 inclusive through 04:00 exclusive in Asia/Kolkata. Launch is 2026-09-28 00:00 IST. Revenue is `0.22 * (GMV - discount) + delivery_fee`. Contribution is revenue minus hour-specific rider cost, packaging, and fixed night-store cost. Refund events remain separately keyed and are used in refund-adjusted GMV and refund rates; the supplied contribution formula is kept separate from refund-adjusted GMV.

Cleaning normalizes source timestamps and city aliases before event deduplication. Duplicate event IDs must agree on canonical transaction attributes or the pipeline raises. Experiment inference uses assigned customers as the unit and includes zero-order customers.

## Structure

`src/` contains cleaning, finance, experiment, retention, metrics, database, and validation modules. `sql/` contains reproducible SQLite views and question queries. `tests/` contains unit and dataset regression checks. `docs/` records definitions, quality decisions, and AI use. Reviewed aggregate outputs under `outputs/` are published; customer-level exports, the cleaning audit, and SQLite remain local and ignored.

## Status and limitations

Cleaning reconciliation, all-12-question SQL/Pandas parity, experiment robustness, retention cohorts/features, store-night financial outputs, and an aggregate Streamlit/Plotly dashboard are implemented. The pipeline writes a pre-treatment balance summary and Love plot, matched-window novelty sensitivity table/plot, CUPED comparison, assignment integrity, city heterogeneity, fixed-cost reconciliation, city/store break-even gaps, and independent-input financial scenarios. Pipeline parity fails fast. Run tests and pipeline using the commands above. An optional offline repeat-order evaluation is described below. The app has no model-serving or GenAI dependency.

### Interactive profitability simulator

Open **Scenario explorer** to select the entire operation or a single city and adjust night order volume, AOV, rider cost per order and fixed operating costs using independent percentage changes. Reset restores the observed inputs. The simulator provides an observed/scenario comparison, contribution waterfall, required break-even volume, one-lever break-even thresholds, a volume/AOV sensitivity heatmap and city comparisons at the same settings. The original saved grid remains available below it.

The simulator loads only `outputs/night_scenario_baseline.csv` (city-level totals produced by the pipeline). It can run with reviewed aggregate outputs and no raw data. AOV scales gross GMV, discounts, refund amounts and goods revenue per order proportionally; delivery fees and packaging per order are held constant. Net GMV is refund-adjusted gross GMV. Refunds remain separate from the supplied contribution definition. Volume changes keep the city mix and per-order economics unchanged at the selected inputs. The tool is hypothetical and assumes no demand or price elasticity.

### Optional repeat-order evaluation

After running the pipeline with private inputs, install the extra dependency with `python -m pip install -r requirements-ml.txt` and run `python -m src.night_repeat`. Run `python -m pytest -q` with this dependency installed to include the model tests. The [evaluation report](reports/night_repeat/README.md) compares two logistic models with the historical return rate. The final ranking performance was near chance. The dashboard uses no customer scores.
