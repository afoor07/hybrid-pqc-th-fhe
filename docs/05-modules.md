# 5. Описание модулей

## 5.1. Крипто-ядро (`crypto_core/real_pqc.py`)

### Постквантовая криптография (PQC)

Используется алгоритм **ML-KEM-512 (Kyber512)** — стандарт NIST для защиты каналов связи.

```python
from pqcrypto.kem.ml_kem_512 import crypto_kem_keypair, crypto_kem_enc, crypto_kem_dec

# Генерация ключей
pk, sk = crypto_kem_keypair()

# Шифрование
shared_secret, ciphertext = crypto_kem_enc(pk)

# Расшифровка
shared_secret = crypto_kem_dec(ciphertext, sk)
```

**Характеристики:**
- Поле: GF(p), где p = 2^127-1 — простое число Мерсенна
- Характеристика поля: p (большое простое, НЕ характеристика 2)
- Выбор обусловлен эффективностью модульной арифметики
- Порог: t=3 из n=5
- Время восстановления: <1 мс
- Безопасность: информационно-теоретическая (при условии случайности коэффициентов)

### Гомоморфное шифрование (FHE)

Алгоритм **Paillier** с длиной ключа 512 бит обеспечивает аддитивное гомоморфное шифрование.

```python
from phe import paillier

# Генерация ключей
pub, priv = paillier.generate_paillier_keypair(n_length=512)

# Шифрование
encrypted = pub.encrypt(42)

# Гомоморфное сложение: Enc(a) + Enc(b) = Enc(a+b)
encrypted_sum = encrypted1 + encrypted2

# Расшифровка
result = priv.decrypt(encrypted_sum)  # 100
```

**Характеристики:**
- Длина ключа: 512 бит (для демо), 2048 бит (для продакшена)
- Время генерации ключей: 10-30 секунд
- Время шифрования: 5-10 мс
- Время сложения: <1 мс
- Размер шифротекста: 128 байт

### Пороговая схема Шамира

Секретный ключ разделяется на **n=5 долей** с порогом **t=3**.

```python
# Генерация долей
prime = 2**127 - 1  # Простое число Мерсенна
coeffs = [secret] + [random.randint(1, prime-1) for _ in range(t-1)]

shares = {}
for i in range(1, n+1):
    val = sum(c * pow(i, j, prime) for j, c in enumerate(coeffs)) % prime
    shares[i] = val

# Восстановление секрета (интерполяция Лагранжа)
secret = 0
for i, (xi, yi) in enumerate(shares.items()):
    num = 1
    den = 1
    for j, (xj, _) in enumerate(shares.items()):
        if i != j:
            num = (num * (-xj)) % prime
            den = (den * (xi - xj)) % prime
    lagrange_coeff = (num * pow(den, prime-2, prime)) % prime
    secret = (secret + yi * lagrange_coeff) % prime
```

**Характеристики:**
- Поле: GF(p), где p = 2^127-1 (простое число Мерсенна, характеристика p)
- Порог: t=3 из n=5
- Время восстановления: <1 мс
- Безопасность: информационно-теоретическая

## 5.2. Распределённая сеть (`distributed_net/real_node.py`)

### Архитектура узла

Каждый узел — это HTTP-сервер на базе **aiohttp**, слушающий порт 5001-5005.

```python
from aiohttp import web

class RealNode:
    def __init__(self, node_id, port, is_byzantine=False, is_mcu=False):
        self.app = web.Application()
        self.app.router.add_post('/compute', self.handle_compute)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_get('/metrics', self.handle_metrics)
```

### Endpoint'ы

#### GET /health

Проверка работоспособности узла.

**Ответ:**
```json
{
  "node_id": 1,
  "status": "healthy",
  "is_byzantine": false,
  "is_mcu": false
}
```

#### POST /compute

Выполнение гомоморфного шифрования и возврат доли Шамира.

**Запрос:**
```json
{"value": 42}
```

**Ответ:**
```json
{
  "node_id": 1,
  "encrypted_value": "EncryptedNumber(...)",
  "share": 123456789012345678901234567890,
  "status": "OK"
}
```

