import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="LogiTrack Analytics", layout="wide")
DB_PATH = r"C:\Users\Administrator\Desktop\PROJECT\Logitrack\Data\logitrack.db"

@st.cache_data
def run_sql(query, params=()):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

st.title("LogiTrack: Supply Chain & Logistics Analytics")
st.sidebar.header("Filters")

months_opt = run_sql("SELECT DISTINCT strftime('%Y-%m', shipment_dt) AS m FROM shipments WHERE shipment_dt IS NOT NULL AND shipment_dt != 'Unknown' ORDER BY m;")["m"].tolist()
status_opt = run_sql("SELECT DISTINCT status FROM deliveries WHERE status IS NOT NULL ORDER BY status;")["status"].tolist()
wh_opt = run_sql("SELECT DISTINCT name FROM warehouses WHERE name IS NOT NULL ORDER BY name;")["name"].tolist()
route_opt = run_sql("SELECT DISTINCT route_type FROM routes WHERE route_type IS NOT NULL ORDER BY route_type;")["route_type"].tolist()
driver_opt = run_sql("SELECT DISTINCT name FROM drivers WHERE name IS NOT NULL ORDER BY name;")["name"].tolist()
vehicle_opt = run_sql("SELECT DISTINCT vehicle_type FROM vehicles WHERE vehicle_type IS NOT NULL ORDER BY vehicle_type;")["vehicle_type"].tolist()

sel_months = st.sidebar.multiselect("Date / Month", months_opt, default=months_opt)
sel_status = st.sidebar.multiselect("Delivery Status", status_opt, default=status_opt)
sel_wh = st.sidebar.multiselect("Warehouse", wh_opt, default=wh_opt)
sel_route = st.sidebar.multiselect("Route Type", route_opt, default=route_opt)
sel_drivers = st.sidebar.multiselect("Driver", driver_opt, default=driver_opt)
sel_vehicles = st.sidebar.multiselect("Vehicle Type", vehicle_opt, default=vehicle_opt)

if not all([sel_months, sel_status, sel_wh, sel_route, sel_drivers, sel_vehicles]):
    st.warning("Select at least one option in every sidebar filter.")
    st.stop()

conds, params = [], []
for col, vals in [
    ("strftime('%Y-%m', s.shipment_dt)", sel_months),
    ("dl.status", sel_status),
    ("w.name", sel_wh),
    ("r.route_type", sel_route),
    ("d.name", sel_drivers),
    ("v.vehicle_type", sel_vehicles)
]:
    conds.append(f"{col} IN ({','.join(['?'] * len(vals))})")
    params.extend(vals)

params = tuple(params)
BASE = "FROM shipments s INNER JOIN warehouses w ON s.warehouse_id = w.warehouse_id INNER JOIN drivers d ON s.driver_id = d.driver_id INNER JOIN vehicles v ON s.vehicle_id = v.vehicle_id INNER JOIN routes r ON s.route_id = r.route_id INNER JOIN deliveries dl ON s.shipment_id = dl.shipment_id LEFT JOIN feedback f ON dl.delivery_id = f.delivery_id WHERE " + " AND ".join(conds)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Business Overview", "Delivery Analysis", "Driver Performance", "Vehicle & Route Analysis", "Customer Feedback", "SQL Queries"])

with tab1:
    st.header("Business Overview")
    q1 = f"SELECT COUNT(DISTINCT s.shipment_id) AS total_shipments, COUNT(DISTINCT dl.delivery_id) AS total_deliveries, ROUND(COALESCE(AVG(dl.delay_hours), 0.0), 2) AS avg_delay_hours, ROUND(COALESCE(AVG(CASE WHEN f.rating BETWEEN 1 AND 5 THEN f.rating END), 0.0), 2) AS avg_rating, ROUND(COALESCE(SUM(CASE WHEN LOWER(dl.status) LIKE '%deliver%' AND COALESCE(dl.delay_hours, 0) <= 0 THEN 1.0 ELSE 0.0 END) / NULLIF(COUNT(DISTINCT dl.delivery_id), 0) * 100.0, 0.0), 2) AS success_rate {BASE};"
    kpi = run_sql(q1, params).iloc[0]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Shipments", f"{int(kpi['total_shipments']):,}")
    c2.metric("Total Deliveries", f"{int(kpi['total_deliveries']):,}")
    c3.metric("Average Delay Hours", f"{kpi['avg_delay_hours']:.2f} hrs")
    c4.metric("Average Rating", f"{kpi['avg_rating']:.2f} / 5.0")
    c5.metric("Delivery Success Rate", f"{kpi['success_rate']:.2f}%")

