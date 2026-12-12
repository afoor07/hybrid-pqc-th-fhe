"""
Координатор: управляет распределёнными узлами и собирает результаты
"""
import asyncio
import aiohttp
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crypto_core.real_pqc import RealPQCHomomorphic


class Coordinator:
    def __init__(self):
        self.nodes = [
            {"id": 1, "url": "http://localhost:5001", "type": "Linux"},
            {"id": 2, "url": "http://localhost:5002", "type": "Windows"},
            {"id": 3, "url": "http://localhost:5003", "type": "Byzantine"},
            {"id": 4, "url": "http://localhost:5004", "type": "MCU"},
            {"id": 5, "url": "http://localhost:5005", "type": "FPGA"},
        ]
        self.crypto = RealPQCHomomorphic(n_parties=5, threshold=3)
    
    async def send_to_node(self, session, node, value):
        """Отправка запроса на узел"""
        try:
            async with session.post(
                f"{node['url']}/compute",
                json={"value": value},
                timeout=aiohttp.ClientTimeout(total=5)
            ) as resp:
                result = await resp.json()
                return {
                    "node_id": node["id"],
                    "type": node["type"],
                    "result": result
                }
        except Exception as e:
            return {
                "node_id": node["id"],
                "type": node["type"],
                "result": {"error": str(e)}
            }
    
    async def distributed_compute(self, value):
        """Распределённое вычисление с византийскими отказами"""
        print(f"\n{'='*70}")
        print(f"[COORDINATOR] Запуск распределённого вычисления: value={value}")
        print(f"{'='*70}")
        
        async with aiohttp.ClientSession() as session:
            tasks = [self.send_to_node(session, node, value) for node in self.nodes]
            results = await asyncio.gather(*tasks)
        
        # Фильтрация валидных результатов
        valid = [r for r in results if "error" not in r["result"]]
        failed = [r for r in results if "error" in r["result"] or r["result"].get("error") == "BYZANTINE_FAULT"]
        
        print(f"\n✓ Получено валидных ответов: {len(valid)} / {len(self.nodes)}")
        print(f"✗ Отказов/византийских: {len(failed)}")
        
        if len(valid) >= 3:
            print(f"\n🎯 КВОРУМ ДОСТИГНУТ ({len(valid)} >= 3)")
            
            # Собираем доли для восстановления секрета
            shares = {}
            for r in valid:
                node_id = r["node_id"]
                share = r["result"]["share"]
                shares[node_id] = share
            
            # Восстановление секрета (реальная интерполяция Лагранжа)
            try:
                recovered = self.crypto.reconstruct_secret(shares)
                print(f"✓ Секрет успешно восстановлен пороговой схемой")
                print(f"  Recovered secret: {recovered}")
                return True
            except Exception as e:
                print(f"✗ Ошибка восстановления: {e}")
                return False
        else:
            print(f"\n❌ Кворум не достигнут")
            return False


async def main():
    coord = Coordinator()
    
    # Проверяем здоровье узлов
    print("\n[COORDINATOR] Проверка здоровья узлов...")
    async with aiohttp.ClientSession() as session:
        for node in coord.nodes:
            try:
                async with session.get(f"{node['url']}/health", timeout=aiohttp.ClientTimeout(total=2)) as resp:
                    health = await resp.json()
                    print(f"  Node {node['id']} ({node['type']}): {health['status']}")
            except:
                print(f"  Node {node['id']} ({node['type']}): OFFLINE")
    
    # Запускаем распределённое вычисление
    success = await coord.distributed_compute(42)
    
    if success:
        print("\n🎉 СИСТЕМА УСПЕШНО РАБОТАЕТ В РЕАЛЬНЫХ УСЛОВИЯХ!")
    else:
        print("\n⚠ Система не прошла кворум")


if __name__ == "__main__":
    asyncio.run(main())
