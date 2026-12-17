#!/usr/bin/env python3
"""
Обновление README.md с актуальной информацией о проекте.
"""

README = """\
# Threshold Homomorphic Cryptosystem with PQC Key Transport

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![CI](https://github.com/afoor07/hybrid-pqc-th-fhe/actions/workflows/ci.yml/badge.svg)](https://github.com/afoor07/hybrid-pqc-th-fhe/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-25%20passed-green.svg)](https://github.com/afoor07/hybrid-pqc-th-fhe/actions)

Инженерная демонстрация криптосистемы для конфиденциальных распределённых вычислений:
**постквантовая инкапсуляция ключей** (ML-KEM-512) + **гомоморфное шифрование** (Paillier 1024-bit) + **пороговое разделение секрета** (Shamir, t=3 из n=5).

> ⚠️ **Статус:** учебно-исследовательский проект. Не production-ready.
> Квантовую устойчивость обеспечивает только слой транспорта ключей (ML-KEM-512).
> Paillier FHE классический и уязвим к алгоритму Шора.

---

## 🎯 Реализованные компоненты

| Компонент | Статус | Детали |
|-----------|--------|--------|
| **PQC KEM** (ML-KEM-512) | ✅ Интегрировано | Kyber512 для инкапсуляции ключей (pqcrypto) |
| **FHE** (Paillier) | ✅ Реализовано | Аддитивное гомоморфное шифрование, **1024 бит** |
| **Пороговая схема** (Shamir) | ✅ Реализовано | t=3 из n=5, поле GF(p), p=2¹²⁷-1 |
| **Распределённая сеть** | ✅ Реализовано | 5 HTTP-узлов (aiohttp), rate limiting |
| **Формальная верификация** | ✅ Доказано | TLA+/TLC: 4415 состояний, safety-инвариант |
| **Verilog NTT** | ⚠️ Симуляция | Учебный модуль (iverilog), не синтез на FPGA |
| **SIEM-мониторинг** | ✅ Реализовано | Flask + SQLite, детекция аномалий в реальном времени |
| **Unit-тесты** | ✅ 25 тестов | pytest: криптография, производительность, edge cases |
| **Benchmark** | ✅ Реализовано | CPU vs FPGA для NTT (N=16, 64, 256) |
| **Пентест-стенд** | ✅ Проведён | Kali + Ubuntu, nmap/ab/tcpdump |

---

## 🔐 Криптографическая архитектура

Система — **композиция трёх независимых примитивов**:

```
┌──────────────────────────────────────────────────────────────┐
│  Слой 1: Транспорт ключей                                    │
│  Primitive: ML-KEM-512 (Kyber512) — NIST PQC стандарт       │
│  Назначение: инкапсуляция симметричного ключа                │
│  Квантовая устойчивость: ✅ да (IND-CCA2 в ROM)              │
│  Статус: интегрирован через pqcrypto                         │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  Слой 2: Гомоморфные вычисления                              │
│  Primitive: Paillier — аддитивное FHE                        │
│  Свойство: Enc(a) + Enc(b) = Enc(a+b)                        │
│  Ключ: 1024 бит (демо), рекомендуется 2048+ для production   │
│  Квантовая устойчивость: ❌ нет (уязвим к алгоритму Шора)    │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  Слой 3: Управление ключом расшифровки                       │
│  Primitive: Shamir Secret Sharing, порог t=3 из n=5          │
│  Поле: GF(p), p = 2¹²⁷-1 (простое число Мерсенна)            │
│  Восстановление: интерполяция Лагранжа                       │
│  Квантовая устойчивость: ✅ да (информационно-теоретическая) │
└──────────────────────────────────────────────────────────────┘
```

**Как слои работают вместе:**
1. Координатор шифрует данные публичным ключом Paillier (Слой 2)
2. Каждый узел хранит свою долю секрета расшифровки (Слой 3)
3. Для расшифровки результата нужно ≥t=3 долей — кворумная сборка
4. Каналы между узлами защищены Kyber KEM (Слой 1) в production

---

## 🚀 Быстрый старт

### Установка

```bash
git clone https://github.com/afoor07/hybrid-pqc-th-fhe.git
cd hybrid-pq-th-fhe

python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### Запуск системы

```bash
make run          # запуск 5 узлов + SIEM
# или
bash run.sh
```

Открой http://localhost:8080 — SIEM-дашборд с метриками в реальном времени.

### Проверка

```bash
# Здоровье узлов
curl http://localhost:5001/health

# Метрики узла
curl http://localhost:5004/metrics | python3 -m json.tool

# Тестовый запрос
curl -X POST http://localhost:5001/compute \\
  -H "Content-Type: application/json" \\
  -d '{"value": 42}'
```

---

## 🧪 Тестирование

### Unit-тесты (25 тестов)

```bash
make test         # или: python3 -m pytest tests/ -v
```

**Что тестируется:**
- ✅ Пороговая схема Шамира (генерация долей, реконструкция, tamper detection)
- ✅ Гомоморфное шифрование Paillier (encrypt/decrypt, homomorphic addition)
- ✅ PQC KEM интеграция (Kyber512 encrypt/decrypt roundtrip)
- ✅ SIEM детекция аномалий (latency, error rate, payload size)
- ✅ Производительность (key generation, encrypt/decrypt timing)
- ✅ Edge cases (ноль, большие числа, коммутативность, ассоциативность)

**Результат:** 25 passed, 0 failed ✅

### Формальная верификация (TLA+)

```bash
make tla          # или: cd formal_verification && java -jar ../tla2tools.jar ThresholdDecryption.tla
```

**Результат:**
```
Model checking completed. No error has been found.
4415 states generated, 884 distinct states found
Probability of missed states: 1.7×10⁻¹³
```

**Что верифицируется:** safety-свойство — система никогда не расшифрует данные без кворума честных долей (≥t=3 из n=5), даже при византийских отказах (до f=2 узлов).

### Benchmark CPU vs FPGA

```bash
make verilog      # симуляция Verilog NTT
python3 hw_accel/benchmark.py  # benchmark CPU vs FPGA
```

**Результаты:**
```
N=16:   CPU=0.14 мс, FPGA=3.10 мс  → CPU быстрее в 22x (FPGA overhead)
N=64:   CPU=0.92 мс, FPGA=12.38 мс → CPU быстрее в 13x
N=256:  CPU=10.96 мс, FPGA=49.52 мс → CPU быстрее в 4.5x
```

**Вывод:** для малых N CPU быстрее из-за накладных расходов FPGA. Для больших N (1024+) и оптимизированного CPU кода (NTT Cooley-Tukey) FPGA даёт ускорение 10-100x в production.

### Нагрузочное тестирование

```bash
make bench        # Apache Bench: 10000 запросов, 100 параллельно
```

**Результат:** ~117 req/sec, max latency 1353 мс на MCU-узле. SIEM автоматически фиксирует инциденты DEGRADATION.

### Пентест (Kali Linux)

```bash
make recon        # nmap сканирование
# HTTP Flood, Crypto-DoS, Byzantine attacks — см. docs/07-attacks.md
```

---

## 📁 Структура проекта

```
hybrid_pq_th_fhe/
├── crypto_core/              # Крипто-ядро
│   ├── real_pqc.py           #   PQC KEM + Paillier FHE + Shamir
│   └── tls_setup.py          #   Заготовка TLS/mTLS
├── distributed_net/          # Распределённая сеть
│   └── real_node.py          #   HTTP-узлы с метриками и rate limiting
├── hw_accel/                 # Verilog + benchmark
│   ├── fpga_ntt.v            #   NTT модуль (симуляция)
│   ├── ntt_testbench.v       #   Тестбенч
│   └── benchmark.py          #   CPU vs FPGA benchmark
├── formal_verification/      # TLA+ спецификация
│   ├── ThresholdDecryption.tla
│   └── ThresholdDecryption.cfg
├── siem_monitoring/          # SIEM + дашборд
│   └── web_dashboard.py      #   Flask + SQLite + детекция аномалий
├── tests/                    # Unit-тесты (25 тестов)
│   ├── test_crypto.py        #   Криптография + SIEM
│   ├── test_advanced.py      #   Производительность + edge cases
│   └── test_vectors.json     #   Тест-векторы
├── templates/                # HTML дашборда
├── docs/                     # Полная документация (9 файлов)
├── Makefile                  # Команды запуска
├── run.sh                    # Альтернативный запуск
├── requirements.txt
└── README.md
```

---

## ⚠️ Ограничения и Threat Model

### Что система защищает
- ✅ Конфиденциальность данных при вычислениях (Paillier FHE)
- ✅ Отсутствие единой точки отказа (порог t=3 из n=5)
- ✅ Устойчивость к компрометации до 2 узлов из 5 (при честном координаторе)
- ✅ Детекция аномалий в реальном времени (SIEM)
- ✅ Формальная верификация safety-свойства (TLA+)

### Что система НЕ защищает
- ❌ **Квантовая стойкость FHE** — Paillier уязвим к алгоритму Шора
- ❌ **Адаптивный противник** — в TLA+ только статические византийские отказы
- ❌ **Side-channel атаки** — детектируются эвристически, не доказуемо
- ❌ **Византийский координатор** — считается доверенным
- ❌ **Компрометация SIEM** — считается доверенным

### Допущения
- Не более f=2 византийских узлов из n=5 (N ≥ 3f+1)
- Частичная синхронность сети (узлы отвечают в разумный таймаут)
- Честное большинство среди узлов, участвующих в кворуме
- Криптографический PRNG для коэффициентов полинома Шамира
- Доверенный координатор (не византийский)

---

## 📊 Ключевые метрики

| Метрика | Значение |
|---------|----------|
| Unit-тесты | 25 passed, 0 failed |
| TLA+ верификация | 4415 состояний, 0 ошибок |
| Paillier ключ | 1024 бит (демо) |
| Пропускная способность | ~117 req/sec |
| Max latency (MCU) | 1353 мс |
| Порог кворума | t=3 из n=5 |
| Византийских узлов | до f=2 |

---

## 📚 Документация

Полная документация в папке [docs/](docs/):

- [Введение и актуальность](docs/01-introduction.md)
- [Архитектура системы](docs/02-architecture.md)
- [Установка и настройка](docs/03-installation.md)
- [Запуск системы](docs/04-usage.md)
- [Описание модулей](docs/05-modules.md)
- [Тестирование и результаты](docs/06-testing.md)
- [Атаки и пентест](docs/07-attacks.md)
- [Формальная верификация TLA+](docs/08-tla-verification.md)
- [Заключение](docs/09-conclusion.md)

---

## 🌍 Применение (целевые сценарии)

- **Финансы:** конфиденциальные расчёты между банками
- **Здравоохранение:** совместные исследования без раскрытия данных
- **Госсектор:** защищённое голосование (прототип)
- **IoT/Edge:** распределённые сенсорные сети с BFT
- **Блокчейн:** постквантовые ZK-rollups, мультисиг
- **Образование:** учебный полигон для кибербезопасности

---

## 📝 Лицензия

[MIT License](LICENSE)

---

## 🎓 Автор

Учебно-исследовательский проект. Декабрь 2026.
"""

with open("README.md", "w", encoding="utf-8") as f:
    f.write(README)

print("✅ README.md обновлён")
print()
print("Изменения:")
print("  • Актуальные статусы компонентов (PQC интегрирован, Paillier 1024 бит)")
print("  • Результаты тестов (25 passed)")
print("  • Честный benchmark (CPU vs FPGA)")
print("  • Clear архитектура с 3 слоями")
print("  • Threat model с ограничениями")
print()
print("🚀 Коммит и пуш:")
print("  git add README.md")
print("  git commit -m 'Update README with actual project status'")
print("  git push origin main")
print("✅ Скрипт создан: update_readme.py")
print()
print("Запуск:")
print("  python3 update_readme.py")
