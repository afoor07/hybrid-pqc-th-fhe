# 4. Запуск системы

## Быстрый запуск

### 1. Активация виртуального окружения

```bash
cd ~/hybrid_pq_th_fhe
source venv/bin/activate
```

### 2. Запуск узлов распределённой сети

```bash
# Узел 1 (Linux)
python3 distributed_net/real_node.py 1 5001 &

# Узел 2 (Windows)
python3 distributed_net/real_node.py 2 5002 &

# Узел 3 (Byzantine — возвращает ошибки)
python3 distributed_net/real_node.py 3 5003 byzantine &

# Узел 4 (MCU — медленный)
python3 distributed_net/real_node.py 4 5004 "" mcu &

# Узел 5 (FPGA)
python3 distributed_net/real_node.py 5 5005 &
```

Ожидаемый вывод:
```
[Node 1] listening on 0.0.0.0:5001
[Crypto] Генерация ключей Paillier (10-30 сек)...
[Crypto] ✓ Ключи Paillier сгенерированы
[Node 2] listening on 0.0.0.0:5002
...
```

### 3. Запуск SIEM-дашборда

```bash
python3 siem_monitoring/web_dashboard.py
```

Ожидаемый вывод:
```
🌐 SIEM (реальный поллер): http://0.0.0.0:8080
```

### 4. Открытие дашборда

Откройте браузер и перейдите по адресу:
- **http://localhost:8080** (с той же машины)
- **http://192.168.56.101:8080** (с Kali Linux)

## Проверка работоспособности

### Проверка здоровья узлов

```bash
curl http://localhost:5001/health
```

Ожидаемый ответ:
```json
{
  "node_id": 1,
  "status": "healthy",
  "is_byzantine": false,
  "is_mcu": false
}
```

### Проверка метрик

```bash
curl http://localhost:5004/metrics | python3 -m json.tool
```

Ожидаемый ответ:
```json
{
  "node_id": 4,
  "uptime": 123.45,
  "req_count": 0,
  "error_count": 0,
  "avg_latency_ms": 0,
  "max_latency_ms": 0,
  "cpu_percent": 0.5,
  "memory_mb": 45.2,
  "is_byzantine": false,
  "is_mcu": true
}
```

### Тестовый запрос на вычисление

```bash
curl -X POST http://localhost:5001/compute \
  -H "Content-Type: application/json" \
  -d '{"value": 42}'
```

Ожидаемый ответ:
```json
{
  "node_id": 1,
  "encrypted_value": "EncryptedNumber(...)",
  "share": 123456789012345678901234567890,
  "status": "OK"
}
```

## Остановка системы

```bash
# Остановка всех узлов
pkill -f "real_node.py"

# Остановка дашборда (Ctrl+C в терминале)
```

## Запуск демо-режима

Для быстрого демонстрации всех модулей без настройки сети:

```bash
python3 main.py
```

Этот скрипт запускает:
1. Крипто-ядро (генерация ключей, шифрование)
2. Распределённую сеть (симуляция 5 узлов)
3. SIEM-мониторинг (демо-данные)
