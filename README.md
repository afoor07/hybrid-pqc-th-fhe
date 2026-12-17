# Threshold Homomorphic Cryptosystem with PQC Key Transport

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![CI](https://github.com/afoor07/hybrid-pqc-th-fhe/actions/workflows/ci.yml/badge.svg)](https://github.com/afoor07/hybrid-pqc-th-fhe/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-passing-green.svg)](https://github.com/afoor07/hybrid-pqc-th-fhe/actions)

> ⚠️ **Честное предупреждение:** название историческое. Корректнее:
> **Classical Threshold FHE with PQC Key Transport**.
> Квантовую устойчивость даёт **только слой транспорта** (ML-KEM-512).
> Paillier FHE — классический, уязвим к Шору. Shamir — информационно-теоретический.

Инженерная демонстрация криптосистемы для конфиденциальных распределённых вычислений
с **параметризуемыми профилями безопасности** и **честной документацией ограничений**.

---

## 🔐 Криптографическая архитектура

```
Слой 1: ML-KEM-512 (Kyber512) — PQC KEM для транспорта ключей
        Квантовая стойкость: ✅ да (IND-CCA2)
        Статус: интегрирован через pqcrypto

Слой 2: Paillier — аддитивное FHE
        Квантовая стойкость: ❌ нет (уязвим к Шору)
        Ключ: 1024/2048/3072 бит (зависит от профиля)

Слой 3: Shamir t из n — разделение секрета в GF(p), p=2¹²⁷-1
        Квантовая стойкость: ✅ да (информационно-теоретическая)
        Параметры: настраиваемые (n, t, f)
```

## 🎯 Security Profiles

| Профиль | n | t | f | Paillier | BFT условие |
|---------|---|---|---|----------|-------------|
| **demo** | 5 | 3 | 1 | 1024-bit | 5 ≥ 4 ✓ |
| **standard** | 7 | 4 | 2 | 2048-bit | 7 ≥ 7 ✓ |
| **high** | 10 | 5 | 3 | 3072-bit | 10 ≥ 10 ✓ |

**Использование:**
```python
from crypto_core.real_pqc import RealPQCHomomorphic

# Demo (f=1)
demo = RealPQCHomomorphic(security_profile="demo")

# Standard (f=2, production-ready BFT)
std = RealPQCHomomorphic(security_profile="standard")

# High (f=3, максимальная устойчивость)
high = RealPQCHomomorphic(security_profile="high")
```

## 🛡 Mitigations против expert review замечаний

| Ограничение | Mitigation | Статус |
|-------------|-----------|--------|
| Paillier не PQ | Roadmap к BFV/CKKS (docs/pq_fhe_migration.md) | 📝 Документ |
| f=1 в demo | Security profiles: standard (f=2), high (f=3) | ✅ Реализовано |
| Timing attacks | Constant-time операции (crypto_core/constant_time.py) | ✅ Реализовано |
| Byzantine coordinator | Rotation + multi-sig (distributed_net/coordinator_protection.py) | ✅ Реализовано |
| Composition security | Informal argument (docs/composition_security.md) | 📝 Документ |

## 🚀 Быстрый старт

```bash
git clone https://github.com/afoor07/hybrid-pqc-th-fhe.git
cd hybrid-pq-th-fhe
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
make run
```

## 🧪 Тестирование

```bash
make test         # все unit-тесты
make tla          # TLA+ верификация
make verilog      # Verilog симуляция
python3 hw_accel/benchmark.py  # CPU vs FPGA
```

## 📁 Структура

```
hybrid_pq_th_fhe/
├── crypto_core/
│   ├── real_pqc.py              # Параметризованная криптосистема
│   ├── constant_time.py         # Timing attack mitigation
│   └── tls_setup.py             # TLS/mTLS заготовка
├── distributed_net/
│   ├── real_node.py             # HTTP-узлы
│   └── coordinator_protection.py # Coordinator rotation + multi-sig
├── hw_accel/                    # Verilog + benchmark
├── formal_verification/         # TLA+ (safety доказан)
├── siem_monitoring/             # SIEM дашборд
├── tests/                       # Unit-тесты
├── docs/                        # Документация + roadmaps
├── Makefile
└── README.md
```

## ⚠️ Честные ограничения

1. **Paillier не постквантовый** — уязвим к Шору. Roadmap: BFV/CKKS.
2. **Композиция слоёв** не доказана в UC framework — informal argument в docs/.
3. **TLA+** доказывает safety, не liveness (требует fairness).
4. **Verilog** — симуляция, не синтез на FPGA.
5. **GF(2¹²⁷-1)** даёт ~127 бит безопасности — рекомендуется ≥256.

## 📚 Документация

[docs/](docs/) — полная документация:
- [Введение](docs/01-introduction.md)
- [Архитектура](docs/02-architecture.md)
- [Установка](docs/03-installation.md)
- [Запуск](docs/04-usage.md)
- [Модули](docs/05-modules.md)
- [Тестирование](docs/06-testing.md)
- [Атаки](docs/07-attacks.md)
- [TLA+](docs/08-tla-verification.md)
- [Заключение](docs/09-conclusion.md)
- [PQ FHE Migration](docs/pq_fhe_migration.md) ← NEW
- [Composition Security](docs/composition_security.md) ← NEW

## 📝 Лицензия

MIT License

## 🎓 Автор

<<<<<<< HEAD
Учебно-исследовательский проект. Декабрь 2026.
=======
Учебно-исследовательский проект. Декабрь 2026
>>>>>>> 1f1ec44260b4f8c2a123388e45efb0949513a53a
