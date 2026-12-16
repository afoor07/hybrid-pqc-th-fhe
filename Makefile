.PHONY: help run test bench tla verilog clean lint

help:
	@echo "Hybrid PQC Threshold FHE — команды:"
	@echo "  make run       — запуск системы (5 узлов + SIEM)"
	@echo "  make test      — unit-тесты + тест-векторы"
	@echo "  make bench     — нагрузочное тестирование (ab)"
	@echo "  make tla       — формальная верификация TLA+"
	@echo "  make verilog   — симуляция FPGA NTT"
	@echo "  make recon     — сетевое сканирование (nmap)"
	@echo "  make clean     — очистка артефактов"
	@echo "  make lint      — линтеры (flake8, black --check)"

run:
	@echo "[*] Запуск 5 узлов + SIEM..."
	@python3 distributed_net/real_node.py 1 5001 &
	@python3 distributed_net/real_node.py 2 5002 &
	@python3 distributed_net/real_node.py 3 5003 byzantine &
	@python3 distributed_net/real_node.py 4 5004 "" mcu &
	@python3 distributed_net/real_node.py 5 5005 &
	@sleep 3
	@python3 siem_monitoring/web_dashboard.py

test:
	@echo "[*] Запуск unit-тестов..."
	@python3 -m pytest tests/ -v

bench:
	@echo '{"value": 42}' > /tmp/payload.json
	@echo "[*] Нагрузочное тестирование: 10000 запросов, 100 параллельно..."
	@ab -n 10000 -c 100 -p /tmp/payload.json -T application/json \
	    http://localhost:5004/compute

tla:
	@echo "[*] Формальная верификация TLA+..."
	@cd formal_verification && java -jar ../tla2tools.jar ThresholdDecryption.tla

verilog:
	@echo "[*] Симуляция FPGA NTT..."
	@cd hw_accel && iverilog -o ntt_sim fpga_ntt.v ntt_testbench.v && vvp ntt_sim

recon:
	@echo "[*] Сетевое сканирование..."
	@nmap -sV -p 5001-5005,8080 localhost

clean:
	@echo "[*] Очистка артефактов..."
	@rm -f *.db siem_monitoring/*.db
	@rm -f *.log node*.log mitm_log.txt
	@rm -f hw_accel/ntt_sim hw_accel/*.vcd
	@rm -f /tmp/payload.json
	@rm -rf __pycache__ */__pycache__ .pytest_cache

lint:
	@echo "[*] Линтеры..."
	@flake8 crypto_core/ distributed_net/ siem_monitoring/ || true
	@black --check crypto_core/ distributed_net/ siem_monitoring/ || true
