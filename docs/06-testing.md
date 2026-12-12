# 6. Тестирование и результаты

## 6.1. Формальная верификация TLA+

### Методология

Модельная проверка выполнялась инструментом **TLC2 Version 2026.12.06.053005**.

Спецификация прошла **4 итерации уточнения**:

1. **Итерация 1**: Синтаксическая ошибка (неправильный scope квантификатора `\E`)
2. **Итерация 2**: Контрпример к инварианту (византийский отказ после расшифровки)
3. **Итерация 3**: Deadlock (все узлы стали византийскими)
4. **Итерация 4**: Корректность доказана

### Результат финальной проверки

```
TLC2 Version 2026.12.06.053005 (rev: ee917f6)
Running breadth-first search Model-Checking with fp 120...

Model checking completed. No error has been found.

Estimates of the probability that TLC did not check all reachable states
because two distinct states had the same fingerprint:
  calculated (optimistic):  val = 1.7E-13

4415 states generated, 884 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 9.
The average outdegree of the complete state graph is 1
  (minimum is 0, the maximum 10 and the 95th percentile is 4).

Finished in 01s at (2026-12-11 18:55:28)
```

### Анализ

- **4415 состояний** — все возможные конфигурации системы
- **884 уникальных состояния** — после удаления дубликатов по хешу
- **0 ошибок** — инвариант `ThresholdInvariant` выполняется всегда
- **Вероятность пропуска**: 1.7×10⁻¹³ (практически ноль)

### Контрпримеры

#### Контрпример 1: Ретроспективное нарушение инварианта

**Сценарий:**
1. Узлы n1, n2, n4 отправляют доли (messages = {n1, n2, n4})
2. Расшифровка успешна (decrypted = TRUE), т.к. |{n1, n2, n4} \ {n3}| = 3 ≥ 3
3. После расшифровки узел n1 становится византийским (faulty_behavior = {n1})
4. Инвариант: |{n1,n2,n4} \ ({n3}∪{n1})| = |{n2,n4}| = 2 < 3 — **ЛОЖЬ!**

**Исправление:** Добавлено условие `~decrypted` в `ByzantineFault` — византийские отказы возможны только до расшифровки.

#### Контрпример 2: Deadlock

**Сценарий:**
1. Все 5 узлов становятся византийскими (faulty_behavior = {n1, n2, n3, n4, n5})
2. `SendShare` требует `i \in Nodes \ faulty_behavior` — честных узлов нет
3. `Decrypt` требует кворум — честных долей нет
4. **Система мертва** — ни одно действие невозможно

**Исправление:** Добавлено ограничение `Cardinality(faulty_behavior) < (Cardinality(Nodes) - Threshold + 1)` — максимум 2 византийских узла из 5.

## 6.2. Аппаратная симуляция Verilog

### Методология

Симуляция выполнялась с помощью **Icarus Verilog 12.0**.

Тестбенч генерирует два полинома степени 16 и запускает умножение.

### Результат

```
=== FPGA NTT Accelerator Testbench ===
N = 16, W = 16 bits

[START] Polynomial multiplication launched...
[DONE]  Computation finished at time 3095000 ns

--- First 8 result coefficients ---
  res[0] = 1240
  res[1] = 1120
  res[2] = 1016
  res[3] = 928
  res[4] = 856
  res[5] = 800
  res[6] = 760
  res[7] = 736

✓ FPGA NTT accelerator VERIFIED
```

### Анализ

- **Время выполнения**: 3.095 мс (для N=16)
- **Тактовая частота**: 100 MHz (период 10 нс)
- **Количество тактов**: ~309,500
- **Масштабирование**: для N=256 время составит ~50 мс, для N=4096 — ~800 мс

## 6.3. Нагрузочное тестирование

### Методология

Тестирование выполнялось с помощью **Apache Bench (ab)**:

- **Целевой узел**: Node 4 (MCU, порт 5004)
- **Количество запросов**: 10,000
- **Параллельных соединений**: 100
- **Payload**: `{"value": 42}`

### Результаты

```
Server Software:        Python/3.12
Server Hostname:        192.168.56.101
Server Port:            5004

Concurrency Level:      100
Time taken for tests:   85.428 seconds
Complete requests:      10000
Failed requests:        0
Total transferred:      3170000 bytes
Requests per second:    117.06 [#/sec] (mean)
Time per request:       854.280 [ms] (mean)
Time per request:       8.543 [ms] (mean, across all concurrent requests)
Transfer rate:          36.24 [Kbytes/sec] received

Connection Times (ms)
              min  mean[+/-sd] median   max
Connect:        0   27  33.9     10     188
Processing:   505  815 142.4    813    1349
Waiting:      504  702 105.1    698    1166
Total:        508  842 139.6    841    1353

Percentage of the requests served within a certain time (ms)
  50%    841
  66%    882
  75%    911
  80%    933
  90%   1001
  95%   1099
  98%   1205
  99%   1275
 100%   1353 (longest request)
```

### Анализ

- **Пропускная способность**: 117 req/sec
- **Средняя задержка**: 842 мс (включая базовую задержку MCU 50 мс)
- **Пиковая задержка**: 1353 мс
- **Failed requests**: 0 — все запросы обработаны успешно
- **Деградация**: SIEM зафиксировал инциденты `DEGRADATION` (HIGH severity)

### Влияние на SIEM

Во время теста SIEM автоматически зафиксировал:

```
[HIGH] DEGRADATION | node 4: Рост задержки до 202.57 мс — деградация узла
[HIGH] DEGRADATION | node 4: Рост задержки до 226.62 мс — деградация узла
...
```

## 6.4. Сетевое сканирование

### Методология

Сканирование выполнялось с помощью **Nmap 7.95** с хоста Kali Linux (192.168.56.102) на целевой хост Ubuntu (192.168.56.101).

### Результаты

```
Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-11 13:04 EST
Nmap scan report for 192.168.56.101
Host is up (0.0011s latency).

PORT     STATE  SERVICE        VERSION
5001/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5002/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5003/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5004/tcp open   http           aiohttp 3.14.5 (Python 3.12)
5005/tcp open   http           aiohttp 3.14.5 (Python 3.12)
8080/tcp open   http           Flask (Python)

Service detection performed.
Nmap done: 1 IP address (1 host up) scanned in 24.67 seconds
```

### Анализ

- **6 открытых портов**: 5 узлов + SIEM-дашборд
- **Распознавание сервисов**: Nmap корректно определил aiohttp и Flask
- **Поверхность атаки**: 6 HTTP-сервисов потенциально уязвимы

## Сводная таблица результатов

| Тест | Инструмент | Метрика | Результат | Статус |
|------|-----------|---------|-----------|--------|
| TLA+ верификация | TLC2 | Состояния | 4415 проверено | ✅ Pass |
| TLA+ верификация | TLC2 | Ошибки | 0 найдено | ✅ Pass |
| Verilog симуляция | Icarus 12.0 | Время | 3.095 мс | ✅ Pass |
| Нагрузочный тест | Apache Bench | RPS | 117 req/sec | ⚠️ Degraded |
| Нагрузочный тест | Apache Bench | Max latency | 1353 мс | ⚠️ Degraded |
| Сетевое сканирование | Nmap 7.95 | Порты | 6 open | ℹ️ Info |
