# Business answers

Answers are computed by executing the SQL below against `outputs/zippto.sqlite`. Monetary values are INR.

## Question 1

**Business question:** How many **delivered orders** are there after cleaning (all 16 weeks)?

**Calculated answer:** `[{"delivered_orders":316981}]`

**Methodology:** Count one canonical delivered, non-test event per order ID across the full observation period.

**Business interpretation:** This is the cleaned all-period delivered order denominator used throughout.

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Question 2

**Business question:** What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.

**Calculated answer:** `[{"city":"Bengaluru","net_gmv":32123771.7400002517},{"city":"Mumbai","net_gmv":29164027.4899999909},{"city":"Gurugram","net_gmv":17017372.6599999554},{"city":"Hyderabad","net_gmv":16815852.5200001858}]`

**Methodology:** Sum delivered GMV and add the linked negative refund GMV by canonical city, since launch.

**Business interpretation:** Cities are ranked by net delivered GMV after linked refunds; the highest rank leads on net merchandise value, not necessarily contribution.

```sql
SELECT o.city, SUM(o.gmv + COALESCE(r.refund_gmv,0)) AS net_gmv
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id
GROUP BY o.city ORDER BY net_gmv DESC;
```

## Question 3

**Business question:** What **share of orders** since launch are night orders (%)?

**Calculated answer:** `[{"night_order_share_pct":16.8903906151}]`

**Methodology:** Night delivered orders divided by all delivered orders since launch; night is 00:00–04:00 IST.

**Business interpretation:** This is night demand's share of post-launch delivered orders.

```sql
SELECT 100.0*SUM(is_night)/COUNT(*) AS night_order_share_pct FROM delivered_since_launch;
```

## Question 4

**Business question:** What is the **average order value** (GMV) of night orders and of day orders since launch?

**Calculated answer:** `[{"daypart":"day","average_order_value":575.3007707278},{"daypart":"night","average_order_value":475.0759724636}]`

**Methodology:** Mean delivered-order GMV split by the same IST night boundary, since launch.

**Business interpretation:** The daypart AOV values quantify basket size differences; AOV alone does not establish profitability.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,AVG(gmv) average_order_value FROM delivered_since_launch GROUP BY 1;
```

## Question 5

**Business question:** What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?

**Calculated answer:** `[{"daypart":"day","on_time_pct":66.5840161238},{"daypart":"night","on_time_pct":80.3121698531}]`

**Methodology:** Delivered rows with delivered_minutes <= promised_minutes divided by delivered rows for each daypart.

**Business interpretation:** Compare service reliability across dayparts; on-time delivery is a customer experience measure, not a cost result.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*AVG(on_time) on_time_pct FROM delivered_since_launch GROUP BY 1;
```

## Question 6

**Business question:** What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

**Calculated answer:** `[{"daypart":"day","contribution_per_order":97.1742778527},{"daypart":"night","contribution_per_order":-21.5217745152}]`

**Methodology:** Sum supplied revenue less hour-specific rider and packaging costs; subtract store-night fixed costs for the night group, including zero-order nights, then divide by daypart order count.

**Business interpretation:** Negative night contribution means night variable revenue does not cover rider, packaging, and fixed store costs per order under supplied definitions.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,
       (SUM(contribution_margin)-CASE WHEN is_night=1 THEN COALESCE((SELECT SUM(fixed_cost) FROM store_night_costs WHERE orders=0),0) ELSE 0 END)/COUNT(*) contribution_per_order
