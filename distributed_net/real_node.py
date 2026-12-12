"""
Реальный узел: считает настоящую телеметрию (latency, ошибки, CPU процесса).
Никакого random — только фактические замеры.
"""
from aiohttp import web
import asyncio
import json
import sys
import os
import time
import psutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto_core.real_pqc import RealPQCHomomorphic


class RealNode:
    def __init__(self, node_id, port, is_byzantine=False, is_mcu=False):
        self.node_id = node_id
        self.port = port
        self.is_byzantine = is_byzantine
        self.is_mcu = is_mcu
        self.crypto = RealPQCHomomorphic(n_parties=5, threshold=3)

        # ── РЕАЛЬНЫЕ метрики процесса ──
        self.proc = psutil.Process(os.getpid())
        self.proc.cpu_percent(None)          # инициализация счётчика
        self.req_count = 0                   # всего запросов
        self.total_time = 0.0                # суммарное время обработки
        self.last_latency = 0.0              # последняя задержка (сек)
        self.max_latency = 0.0               # пиковая задержка
        self.error_count = 0                 # 5xx и исключения
        self.rejected_count = 0              # 4xx (валидация, rate-limit)
        self.max_payload = 0                 # макс. размер тела запроса
        self.started = time.time()

        self.app = web.Application()
        self.app.router.add_post('/compute', self.handle_compute)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_get('/metrics', self.handle_metrics)

    async def handle_compute(self, request):
        """Реальный замер времени обработки + валидация."""
        t0 = time.perf_counter()
        body = await request.read()
        self.req_count += 1
        self.max_payload = max(self.max_payload, len(body))

        try:
            data = json.loads(body)
            value = data.get("value", 0)

            # ── РЕАЛЬНАЯ защита от Crypto-DoS (валидация размера) ──
            if isinstance(value, int) and abs(value) > 10**60:
                self.rejected_count += 1
                self._finish(t0)
                return web.json_response(
                    {"error": "INPUT_TOO_LARGE", "code": 400}, status=400)

            if self.is_mcu:
                await asyncio.sleep(0.05)      # реальная задержка MCU

            if self.is_byzantine:
                # детерминированно: каждый 3-й запрос — византийский мусор
                if self.req_count % 3 == 0:
                    self.error_count += 1
                    self._finish(t0)
                    return web.json_response(
                        {"error": "BYZANTINE_FAULT", "share": "garbage"},
                        status=500)

            encrypted = self.crypto.homomorphic_encrypt(value)
            share = self.crypto.get_share(self.node_id)
            self._finish(t0)
            return web.json_response({
                "node_id": self.node_id,
                "encrypted_value": str(encrypted),
                "share": share,
                "status": "OK"
            })

        except Exception as e:
            self.error_count += 1
            self._finish(t0)
            return web.json_response(
                {"error": type(e).__name__, "detail": str(e)[:200]},
                status=500)

    def _finish(self, t0):
        dt = time.perf_counter() - t0
        self.total_time += dt
        self.last_latency = dt
        self.max_latency = max(self.max_latency, dt)

    async def handle_health(self, request):
        return web.json_response({
            "node_id": self.node_id, "status": "healthy",
            "is_byzantine": self.is_byzantine, "is_mcu": self.is_mcu
        })

    async def handle_metrics(self, request):
        """Реальные метрики для SIEM-агента."""
        avg = self.total_time / self.req_count if self.req_count else 0
        return web.json_response({
            "node_id": self.node_id,
            "uptime": time.time() - self.started,
            "req_count": self.req_count,
            "error_count": self.error_count,
            "rejected_count": self.rejected_count,
            "avg_latency_ms": round(avg * 1000, 2),
            "last_latency_ms": round(self.last_latency * 1000, 2),
            "max_latency_ms": round(self.max_latency * 1000, 2),
            "max_payload": self.max_payload,
            "cpu_percent": self.proc.cpu_percent(None),
            "memory_mb": round(self.proc.memory_info().rss / 1e6, 1),
            "is_byzantine": self.is_byzantine,
            "is_mcu": self.is_mcu,
        })

    def run(self):
        print(f"[Node {self.node_id}] listening on 0.0.0.0:{self.port}")
        web.run_app(self.app, host='0.0.0.0', port=self.port, print=None)


if __name__ == "__main__":
    node_id = int(sys.argv[1])
    port = int(sys.argv[2])
    is_byzantine = len(sys.argv) > 3 and sys.argv[3] == "byzantine"
    is_mcu = len(sys.argv) > 4 and sys.argv[4] == "mcu"
    RealNode(node_id, port, is_byzantine, is_mcu).run()
