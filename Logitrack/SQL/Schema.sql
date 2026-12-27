CREATE TABLE warehouses (
    warehouse_id TEXT PRIMARY KEY,
    name TEXT,
    city TEXT,
    state TEXT,
    capacity REAL
);

CREATE TABLE drivers (
    driver_id TEXT PRIMARY KEY,
    name TEXT,
    experience REAL,
    rating REAL,
    join_date TEXT
);

CREATE TABLE vehicles (
    vehicle_id TEXT PRIMARY KEY,
    vehicle_type TEXT,
    capacity_kg REAL,
    fuel_type TEXT,
    status TEXT
);

CREATE TABLE routes (
    route_id TEXT PRIMARY KEY,
    origin_city TEXT,
    dest_city TEXT,
    distance_km REAL,
    route_type TEXT
);

CREATE TABLE shipments (
    shipment_id TEXT PRIMARY KEY,
    warehouse_id TEXT,
    driver_id TEXT,
    vehicle_id TEXT,
    route_id TEXT,
    shipment_dt TEXT,
    weight_kg REAL,
    priority TEXT,
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id),
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id),
    FOREIGN KEY (route_id) REFERENCES routes(route_id)
);

CREATE TABLE deliveries (
    delivery_id TEXT PRIMARY KEY,
    shipment_id TEXT,
    actual_dt TEXT,
    status TEXT,
    delay_hours REAL,
    FOREIGN KEY (shipment_id) REFERENCES shipments(shipment_id)
);

CREATE TABLE feedback (
    feedback_id TEXT PRIMARY KEY,
    delivery_id TEXT,
    rating REAL,
    comment TEXT,
    feedback_dt TEXT,
    FOREIGN KEY (delivery_id) REFERENCES deliveries(delivery_id)
);
