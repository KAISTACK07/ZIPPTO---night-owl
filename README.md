# Zippto Night Owl — analytical foundation

This repository develops a reproducible analytical foundation for Zippto's 00:00–04:00 IST quick-commerce operation and randomized free-delivery experiment. The source dataset guide and original business questions are preserved at `data/README.md` and `data/questions.md`; original input files remain unchanged and are excluded from Git.

## Run

Install dependencies with `python -m pip install -r requirements.txt`, then run `python run_pipeline.py`. Run validation with `python -m pytest -q`. Inputs are expected under `data/`. Generated artifacts are written to `outputs/`; the mandatory answer report is `reports/business_answers.md`.

## Dashboard

After generating the pipeline outputs, launch the aggregate dashboard from the repository root with `python -m streamlit run app.py`. It reads aggregate CSV and JSON files from `outputs/` and does not load the customer-level exports or SQLite database. The dashboard separates observed operating economics, randomized experiment estimates, descriptive city/store comparisons, and hypothetical financial sensitivity scenarios. City and weekly filters affect their displayed views; downloads are restricted to an explicit allowlist of aggregate files and are not changed by page filters. The scenario explorer slices the saved 108-row sensitivity grid and does not calculate forecasts.

### Phase 7 — Ask Night Owl

Expand **Ask Night Owl** above the dashboard tabs. Try “Why is Hyderabad losing money?” or “Explain my current scenario”. Answers cite the dashboard aggregates. Each question stands alone. The last five answers stay in session memory until cleared or the session ends. Historical scenario answers retain their original slider settings.

Local mode matches keywords. For optional AI topic selection, set `OPENAI_API_KEY` in the Streamlit server environment before launch. The default model is `gpt-4.1-mini`, configurable with `OPENAI_MODEL`. Enable the OpenAI toggle for the session. Each submitted question in online mode sends the question and topic names to the Responses API with storage disabled. Avoid sensitive text. API usage may incur charges. Keep the key server-side and restrict online mode to trusted users.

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
