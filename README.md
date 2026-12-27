<div align="center">
  <img src="docs/screenshots/hero.svg" alt="Zippto Night Owl: midnight delivery economics and AI-powered decision support" width="100%">
  <br/><br/>
  <a href="https://zippto-night-owl-kaistack07.streamlit.app/"><strong>Zippto Night Owl | Live Demo</strong></a>
  &nbsp; · &nbsp;
  <a href="reports/Zippto_Night_Owl_Final_Report.pdf"><strong>📄 Final Report</strong></a>
  &nbsp; · &nbsp;
  <a href="reports/Zippto_Night_Owl_SQL_Evidence.pdf"><strong>🗃️ SQL Evidence</strong></a>
  <br/><br/>
  <strong>Python 3.12</strong> · SQLite · Pandas · Streamlit · Plotly · Responsible AI
</div>

> **India AI Open 2026 | Data Analyst – Build | Solo project**  
> Can a quick-commerce business sustainably operate from midnight to 4 AM, and does free delivery help the economics or simply buy more orders?

## The answer in 30 seconds

**Continue the existing pilot selectively. Test Bengaluru first; don't expand the free-delivery waiver across the network.**

The eight-week pilot generated **29,343 night orders**, but earned **−₹6.32 lakh** after fixed night-store costs. The randomized fee-waiver experiment increased night-order frequency while reducing total variable contribution per assigned customer.

| Pilot metric | Result |
|---|---:|
| Delivered orders, all 16 weeks | 316,981 |
| Delivered orders, pilot period | 173,726 |
| Night orders / share | 29,343 / 16.89% |
| Night contribution per order | −₹21.52 |
| Day contribution per order, since launch | +₹97.17 |
| Free-delivery night-order lift | +14.855% |
| Variable contribution effect / assigned customer | −₹7.47 |
| Bengaluru volume gap to break even | +361 orders / +3.6% |

