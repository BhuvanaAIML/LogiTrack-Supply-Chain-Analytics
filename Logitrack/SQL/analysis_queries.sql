SELECT 
    COUNT(DISTINCT s.shipment_id) AS total_shipments,
    COUNT(DISTINCT dl.delivery_id) AS total_deliveries,
    ROUND(COALESCE(AVG(dl.delay_hours), 0.0), 2) AS avg_delay_hours,
    ROUND(COALESCE(AVG(CASE WHEN f.rating BETWEEN 1 AND 5 THEN f.rating END), 0.0), 2) AS avg_rating,
    ROUND(COALESCE(
        SUM(CASE WHEN LOWER(dl.status) LIKE '%deliver%' AND COALESCE(dl.delay_hours, 0) <= 0 THEN 1.0 ELSE 0.0 END) / 
        NULLIF(COUNT(DISTINCT dl.delivery_id), 0) * 100.0, 
    0.0), 2) AS delivery_success_rate_pct
FROM shipments s
INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
LEFT JOIN feedback f ON dl.delivery_id = f.delivery_id;

WITH RouteDelays AS (
    SELECT 
        r.route_type,
        dl.delay_hours
    FROM shipments s
    INNER JOIN routes r ON s.route_id = r.route_id
    INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
)
SELECT 
    route_type,
    COUNT(*) AS total_trips,
    ROUND(AVG(delay_hours), 2) AS avg_delay_hours
FROM RouteDelays
GROUP BY route_type
ORDER BY avg_delay_hours DESC;

WITH DriverStats AS (
    SELECT 
        d.driver_id,
        d.name AS driver_name,
        d.experience,
        COUNT(DISTINCT s.shipment_id) AS total_trips,
        ROUND(AVG(COALESCE(f.rating, d.rating)), 2) AS avg_rating,
        ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours
    FROM shipments s
    INNER JOIN drivers d ON s.driver_id = d.driver_id
    INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
    LEFT JOIN feedback f ON dl.delivery_id = f.delivery_id
    GROUP BY d.driver_id, d.name, d.experience
    HAVING COUNT(DISTINCT s.shipment_id) >= 5
)
SELECT 
    RANK() OVER (ORDER BY avg_rating DESC, avg_delay_hours ASC) AS driver_rank,
    driver_name,
    experience,
    total_trips,
    avg_rating,
    avg_delay_hours
FROM DriverStats
LIMIT 10;

SELECT 
    w.warehouse_id,
    w.name AS warehouse_name,
    w.city,
    COUNT(DISTINCT dl.delivery_id) AS total_deliveries,
    ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours,
    ROUND(AVG(CASE WHEN COALESCE(dl.delay_hours, 0) <= 0 THEN 100.0 ELSE 0.0 END), 2) AS on_time_pct
FROM shipments s
INNER JOIN warehouses w ON s.warehouse_id = w.warehouse_id
INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
GROUP BY w.warehouse_id, w.name, w.city
ORDER BY avg_delay_hours DESC;

WITH MonthlyTrend AS (
    SELECT 
        strftime('%Y-%m', dl.actual_dt) AS delivery_month,
        COUNT(DISTINCT dl.delivery_id) AS total_deliveries,
        ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours
    FROM deliveries dl
    WHERE dl.actual_dt IS NOT NULL AND dl.actual_dt != 'Unknown'
    GROUP BY delivery_month
)
SELECT 
    delivery_month,
    total_deliveries,
    avg_delay_hours,
    ROUND(avg_delay_hours - LAG(avg_delay_hours) OVER (ORDER BY delivery_month), 2) AS mom_delay_change
FROM MonthlyTrend
ORDER BY delivery_month;

SELECT 
    v.vehicle_type,
    COUNT(DISTINCT s.shipment_id) AS total_trips,
    ROUND(AVG(s.weight_kg), 2) AS avg_load_kg,
    ROUND(AVG(v.capacity_kg), 2) AS avg_capacity_kg,
    ROUND(AVG((s.weight_kg / NULLIF(v.capacity_kg, 0)) * 100.0), 2) AS avg_utilization_pct
FROM shipments s
INNER JOIN vehicles v ON s.vehicle_id = v.vehicle_id
GROUP BY v.vehicle_type
ORDER BY avg_utilization_pct DESC;

SELECT 
    dl.status AS delivery_status,
    COUNT(DISTINCT f.feedback_id) AS feedback_count,
    ROUND(AVG(f.rating), 2) AS avg_customer_rating
FROM deliveries dl
INNER JOIN feedback f ON dl.delivery_id = f.delivery_id
WHERE f.rating BETWEEN 1 AND 5
GROUP BY dl.status
ORDER BY avg_customer_rating DESC;

SELECT 
    distance_category,
    COUNT(*) AS total_shipments,
    ROUND(AVG(delay_hours), 2) AS avg_delay_hours,
    ROUND(AVG(CASE WHEN delay_hours > 0 THEN 100.0 ELSE 0.0 END), 2) AS delay_rate_pct
FROM (
    SELECT 
        CASE 
            WHEN r.distance_km <= 300 THEN '1. Short (<=300 km)'
            WHEN r.distance_km <= 800 THEN '2. Medium (301-800 km)'
            WHEN r.distance_km <= 1500 THEN '3. Long (801-1500 km)'
            ELSE '4. Very Long (>1500 km)'
        END AS distance_category,
        dl.delay_hours
    FROM shipments s
    INNER JOIN routes r ON s.route_id = r.route_id
    INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
) sub
GROUP BY distance_category
ORDER BY distance_category;

SELECT 
    CASE 
        WHEN d.experience <= 2 THEN '1. Junior (<=2 yrs)'
        WHEN d.experience <= 5 THEN '2. Mid (2-5 yrs)'
        WHEN d.experience <= 10 THEN '3. Senior (5-10 yrs)'
        ELSE '4. Expert (>10 yrs)'
    END AS experience_level,
    COUNT(DISTINCT s.shipment_id) AS total_trips,
    ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours,
    ROUND(AVG(COALESCE(f.rating, d.rating)), 2) AS avg_rating
FROM shipments s
INNER JOIN drivers d ON s.driver_id = d.driver_id
INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id
LEFT JOIN feedback f ON dl.delivery_id = f.delivery_id
GROUP BY experience_level
ORDER BY experience_level;

SELECT 
    CAST(strftime('%w', dl.actual_dt) AS INTEGER) AS dow_num,
    CASE CAST(strftime('%w', dl.actual_dt) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        ELSE 'Saturday'
    END AS day_of_week,
    COUNT(DISTINCT dl.delivery_id) AS total_deliveries,
    ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours,
    ROUND(AVG(CASE WHEN dl.delay_hours > 0 THEN 100.0 ELSE 0.0 END), 2) AS delay_rate_pct
FROM deliveries dl
WHERE dl.actual_dt IS NOT NULL AND dl.actual_dt != 'Unknown'
GROUP BY dow_num, day_of_week
ORDER BY dow_num;
