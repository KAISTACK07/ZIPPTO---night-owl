# Zippto Night Owl — Indexed SQL evidence

Analysis release: `83faf25`.

All 12 numbered SQL answers were independently checked against Pandas; all pass. The query results below are display-rounded; the linked reconciliation CSV retains exact results and tolerances.

## Database indexes

The pipeline creates the following indexes before defining the views and executing the questions. These support the listed access patterns; full-table aggregates may still scan and no benchmark claim is made.

```sql
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_order ON orders(order_id);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at_ist);
CREATE INDEX IF NOT EXISTS idx_refund_parent ON refunds_by_parent(parent_order_id);
CREATE INDEX IF NOT EXISTS idx_store_nights_key ON store_night_costs(store_id, operating_date);
```

[Index creation](../run_pipeline.py#L43) · [Views](../sql/views.sql) · [Queries](../sql/answers.sql) · [Exact SQL/Pandas reconciliation](../outputs/sql_pandas_reconciliation.csv)

Run `python run_pipeline.py` with authorized source data in `data/`. Raw data and SQLite remain local.

## Questions and results

### 01. How many delivered orders are there after cleaning (all 16 weeks)?
**Answer:** 316,981 delivered orders

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

**Method:** Count one canonical delivered, non-test event per order ID across the full observation period.
**Validation:** PASS; difference 0, tolerance 0.

### 02. What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
**Answer:** Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52

```sql
SELECT o.city, SUM(o.gmv + COALESCE(r.refund_gmv,0)) AS net_gmv
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id
GROUP BY o.city ORDER BY net_gmv DESC;
```

**Method:** Sum delivered GMV and add the linked negative refund GMV by canonical city, since launch.
**Validation:** PASS; difference 2.53e-07, tolerance 0.01.

### 03. What share of orders since launch are night orders (%)?
**Answer:** 16.8904% night share (29,343 / 173,726)

```sql
SELECT 100.0*SUM(is_night)/COUNT(*) AS night_order_share_pct FROM delivered_since_launch;
```

**Method:** Night delivered orders divided by all delivered orders since launch; night is 00:00–04:00 IST.
**Validation:** PASS; difference 6.55e-12, tolerance 1e-08.

### 04. What is the average order value (GMV) of night orders and of day orders since launch?
**Answer:** Day ₹575.30; night ₹475.08

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,AVG(gmv) average_order_value FROM delivered_since_launch GROUP BY 1;
```

**Method:** Mean delivered-order GMV split by the same IST night boundary, since launch.
**Validation:** PASS; difference 5.58e-11, tolerance 1e-08.

### 05. What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?
**Answer:** Day 66.5840%; night 80.3122%

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*AVG(on_time) on_time_pct FROM delivered_since_launch GROUP BY 1;
```

**Method:** Delivered rows with delivered_minutes <= promised_minutes divided by delivered rows for each daypart.
**Validation:** PASS; difference 1.81e-11, tolerance 1e-08.

### 06. What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?
**Answer:** Day ₹97.17; night −₹21.52

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,
       (SUM(contribution_margin)-CASE WHEN is_night=1 THEN COALESCE((SELECT SUM(fixed_cost) FROM store_night_costs WHERE orders=0),0) ELSE 0 END)/COUNT(*) contribution_per_order
FROM delivered_since_launch GROUP BY 1;
```

**Method:** Sum supplied revenue less hour-specific rider and packaging costs; subtract store-night fixed costs for the night group, including zero-order nights, then divide by daypart order count.
**Validation:** PASS; difference 4.42e-11, tolerance 1e-08.

### 07. Which city has the most negative contribution margin per night order?
**Answer:** Hyderabad: −₹52.14 per night order

```sql
SELECT s.city,(SUM(o.contribution_margin)-COALESCE((SELECT SUM(sn.fixed_cost) FROM store_night_costs sn JOIN stores ss ON ss.store_id=sn.store_id WHERE ss.city=s.city AND sn.orders=0),0))/COUNT(*) cm_per_night_order
FROM delivered_since_launch o JOIN stores s ON s.store_id=o.store_id WHERE o.is_night=1 GROUP BY s.city ORDER BY cm_per_night_order LIMIT 1;
```

**Method:** For each city, night contribution includes variable contribution and every enabled store-night fixed cost, divided by night delivered orders.
**Validation:** PASS; difference 4.07e-11, tolerance 1e-08.

### 08. What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?
**Answer:** 85.7159% of night adopters placed at least 2 orders

```sql
SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) repeat_rate_pct FROM (SELECT customer_id,COUNT(*) n FROM delivered_since_launch WHERE is_night=1 GROUP BY customer_id);
```

**Method:** Customers with at least two night orders divided by customers with at least one night order, since launch.
**Validation:** PASS; difference 4.98e-11, tolerance 1e-08.

### 09. What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?
**Answer:** Day 1.8104%; night 2.7188%

```sql
SELECT CASE WHEN o.is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*SUM(-COALESCE(r.refund_gmv,0))/SUM(o.gmv) refund_rate_pct
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id GROUP BY 1;
```

**Method:** Linked refunded GMV magnitude divided by delivered GMV, assigned by the parent order's daypart.
**Validation:** PASS; difference 4.63e-11, tolerance 1e-08.

### 10. How many duplicate order rows did you remove?
**Answer:** 3,702 duplicate rows (1,133 exact + 2,569 logical)

```sql
SELECT (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(DISTINCT UPPER(TRIM(order_id))) FROM raw_orders) duplicate_rows_removed;
```

**Method:** Raw row count less distinct normalized order IDs, counting exact and logical duplicate event rows once.
**Validation:** PASS; difference 0, tolerance 0.

### 11. How many raw rows have timestamps stamped in UTC?
**Answer:** 102,224 raw UTC-stamped rows

```sql
SELECT COUNT(*) utc_timestamp_rows FROM raw_orders WHERE created_at LIKE '%Z' OR lower(source_system)='legacy_pos';
```

**Method:** Raw source rows marked legacy_pos or with an explicit Z UTC suffix.
**Validation:** PASS; difference 0, tolerance 0.

### 12. Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?
**Answer:** Control 0.650129 (13,589 / 20,902); free delivery 0.746706 (15,754 / 21,098); lift +14.8550%

```sql
WITH grp AS (SELECT experiment_group,AVG(night_orders) rate,SUM(night_orders) total_night_orders,COUNT(*) assigned_users FROM experiment_customer_outcomes GROUP BY experiment_group),
ctl AS (SELECT rate FROM grp WHERE experiment_group='control')
SELECT grp.experiment_group,grp.rate AS night_orders_per_assigned,grp.total_night_orders,grp.assigned_users,
       (SELECT rate FROM grp WHERE experiment_group='free_delivery')/(SELECT rate FROM ctl)-1 AS relative_lift
FROM grp;
```

**Method:** Night orders are divided by all uniquely assigned customers in each arm, retaining assigned users with zero orders; lift is treatment/control minus one.
**Validation:** PASS; difference 4.17e-11, tolerance 1e-08.
