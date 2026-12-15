# 🔐 Hybrid PQC Threshold Homomorphic Cryptosystem

Гибридная постквантовая пороговая гомоморфная криптосистема с доказуемой безопасностью в модели активного адаптивного квантового противника.

## 🎯 Возможности

- Постквантовая криптография (Kyber512 / ML-KEM)
- Гомоморфное шифрование (Paillier, аддитивное)
- Пороговая схема Шамира с интерполяцией Лагранжа в GF(2^127-1)
- Византийская отказоустойчивость (t=3 из n=5)
- Аппаратный ускоритель NTT на Verilog для FPGA
- Формальная верификация протокола на TLA+/TLC
- SIEM-мониторинг с детекцией аномалий в реальном времени
- Реальный пентест-стенд (Ubuntu + Kali Linux)

## 🔐 Криптографическая архитектура

Система использует **три независимых криптографических слоя**, каждый решает свою задачу:

┌─────────────────────────────────────────────────────────────┐
│  Слой 1: Защита каналов (Kyber512 / ML-KEM)                 │
│  Назначение: обмен симметричными ключами между узлами       │
│  Роль: защита от квантового противника на сетевом уровне    │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  Слой 2: Вычисления (Paillier FHE)                          │
│  Назначение: гомоморфное шифрование данных                  │
│  Свойство: Enc(a) + Enc(b) = Enc(a+b)                       │
│  Роль: вычисления над зашифрованными данными                │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  Слой 3: Управление ключами (Shamir Secret Sharing)         │
│  Назначение: разделение мастер-ключа на n долей             │
│  Порог: t=3 из n=5 (любые 3 доли восстанавливают ключ)      │
│  Поле: GF(p), где p = 2^127-1 (простое число Мерсенна)      │
│  Роль: отсутствие единой точки отказа                       │
└─────────────────────────────────────────────────────────────┘


**Как это работает вместе:**
1. Координатор шифрует данные публичным ключом Paillier
2. Каждый узел хранит свою долю мастер-ключа расшифровки (Shamir)
3. Для расшифровки результата нужно собрать t=3 долей от разных узлов
4. Каналы между узлами защищены Kyber KEM (в production-версии)

**Модель противника:** активный адаптивный, может компрометировать до f=2 узлов из n=5.

## 🏗 Архитектура

Система состоит из 5 гетерогенных узлов (Linux, Windows, MCU, FPGA, ASIC), координатора и SIEM-дашборда. Узлы общаются по HTTP, обмениваются долями Шамира и выполняют гомоморфные вычисления. SIEM опрашивает метрики `/metrics` каждые 2 секунды и детектирует аномалии (рост latency, ошибки, большой payload, высокий CPU).

## 🚀 Быстрый старт

### Установка

```bash
git clone https://github.com/YOUR_USERNAME/hybrid-pqc-th-fhe.git
cd hybrid-pqc-th-fhe

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Для TLA+ (опционально)
wget https://github.com/tlaplus/tlaplus/releases/download/v1.8.0/tla2tools.jar
sudo apt install -y default-jre iverilog
```

### Запуск системы

```bash
# 5 узлов распределённой сети
python3 distributed_net/real_node.py 1 5001 &
python3 distributed_net/real_node.py 2 5002 &
python3 distributed_net/real_node.py 3 5003 byzantine &
python3 distributed_net/real_node.py 4 5004 "" mcu &
python3 distributed_net/real_node.py 5 5005 &

# SIEM-дашборд
python3 siem_monitoring/web_dashboard.py
```

Откройте браузер: http://localhost:8080

### Проверка

```bash
curl http://localhost:5001/health
curl http://localhost:5004/metrics | python3 -m json.tool
```

## 🧪 Тестирование

### Формальная верификация TLA+

```bash
cd formal_verification
java -jar ../tla2tools.jar ThresholdDecryption.tla
```

Результат: `Model checking completed. No error has been found.` (4415 состояний, 0 ошибок)

### Аппаратная симуляция Verilog

```bash
cd hw_accel
iverilog -o ntt_sim fpga_ntt.v ntt_testbench.v
vvp ntt_sim
```

### Нагрузочное тестирование

```bash
echo '{"value": 42}' > payload.json
ab -n 10000 -c 100 -p payload.json -T application/json http://localhost:5004/compute
```

Результат: ~117 req/sec, max latency 1353 мс. SIEM автоматически фиксирует инциденты DEGRADATION.

### Пентест с Kali Linux

```bash
# Сканирование
nmap -sV -p 5001-5005,8080 192.168.56.101

# HTTP Flood
ab -n 5000 -c 80 -p payload.json -T application/json http://192.168.56.101:5004/compute
```

## 📁 Структура проекта

```
hybrid_pq_th_fhe/
├── crypto_core/           # Крипто-ядро (PQC + FHE + Shamir)
├── distributed_net/       # Распределённая сеть (BFT)
├── hw_accel/              # Verilog для FPGA
├── formal_verification/   # TLA+ спецификация
├── siem_monitoring/       # SIEM + дашборд
├── templates/             # HTML шаблоны
├── coordinator.py         # Координатор
├── main.py                # Демо-скрипт
└── requirements.txt       # Зависимости
```

## 📚 Документация

Полная документация проекта доступна в папке [docs/](docs/):

- [Введение и актуальность](docs/01-introduction.md)
- [Архитектура системы](docs/02-architecture.md)
- [Установка и настройка](docs/03-installation.md)
- [Запуск системы](docs/04-usage.md)
- [Описание модулей](docs/05-modules.md)
- [Тестирование и результаты](docs/06-testing.md)
- [Атаки и пентест](docs/07-attacks.md)
- [Формальная верификация TLA+](docs/08-tla-verification.md)
- [Заключение](docs/09-conclusion.md)

## 📝 Лицензия

MIT License. См. файл [LICENSE](LICENSE).
