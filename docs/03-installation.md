# 3. Установка и настройка

## Системные требования

### Минимальные

- **ОС**: Ubuntu 22.04+ / Debian 11+ / аналогичный Linux
- **Python**: 3.10+
- **RAM**: 4 GB
- **Диск**: 2 GB свободного места

### Для полной функциональности

- **Java Runtime Environment** (для TLA+)
- **Icarus Verilog** (для симуляции FPGA)
- **Kali Linux** (для тестирования безопасности, опционально)

## Пошаговая установка

### Шаг 1: Клонирование репозитория

```bash
git clone https://github.com/afoor07/hybrid-pqc-th-fhe.git
cd hybrid-pqc-th-fhe
```

### Шаг 2: Установка системных зависимостей (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3.12-venv python3-pip default-jre iverilog
```

### Шаг 3: Создание виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
```

### Шаг 4: Установка Python-зависимостей

```bash
pip install -r requirements.txt
```

Содержимое `requirements.txt`:

```
pycryptodome>=3.20.0
phe>=1.5.0
aiohttp>=3.14.0
flask>=3.1.0
flask-socketio>=5.7.0
psutil>=5.9.0
```

### Шаг 5: Скачивание TLA+ Tools (опционально)

```bash
wget https://github.com/tlaplus/tlaplus/releases/download/v1.8.0/tla2tools.jar
```

### Шаг 6: Проверка установки

```bash
# Проверка Python-пакетов
pip list | grep -E "(pycrypto|phe|aiohttp|flask|psutil)"

# Проверка Java
java -version

# Проверка Verilog
iverilog -V
```

## Настройка сети (для пентеста)

Если вы хотите провести реальные атаки с Kali Linux:

### 1. Настройка VirtualBox

Для обеих VM (Ubuntu и Kali):
- **Settings → Network → Adapter 2**
- **Attached to**: Host-Only Adapter
- **Name**: vboxnet0

### 2. Настройка IP-адресов

**На Ubuntu:**
```bash
sudo ip addr add 192.168.56.101/24 dev enp0s8
sudo ip link set enp0s8 up
```

**На Kali:**
```bash
sudo ip addr add 192.168.56.102/24 dev eth0
sudo ip link set eth0 up
```

### 3. Проверка связи

```bash
# С Ubuntu
ping -c 3 192.168.56.102

# С Kali
ping -c 3 192.168.56.101
```

### 4. Настройка firewall на Ubuntu

```bash
sudo iptables -P INPUT ACCEPT
sudo iptables -F
sudo iptables -A INPUT -s 192.168.56.0/24 -p tcp --dport 5001:5005 -j ACCEPT
sudo iptables -A INPUT -s 192.168.56.0/24 -p tcp --dport 8080 -j ACCEPT
sudo iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
```

## Устранение неполадок

### Ошибка: `externally-managed-environment`

Используйте виртуальное окружение:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Ошибка: `ModuleNotFoundError: No module named 'Crypto'`

```bash
pip install pycryptodome
```

### Ошибка: `Connection timed out` при подключении с Kali

Проверьте firewall и убедитесь, что серверы слушают `0.0.0.0`:
```bash
ss -tlnp | grep 5001
# Должно быть: 0.0.0.0:5001, а не 127.0.0.1:5001
```
