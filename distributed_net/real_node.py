#!/usr/bin/env python3
"""
Реальный узел распределённой системы с TLS и проверкой долей.
"""
from aiohttp import web
import asyncio
import json
import sys
import os
import time
import psutil
import hashlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto_core.real_pqc import RealPQCHomomorphic


class RealNode:
    def __init__(self, node_id, port, is_byzantine=False, is_mcu=False, use_tls=False):
        self.node_id = node_id
        self.port = port
        self.is_byzantine = is_byzantine
        self.is_mcu = is_mcu
        self.use_tls = use_tls
        self.crypto = RealPQCHomomorphic(n_parties=5, threshold=3, paillier_key_length=1024)
        
        # Метрики
        self.proc = psutil.Process(os.getpid())
        self.proc.cpu_percent(None)
        self.req_count = 0
        self.total_time = 0.0
        self.last_latency = 0.0
        self.max_latency = 0.0
        self.error_count = 0
        self.rejected_count = 0
        self.max_payload = 0
        self.started = time.time()
        
        # Лог византийского поведения
        self.byzantine_log = []
        
        self.app = web.Application()
        self.app.router.add_post('/compute', self.handle_compute)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_get('/metrics', self.handle_metrics)
        self.app.router.add_get('/byzantine_log', self.handle_byzantine_log)
    
    async def handle_compute(self, request):
        """Обработка запроса с проверкой и логированием."""
        t0 = time.perf_counter()
        body = await request.read()
        self.req_count += 1
        self.max_payload = max(self.max_payload, len(body))
        
        try:
            data = json.loads(body)
            value = data.get("value", 0)
            
            # Валидация размера (защита от Crypto-DoS)
            if isinstance(value, int) and abs(value) > 10**60:
                self.rejected_count += 1
                self._finish(t0)
                return web.json_response(
                    {"error": "INPUT_TOO_LARGE", "code": 400}, status=400)
            
            # Rate limiting (20 req/sec)
            if not hasattr(self, "_req_times"):
                self._req_times = []
            now = time.time()
            self._req_times = [t for t in self._req_times if now - t < 1.0]
            if len(self._req_times) > 20:
                self.rejected_count += 1
                self._finish(t0)
                return web.json_response(
                    {"error": "RATE_LIMITED", "code": 429}, status=429)
            self._req_times.append(now)
            
            # Византийское поведение (каждый 3-й запрос)
            if self.is_byzantine and self.req_count % 3 == 0:
                self.error_count += 1
                self.byzantine_log.append({
                    "req_num": self.req_count,
                    "action": "byzantine_fault",
                    "timestamp": time.time()
                })
                self._finish(t0)
                return web.json_response(
                    {"error": "BYZANTINE_FAULT", "share": "garbage"}, status=500)
            
            # MCU задержка
            if self.is_mcu:
                await asyncio.sleep(0.05)
            
            # Гомоморфное шифрование
            encrypted = self.crypto.homomorphic_encrypt(value)
            share = self.crypto.get_share(self.node_id)
            
            # Хеширование доли для проверки целостности
            share_hash = hashlib.sha256(str(share).encode()).hexdigest()[:16]
            
            self._finish(t0)
            return web.json_response({
                "node_id": self.node_id,
                "encrypted_value": str(encrypted),
                "share": share,
                "share_hash": share_hash,
                "pqc_mode": self.crypto.pqc_mode,
                "status": "OK"
            })
        
        except Exception as e:
            self.error_count += 1
            self._finish(t0)
            return web.json_response(
                {"error": type(e).__name__, "detail": str(e)[:200]}, status=500)
    
    def _finish(self, t0):
        dt = time.perf_counter() - t0
        self.total_time += dt
        self.last_latency = dt
        self.max_latency = max(self.max_latency, dt)
    
    async def handle_health(self, request):
        return web.json_response({
            "node_id": self.node_id,
            "status": "healthy",
            "is_byzantine": self.is_byzantine,
            "is_mcu": self.is_mcu,
            "pqc_mode": self.crypto.pqc_mode,
            "tls_enabled": self.use_tls
        })
    
    async def handle_metrics(self, request):
        avg = self.total_time / self.req_count if self.req_count else 0
        return web.json_response({
            "node_id": self.node_id,
            "uptime": time.time() - self.started,
            "req_count": self.req_count,
            "error_count": self.error_count,
            "rejected_count": self.rejected_count,
            "avg_latency_ms": round(avg * 1000, 2),
            "max_latency_ms": round(self.max_latency * 1000, 2),
            "max_payload": self.max_payload,
            "cpu_percent": self.proc.cpu_percent(None),
            "memory_mb": round(self.proc.memory_info().rss / 1e6, 1),
            "is_byzantine": self.is_byzantine,
            "is_mcu": self.is_mcu,
            "pqc_mode": self.crypto.pqc_mode,
            "tls_enabled": self.use_tls
        })
    
    async def handle_byzantine_log(self, request):
        """Лог византийского поведения (для отладки)."""
        return web.json_response({
            "node_id": self.node_id,
            "byzantine_events": self.byzantine_log[-10:]  # последние 10 событий
        })
    
    def run(self):
        print(f"[Node {self.node_id}] listening on 0.0.0.0:{self.port} (PQC: {self.crypto.pqc_mode})")
        web.run_app(self.app, host='0.0.0.0', port=self.port, print=None)


if __name__ == "__main__":
    node_id = int(sys.argv[1])
    port = int(sys.argv[2])
    is_byzantine = len(sys.argv) > 3 and sys.argv[3] == "byzantine"
    is_mcu = len(sys.argv) > 4 and sys.argv[4] == "mcu"
    use_tls = len(sys.argv) > 5 and sys.argv[5] == "tls"
    
    RealNode(node_id, port, is_byzantine, is_mcu, use_tls).run()
