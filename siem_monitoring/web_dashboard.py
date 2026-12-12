"""
SIEM-агент: РЕАЛЬНЫЙ сбор метрик с узлов по HTTP + детекция аномалий
по фактическим данным (latency, ошибки, CPU, размер payload).
"""
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
import sqlite3, threading, time, os, json
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE, '..', 'templates'))
app.config['SECRET_KEY'] = 'siem'
socketio = SocketIO(app, cors_allowed_origins="*")

DB_PATH = os.path.join(BASE, "siem_real.db")

# Реальные узлы, которые опрашивает SIEM (тот же хост, разные порты)
NODES = [
    {"id": 1, "url": "http://127.0.0.1:5001", "os": "Linux"},
    {"id": 2, "url": "http://127.0.0.1:5002", "os": "Windows"},
    {"id": 3, "url": "http://127.0.0.1:5003", "os": "Byzantine"},
    {"id": 4, "url": "http://127.0.0.1:5004", "os": "MCU"},
    {"id": 5, "url": "http://127.0.0.1:5005", "os": "FPGA"},
]

# Пороги аномалий (реальные, не выдуманные)
LATENCY_WARN_MS = 200      # рост задержки → деградация
LATENCY_CRIT_MS = 500      # критическая задержка → DoS-эффект
ERROR_RATE_CRIT = 0.10     # >10% ошибок
PAYLOAD_CRIT = 10000       # огромный payload → попытка Crypto-DoS


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS node_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT DEFAULT (datetime('now')),
        node_id INTEGER, os_type TEXT,
        req_count INTEGER, error_count INTEGER, rejected_count INTEGER,
        avg_latency_ms REAL, max_latency_ms REAL,
        cpu_percent REAL, memory_mb REAL, max_payload INTEGER,
        anomaly INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS security_incidents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT DEFAULT (datetime('now')),
        severity TEXT, attack_vector TEXT, node_id INTEGER, description TEXT
    );
    CREATE VIEW IF NOT EXISTS v_node_risk AS
    SELECT node_id, os_type,
           ROUND(AVG(avg_latency_ms),1) AS avg_lat,
           ROUND(MAX(max_latency_ms),1) AS peak_lat,
           SUM(error_count) AS errors,
           SUM(anomaly) AS anomalies
    FROM node_metrics GROUP BY node_id, os_type;
    """)
    conn.commit(); conn.close()


def fetch_metrics(url):
    try:
        with urllib.request.urlopen(url + "/metrics", timeout=2) as r:
            return json.loads(r.read())
    except Exception:
        return None


def evaluate(m, prev):
    """Возвращает (is_anomaly, [(severity, vector, desc), ...]) по РЕАЛЬНЫМ данным."""
    incidents = []
    if not m:
        return True, [("CRITICAL", "AVAILABILITY", "Узел недоступен — отказ сети или DoS")]

    if m["avg_latency_ms"] > LATENCY_CRIT_MS:
        incidents.append(("CRITICAL", "CRYPTO_DOS",
            f"Средняя задержка {m['avg_latency_ms']} мс > {LATENCY_CRIT_MS} — "
            f"перегрузка гомоморфного шифрования (DoS-эффект)"))
    elif m["avg_latency_ms"] > LATENCY_WARN_MS:
        incidents.append(("HIGH", "DEGRADATION",
            f"Рост задержки до {m['avg_latency_ms']} мс — деградация узла"))

    if m["max_payload"] > PAYLOAD_CRIT:
        incidents.append(("CRITICAL", "CRYPTO_DOS",
            f"Payload {m['max_payload']} B > {PAYLOAD_CRIT} — попытка "
            f"Algorithmic Complexity Attack на Paillier"))

    total = m["req_count"] or 1
    err_rate = m["error_count"] / total
    if err_rate > ERROR_RATE_CRIT and m["req_count"] > 20:
        incidents.append(("HIGH", "BYZANTINE",
            f"Доля ошибок {err_rate*100:.0f}% — византийское поведение узла"))

    if m["cpu_percent"] > 85:
        incidents.append(("HIGH", "RESOURCE_EXHAUSTION",
            f"CPU узла {m['cpu_percent']}% — исчерпание ресурсов"))

    return bool(incidents), incidents


def poller():
    prev = {}
    while True:
        conn = sqlite3.connect(DB_PATH)
        for node in NODES:
            m = fetch_metrics(node["url"])
            if m is None:
                conn.execute(
                    "INSERT INTO security_incidents (severity,attack_vector,node_id,description) "
                    "VALUES ('CRITICAL','AVAILABILITY',?,?)",
                    (node["id"], f"Узел {node['id']} ({node['os']}) не отвечает на /metrics"))
                conn.commit(); continue

            is_anom, incidents = evaluate(m, prev.get(node["id"]))
            conn.execute(
                "INSERT INTO node_metrics (node_id,os_type,req_count,error_count,"
                "rejected_count,avg_latency_ms,max_latency_ms,cpu_percent,memory_mb,"
                "max_payload,anomaly) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (node["id"], node["os"], m["req_count"], m["error_count"],
                 m["rejected_count"], m["avg_latency_ms"], m["max_latency_ms"],
                 m["cpu_percent"], m["memory_mb"], m["max_payload"], int(is_anom)))
            for sev, vec, desc in incidents:
                conn.execute(
                    "INSERT INTO security_incidents (severity,attack_vector,node_id,description) "
                    "VALUES (?,?,?,?)", (sev, vec, node["id"], desc))
            prev[node["id"]] = m
        conn.commit(); conn.close()
        time.sleep(2)


@app.route('/')
def index():
    return render_template('dashboard.html')


@app.route('/api/metrics')
def api_metrics():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM v_node_risk ORDER BY peak_lat DESC")]
    conn.close(); return jsonify(rows)


@app.route('/api/incidents')
def api_incidents():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM security_incidents ORDER BY ts DESC LIMIT 20")]
    conn.close(); return jsonify(rows)


@app.route('/api/ingest', methods=['POST'])
def api_ingest():
    """Прямой приём событий от узлов (push-модель, опционально)."""
    data = request.get_json(force=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO security_incidents (severity,attack_vector,node_id,description) "
        "VALUES (?,?,?,?)",
        (data.get("severity","MEDIUM"), data.get("vector","GENERIC"),
         data.get("node_id"), data.get("desc","")))
    conn.commit(); conn.close()
    return jsonify({"ok": True})


if __name__ == '__main__':
    init_db()
    threading.Thread(target=poller, daemon=True).start()
    print("🌐 SIEM (реальный поллер): http://0.0.0.0:8080")
    socketio.run(app, host='0.0.0.0', port=8080, debug=False)
