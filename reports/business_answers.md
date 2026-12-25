# Business answers

Answers are computed by executing the SQL below against `outputs/zippto.sqlite`. Monetary values are INR.

## Question 1

**Business question:** How many **delivered orders** are there after cleaning (all 16 weeks)?

**Calculated answer:** `[{"delivered_orders":316981}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Question 2

**Business question:** What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.

**Calculated answer:** `[{"city":"Bengaluru","net_gmv":32123771.7400002517},{"city":"Mumbai","net_gmv":29164027.4899999909},{"city":"Gurugram","net_gmv":17017372.6599999554},{"city":"Hyderabad","net_gmv":16815852.5200001858}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT o.city, SUM(o.gmv + COALESCE(r.refund_gmv,0)) AS net_gmv
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id
GROUP BY o.city ORDER BY net_gmv DESC;
```

## Question 3

**Business question:** What **share of orders** since launch are night orders (%)?

**Calculated answer:** `[{"night_order_share_pct":16.8903906151}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT 100.0*SUM(is_night)/COUNT(*) AS night_order_share_pct FROM delivered_since_launch;
```

## Question 4

**Business question:** What is the **average order value** (GMV) of night orders and of day orders since launch?

**Calculated answer:** `[{"daypart":"day","average_order_value":575.3007707278},{"daypart":"night","average_order_value":475.0759724636}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,AVG(gmv) average_order_value FROM delivered_since_launch GROUP BY 1;
```

## Question 5

**Business question:** What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?

**Calculated answer:** `[{"daypart":"day","on_time_pct":66.5840161238},{"daypart":"night","on_time_pct":80.3121698531}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*AVG(on_time) on_time_pct FROM delivered_since_launch GROUP BY 1;
```

## Question 6

**Business question:** What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

**Calculated answer:** `[{"daypart":"day","contribution_per_order":97.1742778527},{"daypart":"night","contribution_per_order":-21.5217745152}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,
       (SUM(contribution_margin)-CASE WHEN is_night=1 THEN COALESCE((SELECT SUM(fixed_cost) FROM store_night_costs WHERE orders=0),0) ELSE 0 END)/COUNT(*) contribution_per_order
FROM delivered_since_launch GROUP BY 1;
```

## Question 7

**Business question:** Which **city** has the most negative contribution margin per night order?

**Calculated answer:** `[{"city":"Hyderabad","cm_per_night_order":-52.1430891919}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT s.city,(SUM(o.contribution_margin)-COALESCE((SELECT SUM(sn.fixed_cost) FROM store_night_costs sn JOIN stores ss ON ss.store_id=sn.store_id WHERE ss.city=s.city AND sn.orders=0),0))/COUNT(*) cm_per_night_order
FROM delivered_since_launch o JOIN stores s ON s.store_id=o.store_id WHERE o.is_night=1 GROUP BY s.city ORDER BY cm_per_night_order LIMIT 1;
```

## Question 8

**Business question:** What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?

**Calculated answer:** `[{"repeat_rate_pct":85.7158786798}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) repeat_rate_pct FROM (SELECT customer_id,COUNT(*) n FROM delivered_since_launch WHERE is_night=1 GROUP BY customer_id);
```

## Question 9

**Business question:** What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?

**Calculated answer:** `[{"daypart":"day","refund_rate_pct":1.8103980846},{"daypart":"night","refund_rate_pct":2.7187524107}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT CASE WHEN o.is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*SUM(-COALESCE(r.refund_gmv,0))/SUM(o.gmv) refund_rate_pct
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id GROUP BY 1;
```

## Question 10

**Business question:** How many **duplicate order rows** did you remove?

**Calculated answer:** `[{"duplicate_rows_removed":3702}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(DISTINCT UPPER(TRIM(order_id))) FROM raw_orders) duplicate_rows_removed;
```

## Question 11

**Business question:** How many **raw rows** have timestamps stamped in UTC?

**Calculated answer:** `[{"utc_timestamp_rows":102224}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
SELECT COUNT(*) utc_timestamp_rows FROM raw_orders WHERE created_at LIKE '%Z' OR lower(source_system)='legacy_pos';
```

## Question 12

**Business question:** Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

**Calculated answer:** `[{"experiment_group":"control","night_orders_per_assigned":0.6501291742,"total_night_orders":13589,"assigned_users":20902,"relative_lift":0.1485499782},{"experiment_group":"free_delivery","night_orders_per_assigned":0.7467058489,"total_night_orders":15754,"assigned_users":21098,"relative_lift":0.1485499782}]`

**Methodology:** Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.

**Business interpretation:** See the answer value and compare night and day results using the documented business definitions.

```sql
WITH grp AS (SELECT experiment_group,AVG(night_orders) rate,SUM(night_orders) total_night_orders,COUNT(*) assigned_users FROM experiment_customer_outcomes GROUP BY experiment_group),
ctl AS (SELECT rate FROM grp WHERE experiment_group='control')
SELECT grp.experiment_group,grp.rate AS night_orders_per_assigned,grp.total_night_orders,grp.assigned_users,
       (SELECT rate FROM grp WHERE experiment_group='free_delivery')/(SELECT rate FROM ctl)-1 AS relative_lift
FROM grp;
```
