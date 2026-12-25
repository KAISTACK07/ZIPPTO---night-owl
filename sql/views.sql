DROP VIEW IF EXISTS delivered_since_launch;
CREATE VIEW delivered_since_launch AS
SELECT * FROM orders WHERE created_at_ist >= '2026-09-28 00:00:00+05:30';
DROP VIEW IF EXISTS nightly_store_costs;
CREATE VIEW nightly_store_costs AS SELECT * FROM store_night_costs;
DROP VIEW IF EXISTS experiment_customer_outcomes;
CREATE VIEW experiment_customer_outcomes AS
SELECT a.customer_id, a.experiment_group,
       COUNT(CASE WHEN o.is_night = 1 THEN 1 END) AS night_orders,
       COUNT(o.order_id) AS delivered_orders,
       COALESCE(SUM(o.contribution_margin), 0) AS contribution
FROM experiment_assignment a LEFT JOIN delivered_since_launch o ON o.customer_id=a.customer_id
GROUP BY a.customer_id,a.experiment_group;
