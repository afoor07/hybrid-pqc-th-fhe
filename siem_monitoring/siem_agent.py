"""
SIEM-агент: сбор телеметрии гетерогенных узлов и детекция
кибер-физических атак / утечек по побочным каналам.
"""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEMA = os.path.join(BASE_DIR, "schema.sql")

# Запасной DDL, если schema.sql не найден
_FALLBACK_DDL = """
CREATE TABLE IF NOT EXISTS device_telemetry (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    device_id TEXT NOT NULL,
    os_type TEXT NOT NULL,
    cpu_load REAL DEFAULT 0,
    power_consumption_mw REAL NOT NULL,
    crypto_ops_count INTEGER NOT NULL DEFAULT 0,
    is_side_channel_anomaly INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS security_incidents (
    incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    severity TEXT NOT NULL,
    attack_vector TEXT NOT NULL,
    device_id TEXT,
    description TEXT
);
"""


class SIEMAgent:
    # Порог аномального энергопотребления для MCU (мВт)
    POWER_THRESHOLD_MW = 150.0
    # Порог удельной мощности мВт/операцию (детектор DPA/SPA)
    POWER_PER_OP_THRESHOLD = 1.2

    def __init__(self, db_path="siem.db", schema_path=DEFAULT_SCHEMA, verbose=True):
        self.db_path = db_path
        self.verbose = verbose
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._init_schema(schema_path)

    def _init_schema(self, schema_path):
        if schema_path and os.path.isfile(schema_path):
            with open(schema_path, "r", encoding="utf-8") as f:
                self.conn.executescript(f.read())
        else:
            self.conn.executescript(_FALLBACK_DDL)
        self.conn.commit()

    def log_telemetry(self, device_id, os_type, power_mw, crypto_ops, cpu_load=0.0):
        """Записывает телеметрию, возвращает True при обнаружении аномалии."""
        power_per_op = power_mw / crypto_ops if crypto_ops else float("inf")
        is_anomaly = (
            power_mw > self.POWER_THRESHOLD_MW
            or power_per_op > self.POWER_PER_OP_THRESHOLD
        )

        self.cursor.execute(
            """INSERT INTO device_telemetry
               (device_id, os_type, cpu_load, power_consumption_mw,
                crypto_ops_count, is_side_channel_anomaly)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (device_id, os_type, cpu_load, power_mw, crypto_ops, int(is_anomaly)),
        )

        if is_anomaly:
            self._trigger_alert(device_id, power_mw, power_per_op)

        self.conn.commit()
        return is_anomaly

    def _trigger_alert(self, device_id, power_mw, power_per_op):
        if self.verbose:
            print(f"[CRITICAL SIEM ALERT] Cyber-physical anomaly on {device_id}! "
                  f"Power: {power_mw:.1f} mW ({power_per_op:.2f} mW/op)")
        self.cursor.execute(
            """INSERT INTO security_incidents
               (severity, attack_vector, device_id, description)
               VALUES (?, ?, ?, ?)""",
            ("CRITICAL", "CYBER_PHYSICAL", device_id,
             f"Power spike: {power_mw:.1f} mW, {power_per_op:.2f} mW/op. "
             f"Possible DPA/SPA attack, fault injection or hardware failure."),
        )

    def query(self, sql, params=()):
        return self.conn.execute(sql, params).fetchall()

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# ── Демо запускается ТОЛЬКО при прямом вызове файла, не при импорте ──
if __name__ == "__main__":
    with SIEMAgent("siem_standalone.db") as agent:
        for i in range(5):
            power = 50.0 if i != 2 else 250.0
            agent.log_telemetry(f"MCU_NODE_{i}", "MCU", power, 100)
        print("\nИнциденты:")
        for row in agent.query("SELECT * FROM security_incidents"):
            print(dict(row))
