# Can recent orders identify returning Night Owl customers?

**Use the cohort return rate for planning. Avoid ranking customers for promotions with this model.** Of 5,026 customers who ordered at night from 26 October through 8 November, 2,657 returned at night from 9 through 22 November 2026 (52.87%). Model scores were all in the 50–60% band. They offered little separation between returners and non-returners.

The SQL repeat rate of 85.72% answers a different question. It counts customers with multiple orders anywhere in the eight weeks since launch. Here, an eligible customer has to order again in a separate, later fortnight.

## Performance in the final fortnight

| Method | ROC AUC | Average precision | Brier score |
|---|---:|---:|---:|
| Historical cohort rate | 0.5000 | 0.5287 | 0.249261 |
| Previous night order count | 0.4982 | 0.5285 | 0.249340 |
| Four-feature logistic regression | 0.4949 | 0.5287 | 0.249413 |

Higher ROC AUC and average precision indicate better ranking. Lower Brier scores indicate smaller squared probability errors. The full model predicted 53.75% on average. Its Brier score exceeded the count-only model by 0.000073. A paired bootstrap 95% interval for this difference spans −0.000080 to +0.000227 (2,000 resamples of test customers, seed 42). This interval conditions on fitted models and one fortnight. It excludes retraining and calendar uncertainty.

## How the evaluation works

Each snapshot includes customers with a delivered night order during the previous 14 days. Only orders delivered before midnight IST at the cutoff contribute features. A return means at least one delivered night order placed in the following 14 days. All other eligible customers remain as zeros.

| Snapshot | History | Outcome |
|---|---|---|
| Initial fit | 28 Sep–11 Oct | 12–25 Oct |
| Validation | 12–25 Oct | 26 Oct–8 Nov |
| Final evaluation | 26 Oct–8 Nov | 9–22 Nov |

The full model achieved 0.4957 validation ROC AUC. Both logistic regressions were refitted on the first two snapshots before final evaluation. Scaling is fit on training rows only. Customers can recur across snapshots, matching repeat scoring of existing customers. This design does not assess new customers. Identifiers, refunds, experiment arm and future activity are excluded from predictors. The offer experiment was active throughout, so results may change under other pricing policies.

## What the model used

Mean absolute linear SHAP values in log odds were 0.0234 for night order count, 0.0183 for night recency, 0.0055 for night basket value and 0.0012 for day order count. Each contribution equals the fitted coefficient times the difference between the standardized feature and its training mean. This exact interventional linear explanation assumes independent feature replacement. The implementation checks that the baseline plus contributions reproduces each logit.

These small effects describe the fitted model. They provide no evidence that changing a feature causes a return or that a customer will respond to an offer. For a new incentive test, randomize eligible customers and measure incremental contribution per assigned customer alongside repeat orders.

## Reproduction

Run the commands in the repository README. The adjacent CSV files contain split-level metrics, aggregate calibration, mean absolute SHAP values and the paired Brier difference interval. No customer scores are exported.
