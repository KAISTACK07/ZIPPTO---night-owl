# Night repeat v1.0

**Research only.** Use observed cohort rates for aggregate planning. Do not assign offers, deny benefits, change prices or rank customers using these scores. The evaluation provides no evidence of useful individual ranking or incremental response to an incentive.

## Population and timing

The model estimates whether a customer with a settled night delivery in the previous 14 days will place another delivered night order in the next 14 days. Night runs from midnight to before 04:00 IST. Two earlier snapshots train the final standardized logistic regression. Final history covers 26 October through 8 November 2026. Outcomes cover 9 through 22 November. Customers may recur across windows. The experiment was active throughout. Generalization to new customers, later seasons and other pricing policies is unknown.

The [evaluation report](README.md) documents the benchmarks and single-period uncertainty. All 5,026 predictions fell between 50% and 60%. A small average calibration gap can coexist with chance-level ranking. Brier scores quantify mean squared probability error. SHAP uses the training background and independent feature replacement. Average absolute log-odds contributions describe magnitude. Signed coefficients describe direction conditional on other inputs. Neither estimates causal effects.

## Group diagnostics and limits

City is assigned from the latest settled prior night order, with order ID breaking timestamp ties. Activity uses one, two or three-plus prior night orders. City is an audit label. Frequency is also a predictor. Each breakdown partitions the same cohort, so counts across breakdowns overlap. Only groups with at least 100 customers are reported. This reporting floor limits small cells and does not guarantee anonymity.

For each group, the signed gap is the mean of predicted probability minus observed outcome. The interval uses the mean plus or minus 1.96 sample standard errors across eligible customers. Intervals exclude refitting and calendar uncertainty and have no multiple-comparison adjustment. Differing base rates, sample sizes and the offer mix can affect comparisons. No protected demographic attributes were assessed. These checks cannot establish demographic parity, equal opportunity or absence of discrimination.

## Review process

Run `python -m src.night_repeat` after installing `requirements-ml.txt` and generating local pipeline outputs. The script uses the original fixed evaluation dates. For a new period, first define mature outcome windows, update the model version and date labels, then rerun the evaluation. No continuous monitoring or production scoring runs in the dashboard.

Proposed triggers for analyst review are an absolute feature mean shift of at least 0.20 training standard deviations, a group gap of at least 5 percentage points, or a Brier score at least as high as the historical benchmark. These are provisional investigation thresholds. The current model fails the benchmark. Before changing the research restriction, analytics and business owners should document performance on fresh windows, review group errors, data provenance and privacy, and require evidence from a randomized offer study.

## Data boundaries

The offline job keeps row-level predictions in memory. The dashboard reads selected fields from six aggregate CSVs. The assistant can select fixed evidence cards. Optional online selection sends the current question and topic names to OpenAI. Local input filtering catches some sensitive strings and instruction overrides but cannot detect all personal data. Keep personal details out of questions and clear session history on shared devices.