with tab2:
    st.header("Delivery Analysis")
    col1, col2 = st.columns(2)
    q2_status = f"SELECT dl.status AS delivery_status, COUNT(DISTINCT dl.delivery_id) AS count {BASE} GROUP BY dl.status;"
    col1.plotly_chart(px.pie(run_sql(q2_status, params), names="delivery_status", values="count", hole=0.4, title="Delivery Status Distribution"), use_container_width=True)

    q2_route = f"WITH RouteDelays AS (SELECT r.route_type, dl.delay_hours {BASE}) SELECT route_type, ROUND(AVG(delay_hours), 2) AS avg_delay_hours FROM RouteDelays GROUP BY route_type ORDER BY avg_delay_hours DESC;"
    col2.plotly_chart(px.bar(run_sql(q2_route, params), x="route_type", y="avg_delay_hours", color="route_type", text_auto=True, title="Average Delay by Route Type"), use_container_width=True)

    col3, col4 = st.columns(2)
    q2_month = f"WITH MonthlyTrend AS (SELECT strftime('%Y-%m', dl.actual_dt) AS month, COUNT(DISTINCT dl.delivery_id) AS deliveries, ROUND(AVG(dl.delay_hours), 2) AS avg_delay {BASE} AND dl.actual_dt IS NOT NULL AND dl.actual_dt != 'Unknown' GROUP BY month) SELECT month, deliveries, avg_delay, ROUND(avg_delay - LAG(avg_delay) OVER (ORDER BY month), 2) AS mom_diff FROM MonthlyTrend ORDER BY month;"
    col3.plotly_chart(px.line(run_sql(q2_month, params), x="month", y="deliveries", markers=True, title="Monthly Delivery Trends"), use_container_width=True)

    q2_wh = f"SELECT w.name AS warehouse, ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours {BASE} GROUP BY w.name ORDER BY avg_delay_hours DESC;"
    col4.plotly_chart(px.bar(run_sql(q2_wh, params), x="warehouse", y="avg_delay_hours", text_auto=True, title="Average Delay by Warehouse"), use_container_width=True)

with tab3:
    st.header("Driver Performance")
    col5, col6 = st.columns(2)
    q3_top = f"WITH DriverRank AS (SELECT d.name AS driver_name, d.experience, ROUND(AVG(COALESCE(f.rating, d.rating)), 2) AS avg_rating, COUNT(DISTINCT s.shipment_id) AS trips {BASE} GROUP BY d.driver_id, d.name, d.experience HAVING COUNT(DISTINCT s.shipment_id) >= 1) SELECT RANK() OVER (ORDER BY avg_rating DESC, trips DESC) AS rank, driver_name, experience, trips, avg_rating FROM DriverRank LIMIT 10;"
    col5.subheader("Top 10 Drivers by Rating")
    col5.dataframe(run_sql(q3_top, params), use_container_width=True, hide_index=True)

    q3_exp = f"SELECT CASE WHEN d.experience <= 2 THEN '1. Junior (<=2 yrs)' WHEN d.experience <= 5 THEN '2. Mid (2-5 yrs)' WHEN d.experience <= 10 THEN '3. Senior (5-10 yrs)' ELSE '4. Expert (>10 yrs)' END AS experience_level, ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours {BASE} GROUP BY experience_level ORDER BY experience_level;"
    col6.plotly_chart(px.bar(run_sql(q3_exp, params), x="experience_level", y="avg_delay_hours", color="experience_level", text_auto=True, title="Driver Experience vs Avg Delay Hours"), use_container_width=True)

    q3_work = f"SELECT d.name AS driver_name, COUNT(DISTINCT s.shipment_id) AS total_shipments {BASE} GROUP BY d.name ORDER BY total_shipments DESC;"
    st.plotly_chart(px.histogram(run_sql(q3_work, params), x="total_shipments", nbins=15, title="Driver Workload Distribution (Shipments per Driver)"), use_container_width=True)