FROM delivered_since_launch GROUP BY 1;
```

## Question 7

**Business question:** Which **city** has the most negative contribution margin per night order?

**Calculated answer:** `[{"city":"Hyderabad","cm_per_night_order":-52.1430891919}]`

**Methodology:** For each city, night contribution includes variable contribution and every enabled store-night fixed cost, divided by night delivered orders.

**Business interpretation:** The returned city has the most negative night contribution per night order after city store-night costs.

```sql
SELECT s.city,(SUM(o.contribution_margin)-COALESCE((SELECT SUM(sn.fixed_cost) FROM store_night_costs sn JOIN stores ss ON ss.store_id=sn.store_id WHERE ss.city=s.city AND sn.orders=0),0))/COUNT(*) cm_per_night_order
FROM delivered_since_launch o JOIN stores s ON s.store_id=o.store_id WHERE o.is_night=1 GROUP BY s.city ORDER BY cm_per_night_order LIMIT 1;
```

## Question 8

**Business question:** What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?

**Calculated answer:** `[{"repeat_rate_pct":85.7158786798}]`

**Methodology:** Customers with at least two night orders divided by customers with at least one night order, since launch.

**Business interpretation:** This describes repeat behavior among night adopters; it is not an experiment effect.

```sql
SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) repeat_rate_pct FROM (SELECT customer_id,COUNT(*) n FROM delivered_since_launch WHERE is_night=1 GROUP BY customer_id);
```

## Question 9

**Business question:** What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?

**Calculated answer:** `[{"daypart":"day","refund_rate_pct":1.8103980846},{"daypart":"night","refund_rate_pct":2.7187524107}]`

**Methodology:** Linked refunded GMV magnitude divided by delivered GMV, assigned by the parent order's daypart.

**Business interpretation:** Refund rates use linked negative refund GMV and delivered GMV; they are separate from the supplied contribution definition.

```sql
SELECT CASE WHEN o.is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*SUM(-COALESCE(r.refund_gmv,0))/SUM(o.gmv) refund_rate_pct
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id GROUP BY 1;
```

## Question 10

**Business question:** How many **duplicate order rows** did you remove?

**Calculated answer:** `[{"duplicate_rows_removed":3702}]`

**Methodology:** Raw row count less distinct normalized order IDs, counting exact and logical duplicate event rows once.

**Business interpretation:** Both exact and canonical logical duplicate rows are included in this removal count.

```sql
SELECT (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(DISTINCT UPPER(TRIM(order_id))) FROM raw_orders) duplicate_rows_removed;
```

## Question 11

**Business question:** How many **raw rows** have timestamps stamped in UTC?

**Calculated answer:** `[{"utc_timestamp_rows":102224}]`

**Methodology:** Raw source rows marked legacy_pos or with an explicit Z UTC suffix.

**Business interpretation:** UTC-stamped source rows are converted to IST before all time-based classification.

```sql
SELECT COUNT(*) utc_timestamp_rows FROM raw_orders WHERE created_at LIKE '%Z' OR lower(source_system)='legacy_pos';
```

## Question 12

**Business question:** Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

**Calculated answer:** `[{"experiment_group":"control","night_orders_per_assigned":0.6501291742,"total_night_orders":13589,"assigned_users":20902,"relative_lift":0.1485499782},{"experiment_group":"free_delivery","night_orders_per_assigned":0.7467058489,"total_night_orders":15754,"assigned_users":21098,"relative_lift":0.1485499782}]`

**Methodology:** Night orders are divided by all uniquely assigned customers in each arm, retaining assigned users with zero orders; lift is treatment/control minus one.

**Business interpretation:** This is an intent-to-treat assigned-user comparison; inferential results are in experiment_summary.json.

```sql
WITH grp AS (SELECT experiment_group,AVG(night_orders) rate,SUM(night_orders) total_night_orders,COUNT(*) assigned_users FROM experiment_customer_outcomes GROUP BY experiment_group),
ctl AS (SELECT rate FROM grp WHERE experiment_group='control')
SELECT grp.experiment_group,grp.rate AS night_orders_per_assigned,grp.total_night_orders,grp.assigned_users,
       (SELECT rate FROM grp WHERE experiment_group='free_delivery')/(SELECT rate FROM ctl)-1 AS relative_lift
FROM grp;
```


# Management recommendation

**Continue Night Owl as a targeted, optimized operation; do not expand it uniformly yet.** Observed night contribution is INR -631,513.43 total and INR -21.52/order, while daytime contribution is INR 97.33/order. All observed night fixed costs reconcile. At unchanged unit economics, aggregate night volume needs about 144.2% of current volume to cover fixed costs; this is a mechanical break-even calculation, not a demand forecast.

**Do not broadly roll out free delivery yet.** It increased night orders by 0.09658 per assigned customer (14.85% lift), but the combined variable contribution effect was INR -7.47 per assigned treatment customer (bootstrap 95% interval INR -13.55 to INR -1.42). Treat the demand lift as causal for the randomized population and the profitability result as evidence against broad rollout under observed economics.

**Prioritize a targeted store pilot.** The highest observed store break-even attainment rates are for SBEN01, SBEN03, SBEN00; use these as candidates for further monitoring, not causal store rankings. Hyderabad has the lowest city night CM/order (INR -52.14); Gurugram has the largest volume gap, requiring 5566 additional orders over the observed operating period (106.2% of observed volume) at unchanged unit contribution. City and store comparisons are descriptive.

**Conditions for profitability:** grow order volume or improve per-order variable contribution enough to cover the store-night fixed cost. Hypothetical CM spans INR -1,881,043 to INR 1,455,387 across the saved independent-input grid; this is not a forecast and assumes no demand elasticity.

**Next experiment:** run a pre-registered, customer-randomized offer test within selected stores, stratified by city/store and using contribution per assigned customer as the primary financial outcome alongside night orders and daytime outcomes. Set the duration and sample size from a prospective power analysis; avoid selecting winners from exploratory subgroup results.

**Uncertainty:** Expanded pre-treatment balance has 0 covariates with |SMD| > 0.10; maximum absolute SMD is 0.026. Novelty windows overlap and are exploratory with multiple comparisons. Store-level outcomes and scenario projections are observational/hypothetical, not elasticity estimates.
