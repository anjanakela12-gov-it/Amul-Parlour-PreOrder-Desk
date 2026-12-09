SELECT
    p.id AS parlour_id,
    COUNT(o.id) AS completed_orders,
    COALESCE(SUM(o.total_inr), 0) AS revenue_inr,
    ROUND(AVG(o.total_inr), 1) AS average_order_value
FROM parlours p
LEFT JOIN orders o
    ON o.parlour_id = p.id
    AND o.status = 'collected'
GROUP BY p.id
ORDER BY
    revenue_inr DESC,
    p.id ASC;