**[Explore the decision live →](https://zippto-night-owl-kaistack07.streamlit.app/)** — no account, dataset or API key required.

## Product preview

<p align="center">
  <a href="https://zippto-night-owl-kaistack07.streamlit.app/"><img src="docs/screenshots/overview.jpg" alt="Live Night Owl dashboard overview with six pilot KPIs and combined filters" width="100%"></a>
</p>
<p align="center"><em>Overview · Pilot recommendation, combined city, week, hour-band, experiment-group and store filters, with midnight–4 AM selected by default</em></p>

<table>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/experiment.jpg" alt="Free-delivery experiment with conversion and basket-value confidence intervals" width="100%"><br/>
      <strong>Experiment</strong><br/>Randomized comparison, uncertainty, novelty and sensitivity.
    </td>
    <td width="50%">
      <img src="docs/screenshots/cities.jpg" alt="City break-even chart and observed night volumes" width="100%"><br/>
      <strong>Cities &amp; stores</strong><br/>See the gap between observed demand and break-even.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/scenarios.jpg" alt="Profitability simulator with volume, basket value, rider and fixed cost controls" width="100%"><br/>
      <strong>Profitability simulator</strong><br/>Explore independent cost and volume levers.
    </td>
    <td width="50%">
      <img src="docs/screenshots/responsible-ai.jpg" alt="Responsible AI evaluation showing a near-chance repeat-order model" width="100%"><br/>
      <strong>Responsible AI</strong><br/>Model reliability, explanations, error gaps and limits.
    </td>
  </tr>
</table>

<details>
<summary><strong>View Ask Night Owl interface</strong></summary>
<br/>
<img src="docs/screenshots/assistant.jpg" alt="Ask Night Owl panel showing the free-delivery recommendation with effects, intervals, and its cited evidence source" width="100%">
<br/>
<em>Ask about the pilot, city economics, the experiment, a scenario or model reliability. The public demo answers from reviewed aggregates via local topic matching.</em>
</details>

*Screenshots captured from the actual deployed dashboard on 27 December 2026 after the interface refinement in `a986282`. All analytical figures use the validated release `83faf25`.*

## What makes this project useful?

| Capability | What it delivers |
|---|---|
| **Reproducible analytics** | Canonical IST timestamps, city normalization, event deduplication, refund-parent matching and cost reconciliation. |
| **Indexed SQL** | 12 numbered business queries, five explicit database indexes, analytical views, exact answers and independent Pandas parity checks. |
| **Unit economics** | Revenue, hourly rider cost, packaging, fixed store-night costs, city/store profitability and the volume needed to break even. |
| **Experimentation** | Assigned-customer intent-to-treat (ITT), randomization checks, conversion, AOV, order-frequency and contribution inference, 95% intervals, exploratory CUPED/novelty/city sensitivity. |
| **Interactive dashboard** | Six KPIs—orders, gross GMV, AOV, margin/order, repeat and on-time—with city, week, hour-band, experiment group and store drill-down. |
| **Decision simulation** | Four independent levers, contribution waterfall, break-even thresholds and a volume/AOV sensitivity heatmap. |
| **AI-assisted decision support** | Local, evidence-grounded question answering; optional constrained LLM topic routing, labeled fallback and offline model review. |

## Architecture

```mermaid
flowchart LR
    A["Authorized source files<br/>orders · users · stores · cost inputs"] --> B["Normalize & validate<br/>IST · city · event IDs · refunds"]
    B --> C["Economics pipeline<br/>order margin · nightly allocation"]
    C --> D["Local SQLite<br/>5 indexes · 3 views · 12 SQL queries"]
    C --> E["Independent Pandas<br/>experiments · cohorts · scenarios"]
    D --> F["Reconciliation<br/>12/12 PASS"]
    E --> F
    F --> G["Reviewed aggregate outputs<br/>CSV / JSON"]
    G --> H["Public Streamlit + Plotly<br/>7 analysis sections"]
    G --> I["Ask Night Owl<br/>local routing / optional LLM"]
    G --> J["Executive report<br/>CFO memo · SQL evidence"]
```

**Private inputs and customer-grain results stay local.** The deployed dashboard only reads reviewed aggregates; it does not require the SQLite database, trained model, raw data or secrets.

## Round 2 report & evaluation evidence

**[📄 Complete submission report (18-page PDF)](reports/Zippto_Night_Owl_Final_Report.pdf)**  
Executive narrative, one-page CFO memo and indexed SQL appendix, combined with navigable PDF bookmarks.

| Requirement | Evidence |
|---|---|
| **M1 — Data cleaning** | [Quality audit](docs/data_quality.md) · [Reconciliation](outputs/cleaning_reconciliation.csv) |
| **M2 — Unit economics** | [Financial summary](outputs/financial_summary.csv) · [City break-even](outputs/city_break_even.csv) · [Store-night results](outputs/store_night_break_even.csv) |
| **M3 — 12 SQL answers** | [SQL evidence PDF](reports/Zippto_Night_Owl_SQL_Evidence.pdf) · [Text evidence](reports/sql_evidence.md) · [SQL queries](sql/answers.sql) · [Index creation](run_pipeline.py#L43) · [12/12 validation](outputs/sql_pandas_reconciliation.csv) |
| **M4 — A/B experiment** | [Experiment results](outputs/experiment_summary.json) · [Conversion & AOV tests](outputs/experiment_secondary.csv) · [Balance](outputs/experiment_balance.csv) · [Novelty](outputs/novelty_sensitivity.csv) |
| **M5 — Dashboard** | [Public live application](https://zippto-night-owl-kaistack07.streamlit.app/) |
| **M6 — CFO memo** | [One-page memo](reports/Zippto_Night_Owl_CFO_Memo.pdf) · [Executive report](reports/Zippto_Night_Owl_Executive_Report.pdf) |
| **M7 — AI judgment** | [AI usage and validation log](docs/ai_usage_log.md) · [Model card](reports/night_repeat/MODEL_CARD.md) |

All report financial comparisons use the launch period unless labeled otherwise. Daytime contribution is ₹97.17/order since launch (₹97.33 across all 16 weeks).

## Try it in two minutes

1. **Overview:** select the 00:00–04:00 hour band to view night metrics. Combine city, week and experiment group; select a city to enable store drill-down.
2. **Experiment:** compare the +14.855% night-order lift with the −₹7.47 variable contribution/customer effect.
3. **Cities & stores:** Bengaluru needs +3.6% volume versus Hyderabad's +105.0% at observed economics.
4. **Scenarios:** raise volume by 25% to reduce the hypothetical loss to about ₹2.74 lakh. Then set AOV +5%, rider cost −10%, fixed cost −10% to see approximately +₹3.32 lakh contribution. Reset to return to the observed case.
5. **Ask Night Owl:** try “Should we roll out free delivery?” The answer cites the aggregate evidence. Open **Responsible AI** to understand why the repeat model is not suitable for individual targeting.

## Run locally

**Python 3.12** is recommended. A clean checkout already contains the aggregate results.

```bash
git clone https://github.com/KAISTACK07/ZIPPTO---night-owl.git
cd ZIPPTO---night-owl
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No API key or private data is needed to run the public demo locally.

### Validation and regeneration

```bash
# Public tests: private supplied-data regression excluded
python -m pytest -q --ignore=tests/test_dataset_regression.py

# With the authorized source inputs placed locally under data/
python run_pipeline.py
python -m pytest -q
```

The complete pipeline regenerates the SQLite database, views, indexes, 12 SQL answers, independent Pandas checks, dashboards' aggregates and experiment/finance outputs. It fails if the SQL-to-Pandas parity fails. Review changed aggregates before publishing.

<details>
<summary><strong>Optional offline model evaluation</strong></summary>

After regenerating the pipeline with authorized inputs:

```bash
python -m pip install -r requirements-ml.txt
python -m src.night_repeat
python -m pytest -q
```

The public app loads the saved aggregate evaluation tables under `reports/night_repeat/` without scikit-learn. See the [evaluation report](reports/night_repeat/README.md) and [model card](reports/night_repeat/MODEL_CARD.md).
</details>

<details>
<summary><strong>Optional OpenAI integration (private deployments only)</strong></summary>

By default the assistant uses a local keyword/topic matcher, not a live model. To enable the optional OpenAI route, set server-side environment variables:

```text
NIGHT_OWL_ENABLE_OPENAI=1
OPENAI_API_KEY=<your private key>
OPENAI_MODEL=gpt-4.1-mini
```

Enable the OpenAI toggle in the session. The model selects an approved topic from a constrained JSON schema; Python generates the answer and citations from local aggregates. The model cannot execute SQL or access individual scores. Requests pass the question and topic names to the Responses API with storage disabled; avoid sensitive text. API usage may incur charges. Failure or an invalid topic produces a labeled local fallback. Each question is independent and up to five answers remain in session memory until cleared; historical scenario answers retain their original slider settings. Check the displayed topic and source because routing may misinterpret a question. Keep keys server-side.
</details>

<details>
<summary><strong>Deploy on Streamlit Community Cloud</strong></summary>

Select this repository, branch `main`, entry point `app.py`, Python 3.12 in [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). Leave secrets empty for the free public demo. Keep reviewed CSV and JSON outputs and evaluation tables available. Do not upload raw or customer-level data.
</details>

## Definitions & guardrails

- **Night:** 00:00 inclusive to 04:00 exclusive, Asia/Kolkata. Launch: 28 September 2026.
- **Revenue:** `0.22 * (GMV - discount) + delivery_fee`. Contribution subtracts hourly rider and packaging costs and fixed night-store costs, including zero-order nights. Refunds adjust net GMV separately; they are excluded from the supplied contribution formula.
- **KPI slices:** exact distinct and repeat buyers in the selected slice; gross GMV before refunds. The initial view and Reset filters show all cities and all eight launch weeks, midnight–4 AM IST, across all customers. Select a city for store-level results. Slices below 20 buyers are suppressed. Experiment group slices are descriptive, not randomized causal estimates.
- **Experiment:** ITT retains customers with zero orders. Primary effects are unadjusted; city and matched-window novelty sensitivities are exploratory, without multiplicity adjustment. Common fixed store costs are not incremental treatment costs.
- **Scenario:** volume, AOV, rider and fixed costs vary independently. AOV scales GMV, discounts, refunds and goods revenue proportionally; delivery fees and packaging per order remain constant. No elasticity or demand forecast is inferred. The original 108-row scenario grid is retained.
- **Responsible AI:** the four-feature repeat model's held-out ROC AUC is approximately 0.495. It is not deployed for individualized decisions; cohort-level rates are more appropriate. Subgroup errors, calibration and SHAP are documented, not a demographic fairness conclusion.
- **AI judgment:** independent checks caught additional logical duplicates and incorrect daytime allocation of night fixed cost. Both were corrected and tested. See the [AI log](docs/ai_usage_log.md).

## Repository map

```text
app.py                  Streamlit application
run_pipeline.py         End-to-end analytical pipeline
src/                    Cleaning, economics, experiments, metrics,
                        validation, scenarios, assistant and model evaluation
sql/                    Numbered queries and analytical views
outputs/                Reviewed aggregate CSV/JSON evidence
reports/                Final report, CFO memo, SQL appendix and model card
docs/                   Methodology, data quality, definitions, AI log
docs/screenshots/       Actual application screenshots and banner
assets/                 Dashboard design assets
tests/                  Unit and supplied-data regression tests
```

[Methodology](docs/methodology.md) · [Data dictionary](docs/data_dictionary.md) · [Assumptions](docs/assumptions.md) · [Business answers](reports/business_answers.md)

---

<div align="center">
  <strong>Lakshay Saini</strong> · B.E. Information Technology, UIET Panjab University<br/>
  <a href="https://github.com/KAISTACK07">GitHub</a> · <a href="https://linkedin.com/in/lakshay-saini-4b7533285">LinkedIn</a>
</div>
