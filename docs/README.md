# 📚 Документация проекта

Полная документация гибридной постквантовой пороговой гомоморфной криптосистемы.

## 📖 Содержание

1. [Введение и актуальность](01-introduction.md)
2. [Архитектура системы](02-architecture.md)
3. [Установка и настройка](03-installation.md)
4. [Запуск системы](04-usage.md)
5. [Описание модулей](05-modules.md)
6. [Тестирование и результаты](06-testing.md)
7. [Атаки и пентест](07-attacks.md)
8. [Формальная верификация TLA+](08-tla-verification.md)
9. [Заключение](09-conclusion.md)

## 🚀 Быстрый старт

```bash
# Клонирование
git clone https://github.com/afoor07/hybrid-pqc-th-fhe.git
cd hybrid-pqc-th-fhe

# Установка
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Запуск
python3 distributed_net/real_node.py 1 5001 &
python3 distributed_net/real_node.py 2 5002 &
python3 distributed_net/real_node.py 3 5003 byzantine &
python3 distributed_net/real_node.py 4 5004 "" mcu &
python3 distributed_net/real_node.py 5 5005 &
python3 siem_monitoring/web_dashboard.py
```

Откройте: http://localhost:8080

## 📊 Ключевые результаты

| Тест | Метрика | Результат |
|------|---------|-----------|
| TLA+ верификация | Состояния | 4415 проверено, 0 ошибок |
| Verilog симуляция | Время | 3.095 мс (N=16) |
| Нагрузочный тест | RPS | 117 req/sec |
| Нагрузочный тест | Max latency | 1353 мс |
| Сетевое сканирование | Порты | 6 open (5001-5005, 8080) |

## 📄 Лицензия

[MIT License](../LICENSE)
