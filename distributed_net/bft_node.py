import asyncio
import random
import time

class ByzantineNode:
    def __init__(self, node_id, is_byzantine=False, is_mcu=False):
        self.id = node_id
        self.is_byzantine = is_byzantine
        self.is_mcu = is_mcu  # Эмуляция энергозависимого MCU (задержки, лимит памяти)
        self.state = "IDLE"

    async def process_crypto_request(self, data):
        if self.is_mcu:
            await asyncio.sleep(random.uniform(0.5, 2.0)) # Имитация медленного MCU
            if random.random() < 0.1: # Кибер-физический сбой (перезагрузка)
                print(f"[MCU-{self.id}] Power failure! Rebooting...")
                return None 

        if self.is_byzantine:
            # Византийский узел возвращает мусор или задерживает ответ
            if random.random() < 0.5:
                return b"BYZANTINE_GARBAGE"
            await asyncio.sleep(5.0) # Задержка (нарушение частичной синхронности)

        # Честный узел выполняет гомоморфное сложение и пороговое шифрование
        return f"VALID_PARTIAL_DECRYPTION_{self.id}".encode()

async def run_distributed_computation():
    nodes = [
        ByzantineNode(1), ByzantineNode(2), ByzantineNode(3, is_byzantine=True), 
        ByzantineNode(4, is_mcu=True), ByzantineNode(5)
    ]
    
    tasks = [node.process_crypto_request(b"encrypted_data") for node in nodes]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    valid_results = [r for r in results if r and b"GARBAGE" not in r]
    print(f"Собрано валидных долей: {len(valid_results)} из {len(nodes)}")

# asyncio.run(run_distributed_computation())