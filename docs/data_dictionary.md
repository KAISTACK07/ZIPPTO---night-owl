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
