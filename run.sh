#!/usr/bin/env bash
# Запуск всей системы одной командой
set -euo pipefail

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  Hybrid PQC Threshold FHE — запуск                            ║"
echo "╚════════════════════════════════════════════════════════════════╝"

# Активация venv (если есть)
if [ -f venv/bin/activate ]; then
    source venv/bin/activate
fi

# Очистка старых процессов
pkill -f "real_node.py" 2>/dev/null || true
pkill -f "web_dashboard.py" 2>/dev/null || true
sleep 1

echo ""
echo "[1/3] Запуск 5 узлов..."
python3 distributed_net/real_node.py 1 5001 > node1.log 2>&1 &
python3 distributed_net/real_node.py 2 5002 > node2.log 2>&1 &
python3 distributed_net/real_node.py 3 5003 byzantine > node3.log 2>&1 &
python3 distributed_net/real_node.py 4 5004 "" mcu > node4.log 2>&1 &
python3 distributed_net/real_node.py 5 5005 > node5.log 2>&1 &

echo "✓ Узлы запущены (PID: $!)"
sleep 3

echo ""
echo "[2/3] Проверка здоровья..."
for port in 5001 5002 5003 5004 5005; do
    if curl -sf "http://localhost:$port/health" > /dev/null 2>&1; then
        echo "  ✓ Node on :$port — healthy"
    else
        echo "  ✗ Node on :$port — failed"
    fi
done

echo ""
echo "[3/3] Запуск SIEM-дашборда..."
echo "🌐 Открой: http://localhost:8080"
python3 siem_monitoring/web_dashboard.py
