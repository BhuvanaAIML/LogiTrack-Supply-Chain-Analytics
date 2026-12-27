# LogiTrack: Supply Chain & Logistics Performance Analytics

## Project Overview
LogiTrack is a data analytics project that tracks warehouse, driver, vehicle, route, and delivery performance across 7 connected datasets using Python, Pandas, SQLite, and Streamlit.

## What Was Done
1. **Data Cleaning (`notebooks/01_data_cleaning.ipynb`):** Loaded 7 raw CSV files, removed duplicate rows, filled missing numbers with the median, and cleaned text formatting.
2. **SQL Database (`sql/schema.sql`, `Data/logitrack.db`):** Stored all 7 cleaned tables in a SQLite database with primary and foreign keys.
3. **Feature Engineering (`notebooks/02_feature_engineering.ipynb`):** Joined the tables and created new columns (`delivery_days`, `is_delayed`, `weight_category`, `distance_category`, `experience_level`, and `vehicle_utilization_pct`).
4. **Exploratory Data Analysis (`notebooks/03_eda.ipynb`):** Checked averages, delay patterns, monthly trends, and correlations using Pandas and Matplotlib.
5. **Interactive Dashboard (`dashboard/app.py`, `sql/analysis_queries.sql`):** Built a 6-tab Streamlit web dashboard with 6 dynamic sidebar filters connected directly to SQLite.

## Key Business Insights
- **Delayed Deliveries Lower Ratings:** Delayed shipments get much lower customer ratings than on-time deliveries. Improving on-time delivery directly boosts customer satisfaction.
- **Route & Distance Delays:** Certain route types and longer distances have higher average delay hours and need better schedule planning.
- **Driver Experience Matters:** Junior drivers have more delays than Senior and Expert drivers, showing a need for extra training.
- **Vehicle Capacity Utilization:** Matching cargo weight to the right vehicle size prevents empty space and reduces transport costs.