with tab4:
    st.header("Vehicle & Route Analysis")
    col7, col8 = st.columns(2)
    q4_veh = f"SELECT v.vehicle_type, COUNT(DISTINCT s.shipment_id) AS trips, ROUND(AVG((s.weight_kg / NULLIF(v.capacity_kg, 0)) * 100.0), 2) AS avg_utilization_pct {BASE} GROUP BY v.vehicle_type ORDER BY avg_utilization_pct DESC;"
    col7.plotly_chart(px.bar(run_sql(q4_veh, params), x="vehicle_type", y="avg_utilization_pct", color="vehicle_type", text_auto=True, title="Vehicle Capacity Utilization (%)"), use_container_width=True)

    q4_dist = f"SELECT CASE WHEN r.distance_km <= 300 THEN '1. Short (<=300 km)' WHEN r.distance_km <= 800 THEN '2. Medium (301-800 km)' WHEN r.distance_km <= 1500 THEN '3. Long (801-1500 km)' ELSE '4. Very Long (>1500 km)' END AS distance_category, ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours {BASE} GROUP BY distance_category ORDER BY distance_category;"
    col8.plotly_chart(px.bar(run_sql(q4_dist, params), x="distance_category", y="avg_delay_hours", color="distance_category", text_auto=True, title="Distance Category vs Average Delay Hours"), use_container_width=True)

    q4_rcomp = f"SELECT r.route_id, r.origin_city, r.dest_city, r.route_type, r.distance_km, COUNT(DISTINCT s.shipment_id) AS shipments, ROUND(AVG(dl.delay_hours), 2) AS avg_delay_hours {BASE} GROUP BY r.route_id, r.origin_city, r.dest_city, r.route_type, r.distance_km ORDER BY avg_delay_hours DESC;"
    st.subheader("Route Performance Comparison")
    st.dataframe(run_sql(q4_rcomp, params), use_container_width=True, hide_index=True)

with tab5:
    st.header("Customer Feedback")
    col9, col10 = st.columns(2)
    q5_rdist = f"SELECT ROUND(f.rating, 0) AS rating, COUNT(DISTINCT f.feedback_id) AS count {BASE} AND f.rating BETWEEN 1 AND 5 GROUP BY ROUND(f.rating, 0) ORDER BY rating;"
    col9.plotly_chart(px.bar(run_sql(q5_rdist, params), x="rating", y="count", text_auto=True, title="Customer Rating Distribution"), use_container_width=True)

    q5_rstat = f"SELECT dl.status AS delivery_status, ROUND(AVG(f.rating), 2) AS avg_rating {BASE} AND f.rating BETWEEN 1 AND 5 GROUP BY dl.status ORDER BY avg_rating DESC;"
    col10.plotly_chart(px.bar(run_sql(q5_rstat, params), x="delivery_status", y="avg_rating", color="delivery_status", text_auto=True, title="Average Rating by Delivery Status"), use_container_width=True)

    q5_rtrend = f"SELECT strftime('%Y-%m', f.feedback_dt) AS month, ROUND(AVG(f.rating), 2) AS avg_rating {BASE} AND f.feedback_dt IS NOT NULL AND f.feedback_dt != 'Unknown' AND f.rating BETWEEN 1 AND 5 GROUP BY month ORDER BY month;"
    st.plotly_chart(px.line(run_sql(q5_rtrend, params), x="month", y="avg_rating", markers=True, title="Rating Trends Over Time"), use_container_width=True)

with tab6:
    st.header("10 Key SQL Queries Used in LogiTrack")
    queries = {
        "1. Overall Delivery Performance": q1,
        "2. Average Delay by Route Type (CTE)": q2_route,
    }