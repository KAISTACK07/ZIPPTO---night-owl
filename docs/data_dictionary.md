# Data dictionary

## Inputs

| File | Grain | Fields |
|---|---|---|
| `orders.csv` | Event row; refund event IDs use `-R` | order/customer/store/rider IDs, city, source timestamp/system, status, GMV, discount, delivery fee, promo, promised/delivered minutes, test flag |
| `customers.csv` | Customer | customer ID, city, signup date |
| `stores.csv` | Store | store ID, canonical city, night-enabled flag |
| `riders.csv` | Rider | rider ID, city |
| `experiment_assignment.csv` | Assigned customer | customer ID, group, assigned date |
| `cost_sheet.json` | Cost parameters | goods margin, packaging cost, fixed night store-night cost |
| `cost_rider_by_hour.csv` | Local hour | hour and rider cost per order |

## Clean order output

`outputs/cleaned_orders.csv` retains source event columns and adds normalized `created_at_ist`, normalized `city`, `raw_created_at`, `raw_city`, `is_night`, foreign-key validity flags, `refund_gmv`, hour, revenue, costs, and contribution fields. Refund events are in the SQLite `refunds` table, not in the delivered-order export.

## Database

SQLite tables: `orders` (clean delivered orders with economics), `refunds` (deduplicated negative refund events and parent match), `customers`, `stores`, `experiment_assignment`, `store_night_costs` (enabled store/date calendar with order count and fixed cost), `raw_orders` (audit only), and `cleaning_audit`. Views include `delivered_since_launch`, `nightly_store_costs`, and `experiment_customer_outcomes`.

## Aggregate outputs

| Output | Grain / schema |
|---|---|
| `answers.csv` | question number, question text, serialized SQL answer rows, SQL, methodology, interpretation |
| `sql_pandas_reconciliation.csv` | question ID, serialized SQL/Pandas results, max difference, tolerance, status |
| `financial_summary.csv` | daypart, order and GMV/revenue/cost totals, variable/fixed contribution, margin/order, AOV |
| `city_profitability.csv` | city; all-order totals and day/night/total contribution including store-night fixed costs |
| `store_profitability.csv` | all stores including zero-order enabled stores; cost and contribution totals |
| `hourly_performance.csv` | local IST hour; orders, GMV, revenue, variable/fixed costs, contribution |
| `weekly_profitability.csv` | ISO week; orders, GMV, revenue, variable contribution, expected night fixed cost, CM |
| `store_night_break_even.csv` | store/date; actual orders, per-order variable contribution, break-even orders and volume gap |
| `weekly_retention_cohort_matrix.csv` | cohort ISO week by activity ISO week retention proportions |
| `experiment_summary.json` | group stats, balance, sample ratio, customer bootstrap, weekly, novelty, day/night contribution effects |
| `experiment_balance.csv` | numeric SMD rows and one-hot city indicator SMD rows, per-arm means/missingness, and absolute-SMD > 0.10 flag |
| `experiment_balance_love_plot.png` | publication-ready absolute-SMD plot with 0.10 reference line |
| `novelty_sensitivity.csv` | matched early/later exposure days, per-customer/day effects, bootstrap intervals/p-values, replicate seed, multiplicity note |
| `novelty_sensitivity.png` | bootstrap interval plot across novelty windows |
| `experiment_cuped_sensitivity.csv` | unadjusted and CUPED ITT, analytical CI, p-value, theta, variance |
| `experiment_city_heterogeneity.csv` | exploratory city-level user counts, effects, intervals, p-values |
| `assignment_integrity.json` | assignment counts, conflicts, unmatched IDs, assignment dates, zero-post-order users |
| `city_break_even.csv` | city fixed cost, night volume, unit variable contribution, required volume and gap |
| `financial_sensitivity.csv` | independent volume/AOV/rider/fixed multipliers, hypothetical contribution and required break-even volume |

Customer-level `customer_features.csv`, `customer_future_labels.csv`, and `customer_analytics.csv` are generated locally and ignored by Git.

## Scenario baseline

`outputs/night_scenario_baseline.csv` contains one row per city, aggregated over the observed Night Owl operating period: `city`, `orders`, `gross_gmv`, `discounts`, signed `refund_gmv`, `goods_revenue`, `delivery_fees`, `rider_cost`, `packaging_cost`, and expected `fixed_cost`. All money fields are INR totals. Fixed cost includes enabled store-nights irrespective of order volume. The simulator consumes no customer identifiers or order records.
