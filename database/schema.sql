CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target TEXT NOT NULL,
    scan_type TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT,
    status TEXT NOT NULL,
    configuration TEXT,
    summary TEXT
);

CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address TEXT NOT NULL,
    ipv6_address TEXT,
    mac_address TEXT,
    hostname TEXT,
    manufacturer TEXT,
    device_type TEXT,
    classification_confidence TEXT,
    custom_name TEXT,
    trusted INTEGER DEFAULT 0,
    trust_status TEXT,
    availability_status TEXT,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    last_available TEXT,
    last_status_change TEXT,
    discovery_source TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS ports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER,
    device_id INTEGER,
    target_ip TEXT,
    port_number INTEGER NOT NULL,
    protocol TEXT NOT NULL,
    state TEXT NOT NULL,
    service_name TEXT,
    response_time_ms REAL,
    last_checked TEXT NOT NULL,
    FOREIGN KEY(scan_id) REFERENCES scans(id),
    FOREIGN KEY(device_id) REFERENCES devices(id)
);

CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER,
    title TEXT NOT NULL,
    description TEXT,
    severity TEXT,
    confidence TEXT,
    evidence TEXT,
    recommendation TEXT,
    affected_target TEXT,
    category TEXT DEFAULT 'Other',
    source_module TEXT DEFAULT 'Unknown',
    first_detected TEXT,
    last_detected TEXT,
    status TEXT DEFAULT 'Active',
    created_at TEXT NOT NULL,
    FOREIGN KEY(scan_id) REFERENCES scans(id)
);

CREATE TABLE IF NOT EXISTS wifi_networks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ssid TEXT,
    bssid TEXT,
    security_protocol TEXT,
    frequency INTEGER,
    signal_strength INTEGER,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS wifi_security_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    network_id INTEGER,
    mfpc INTEGER,
    mfpr INTEGER,
    pmf_status TEXT,
    negotiated_pmf INTEGER,
    security_protocol TEXT,
    evidence_source TEXT,
    confidence TEXT,
    assessment_status TEXT,
    android_version TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(network_id) REFERENCES wifi_networks(id)
);

CREATE TABLE IF NOT EXISTS wifi_lab_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    access_point_model TEXT,
    manufacturer TEXT,
    firmware_version TEXT,
    security_mode TEXT,
    configured_pmf TEXT,
    client_device TEXT,
    android_version TEXT,
    expected_behavior TEXT,
    observed_behavior TEXT,
    router_logs TEXT,
    test_result TEXT,
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS device_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    description TEXT,
    previous_value TEXT,
    new_value TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(device_id) REFERENCES devices(id)
);

CREATE TABLE IF NOT EXISTS device_monitoring (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL,
    check_method TEXT NOT NULL,
    check_status TEXT NOT NULL,
    response_time REAL,
    checked_at TEXT NOT NULL,
    FOREIGN KEY(device_id) REFERENCES devices(id)
);

CREATE INDEX IF NOT EXISTS idx_device_events_device ON device_events(device_id);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_type TEXT NOT NULL,
    report_title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_path TEXT,
    related_scan_id INTEGER,
    status TEXT NOT NULL,
    file_size INTEGER DEFAULT 0,
    FOREIGN KEY(related_scan_id) REFERENCES scans(id)
);

CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at);