**Обработка ошибок:**
- `400 INPUT_TOO_LARGE` — размер числа превышает 10^60
- `429 RATE_LIMITED` — более 20 запросов в секунду
- `500 BYZANTINE_FAULT` — византийский узел (каждый 3-й запрос)

#### GET /metrics

Реальные метрики для SIEM.

**Ответ:**
```json
{
  "node_id": 4,
  "uptime": 123.45,
  "req_count": 1000,
  "error_count": 5,
  "avg_latency_ms": 85.3,
  "max_latency_ms": 1353,
  "cpu_percent": 45.2,
  "memory_mb": 52.1,
  "is_byzantine": false,
  "is_mcu": true
}
```

### Византийское поведение

Узел с флагом `is_byzantine=True` возвращает ошибку на каждый 3-й запрос:

```python
if self.is_byzantine and self.req_count % 3 == 0:
    return web.json_response(
        {"error": "BYZANTINE_FAULT", "share": "garbage"},
        status=500
    )
```

### Имитация MCU

Узел с флагом `is_mcu=True` добавляет задержку 50 мс:

```python
if self.is_mcu:
    await asyncio.sleep(0.05)
```

## 5.3. Аппаратный ускоритель (`hw_accel/fpga_ntt.v`)

### Verilog-модуль NTT

Реализует умножение полиномов в кольце Z_q[x]/(x^N+1).

```verilog
module poly_multiplier #(
    parameter N = 16,
    parameter W = 16
)(
    input  wire clk,
    input  wire rst,
    input  wire start,
    input  wire [N*W-1:0] poly_a_flat,
    input  wire [N*W-1:0] poly_b_flat,
    output reg  [N*W-1:0] poly_res_flat,
    output reg  done
);
```

**Характеристики:**
- Размер полинома: N=16 (демо), N=256/1024/4096 (продакшен)
- Разрядность коэффициентов: W=16 бит
- Тактовая частота: 100 MHz
- Время умножения: ~3 мс (N=16)

### Конечный автомат (FSM)

Модуль использует 5 состояний:

1. **IDLE** — ожидание запуска
2. **INIT** — инициализация результата
3. **COMPUTE** — накопление произведения
4. **PACK** — упаковка результата
5. **DONE** — завершение

## 5.4. Формальная верификация (`formal_verification/`)

### Спецификация TLA+

```tla
--------------------------- MODULE ThresholdDecryption ---------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Nodes, Threshold, FaultyNodes

VARIABLES messages, decrypted, faulty_behavior

Init ==
    /\ messages = {}
    /\ decrypted = FALSE
    /\ faulty_behavior = {}

Next ==
    \/ \E i \in Nodes : SendShare(i)
    \/ ByzantineFault
    \/ Decrypt

ThresholdInvariant ==
    decrypted => Cardinality(messages \ (FaultyNodes \cup faulty_behavior)) >= Threshold
=============================================================================
```

### Конфигурация TLC

```
INIT Init
NEXT Next
INVARIANT TypeOK
INVARIANT ThresholdInvariant
CONSTANTS
    Nodes = {n1, n2, n3, n4, n5}
    Threshold = 3
    FaultyNodes = {n3}
```

## 5.5. SIEM-мониторинг (`siem_monitoring/web_dashboard.py`)

### Архитектура

- **Backend**: Flask + SQLite
- **Frontend**: HTML + JavaScript (polling каждые 2 секунды)
- **Поллер**: фоновый поток, опрашивающий `/metrics` узлов

### Детекция аномалий

```python
def evaluate(m):
    incidents = []
    
    if m["avg_latency_ms"] > 500:
        incidents.append(("CRITICAL", "CRYPTO_DOS", ...))
    elif m["avg_latency_ms"] > 200:
        incidents.append(("HIGH", "DEGRADATION", ...))
    
    if m["max_payload"] > 10000:
        incidents.append(("CRITICAL", "ALGORITHMIC_COMPLEXITY", ...))
    
    if m["error_count"] / m["req_count"] > 0.10:
        incidents.append(("HIGH", "BYZANTINE", ...))
    
    return incidents
```

### База данных SQLite

Таблицы:
- `node_metrics` — временные ряды метрик
- `security_incidents` — зарегистрированные инциденты
- `v_node_risk` — представление для дашборда
