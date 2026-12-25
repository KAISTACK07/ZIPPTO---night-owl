-- 1. Delivered order count, all periods
SELECT COUNT(*) AS delivered_orders FROM orders;
-- 2. Net GMV by city since launch, subtracting linked refund events
SELECT o.city, SUM(o.gmv + COALESCE(r.refund_gmv,0)) AS net_gmv
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id
GROUP BY o.city ORDER BY net_gmv DESC;
-- 3. Night order share since launch
SELECT 100.0*SUM(is_night)/COUNT(*) AS night_order_share_pct FROM delivered_since_launch;
-- 4. Mean GMV by daypart since launch
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,AVG(gmv) average_order_value FROM delivered_since_launch GROUP BY 1;
-- 5. On-time rate by daypart
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*AVG(on_time) on_time_pct FROM delivered_since_launch GROUP BY 1;
-- 6. CM/order including fixed costs; zero-order store-nights affect total cost, not order denominator
SELECT CASE WHEN is_night=1 THEN 'night' ELSE 'day' END daypart,
       (SUM(contribution_margin)-CASE WHEN is_night=1 THEN COALESCE((SELECT SUM(fixed_cost) FROM store_night_costs WHERE orders=0),0) ELSE 0 END)/COUNT(*) contribution_per_order
FROM delivered_since_launch GROUP BY 1;
-- 7. City with lowest night contribution per night order
SELECT s.city,(SUM(o.contribution_margin)-COALESCE((SELECT SUM(sn.fixed_cost) FROM store_night_costs sn JOIN stores ss ON ss.store_id=sn.store_id WHERE ss.city=s.city AND sn.orders=0),0))/COUNT(*) cm_per_night_order
FROM delivered_since_launch o JOIN stores s ON s.store_id=o.store_id WHERE o.is_night=1 GROUP BY s.city ORDER BY cm_per_night_order LIMIT 1;
-- 8. Night repeat rate
SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) repeat_rate_pct FROM (SELECT customer_id,COUNT(*) n FROM delivered_since_launch WHERE is_night=1 GROUP BY customer_id);
-- 9. Refund GMV as percent of delivered GMV, assigned by parent order daypart
SELECT CASE WHEN o.is_night=1 THEN 'night' ELSE 'day' END daypart,100.0*SUM(-COALESCE(r.refund_gmv,0))/SUM(o.gmv) refund_rate_pct
FROM delivered_since_launch o LEFT JOIN refunds_by_parent r ON r.parent_order_id=o.order_id GROUP BY 1;
-- 10. Duplicate raw order rows removed
SELECT (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(DISTINCT UPPER(TRIM(order_id))) FROM raw_orders) duplicate_rows_removed;
-- 11. Raw UTC timestamp row count
SELECT COUNT(*) utc_timestamp_rows FROM raw_orders WHERE created_at LIKE '%Z' OR lower(source_system)='legacy_pos';
-- 12. Night orders per all assigned customer and lift
WITH grp AS (SELECT experiment_group,AVG(night_orders) rate,SUM(night_orders) total_night_orders,COUNT(*) assigned_users FROM experiment_customer_outcomes GROUP BY experiment_group),
ctl AS (SELECT rate FROM grp WHERE experiment_group='control')
SELECT grp.experiment_group,grp.rate AS night_orders_per_assigned,grp.total_night_orders,grp.assigned_users,
       (SELECT rate FROM grp WHERE experiment_group='free_delivery')/(SELECT rate FROM ctl)-1 AS relative_lift
FROM grp;
