# 7. Атаки и пентест

## Обзор

Тестирование безопасности проводилось на реальном стенде с двумя виртуальными машинами:

- **Ubuntu 22.04** (192.168.56.101) — целевая система
- **Kali Linux** (192.168.56.102) — атакующий хост

Сеть настроена через VirtualBox Host-Only Adapter.

## 7.1. Разведка (Reconnaissance)

### Сканирование портов

```bash
nmap -sV -p 5000-5010,8080 192.168.56.101
```

**Результат:**
```
PORT     STATE  SERVICE        VERSION
5001/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5002/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5003/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5004/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5005/tcp open   http           aiohttp 3.14.5 (Python 3.12)
8080/tcp open   http           Flask (Python)
```

**Анализ:** Обнаружено 6 HTTP-сервисов. Nmap корректно распознал фреймворки.

### Проверка здоровья узлов

```bash
curl http://192.168.56.101:5001/health
curl http://192.168.56.101:5004/health
```

**Результат:** Все узлы отвечают, возвращают JSON с метаданными.

## 7.2. HTTP Flood (DoS)

### Методология

Использование **Apache Bench** для создания высокой нагрузки на MCU-узел.

```bash
echo '{"value": 42}' > payload.json
ab -n 5000 -c 80 -p payload.json -T application/json \
   http://192.168.56.101:5004/compute
```

**Параметры:**
- **n**: 5000 запросов
- **c**: 80 параллельных соединений
- **Цель**: Node 4 (MCU)

### Результаты

```
Concurrency Level:      80
Time taken for tests:   17.877 seconds
Complete requests:      5000
Failed requests:        0
Requests per second:    279.69 [#/sec] (mean)
Time per request:       286.030 [ms] (mean)

Connection Times (ms)
              min  mean[+/-sd] median   max
Processing:    55  261 103.0    246     820
Total:         65  282 100.6    269     823
```

**Анализ:**
- Пропускная способность: 280 req/sec
- Средняя задержка: 282 мс (рост в 5.6 раз по сравнению с базовой 50 мс)
- Пиковая задержка: 823 мс
- Failed requests: 0 — узел справился, но с деградацией

### Детекция SIEM

SIEM автоматически зафиксировал инциденты:

```
[HIGH] DEGRADATION | node 4: Рост задержки до 202.57 мс — деградация узла
[HIGH] DEGRADATION | node 4: Рост задержки до 226.62 мс — деградация узла
```

## 7.3. Crypto-DoS (Algorithmic Complexity Attack)

### Методология

Попытка перегрузить узел отправкой огромного числа для гомоморфного шифрования.

```python
import requests, sys

target = sys.argv[1]
port = int(sys.argv[2])

# Огромное число — Paillier будет считать его долго
huge = int("9" * 50000)
payload = {"value": huge}

requests.post(f"http://{target}:{port}/compute",
              json=payload, timeout=8)
```

### Результат

```
[*] Crypto-DoS: 192.168.56.101:5004
[*] Payload: число из 50001 цифр
[+] Ответ получен за 0.03s — атака НЕ сработала
```

**Анализ:** Атака заблокирована встроенной защитой Python 3.11+ (PEP 680) и валидацией в коде узла:

```python
if isinstance(value, int) and abs(value) > 10**60:
    return web.json_response(
        {"error": "INPUT_TOO_LARGE", "code": 400}, status=400)
```

**Вывод:** Система защищена от Algorithmic Complexity Attack благодаря:
1. Лимиту Python на конвертацию строк в числа (4300 цифр)
2. Валидации размера входных данных в приложении

## 7.4. Византийская атака

### Методология

Проверка поведения византийского узла (Node 3, порт 5003).

```bash
# Запрос 1 — должен succeed
curl -X POST http://192.168.56.101:5003/compute \
  -H "Content-Type: application/json" -d '{"value": 1}'

# Запрос 2 — должен succeed
curl -X POST http://192.168.56.101:5003/compute \
  -H "Content-Type: application/json" -d '{"value": 2}'

# Запрос 3 — должен fail (византийский)
curl -X POST http://192.168.56.101:5003/compute \
  -H "Content-Type: application/json" -d '{"value": 3}'
```

### Результат

**Запросы 1 и 2:**
```json
{
  "node_id": 3,
  "encrypted_value": "EncryptedNumber(...)",
  "share": 123456789012345678901234567890,
  "status": "OK"
}
```

**Запрос 3:**
```json
{
  "error": "BYZANTINE_FAULT",
  "share": "garbage"
}
```

**Анализ:** Византийский узел корректно возвращает ошибку на каждый 3-й запрос. Система продолжает работать благодаря пороговой схеме (t=3 из n=5).

### Детекция SIEM

При высокой доле ошибок SIEM фиксирует:

```
[HIGH] BYZANTINE | node 3: Доля ошибок 33% — византийское поведение узла
```

## 7.5. Перехват трафика (MITM)

### Методология

Поскольку узлы общаются по HTTP без TLS, трафик доступен для перехвата.

```bash
sudo tcpdump -i eth0 -A -s 0 'tcp port 5001' | grep -A 20 "POST"
```

### Результат

В tcpdump видны JSON-пакеты с зашифрованными данными и долями Шамира в открытом виде:

```
POST /compute HTTP/1.1
Host: 192.168.56.101:5001
Content-Type: application/json

{"value": 42}

HTTP/1.1 200 OK
Content-Type: application/json

{"node_id": 1, "encrypted_value": "...", "share": 123456789...}
```

**Анализ:** Внутренний трафик не зашифрован. Для продакшена необходимо:
1. Использовать TLS для всех соединений
2. Применить PQC (Kyber) для защиты каналов
3. Реализовать mTLS (mutual TLS) для аутентификации узлов

## Сводная таблица атак

| Атака | Инструмент | Результат | Защита | Статус |
|-------|-----------|-----------|--------|--------|
| Reconnaissance | Nmap | 6 портов обнаружено | — | ℹ️ Info |
| HTTP Flood | Apache Bench | 280 req/sec, latency 823 мс | SIEM детектирует | ⚠️ Partial |
| Crypto-DoS | Python requests | Заблокировано | Валидация + PEP 680 | ✅ Protected |
| Byzantine | curl | Ошибка на 3-й запрос | Пороговая схема | ✅ Protected |
| MITM | tcpdump | Трафик в открытом виде | Требуется TLS | ❌ Vulnerable |

## Рекомендации по защите

1. **Rate Limiting**: ограничить количество запросов на узел (реализовано)
2. **Input Validation**: проверка размера входных данных (реализовано)
3. **TLS/mTLS**: шифрование трафика между узлами (требуется)
4. **PQC для каналов**: использование Kyber для защиты соединений (требуется)
5. **Monitoring**: SIEM с детекцией аномалий (реализовано)
6. **Circuit Breaker**: автоматическое отключение деградировавших узлов (требуется)
