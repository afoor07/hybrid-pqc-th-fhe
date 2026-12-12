-- SIEM schema (SQLite-совместимая версия)
-- Для PostgreSQL: INTEGER PRIMARY KEY AUTOINCREMENT -> SERIAL PRIMARY KEY

CREATE TABLE IF NOT EXISTS device_telemetry (
    event_id                INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp               TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    device_id               TEXT    NOT NULL,
    os_type                 TEXT    NOT NULL,   -- Windows | Linux | MCU | FPGA | ASIC
    cpu_load                REAL    DEFAULT 0,
    power_consumption_mw    REAL    NOT NULL,
    crypto_ops_count        INTEGER NOT NULL DEFAULT 0,
    is_side_channel_anomaly INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_telemetry_device ON device_telemetry(device_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_anomaly ON device_telemetry(is_side_channel_anomaly);

CREATE TABLE IF NOT EXISTS security_incidents (
    incident_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    severity      TEXT NOT NULL,   -- LOW | MEDIUM | HIGH | CRITICAL
    attack_vector TEXT NOT NULL,   -- CYBER_PHYSICAL | SIDE_CHANNEL | BYZANTINE
    device_id     TEXT,
    description   TEXT
);

CREATE INDEX IF NOT EXISTS idx_incidents_severity ON security_incidents(severity);

-- Представление для дашборда (пригодится в пояснительной записке)
CREATE VIEW IF NOT EXISTS v_device_risk AS
SELECT
    device_id,
    os_type,
    COUNT(*)                            AS samples,
    ROUND(AVG(power_consumption_mw), 2) AS avg_power_mw,
    ROUND(MAX(power_consumption_mw), 2) AS peak_power_mw,
    SUM(is_side_channel_anomaly)        AS anomalies
FROM device_telemetry
GROUP BY device_id, os_type;
