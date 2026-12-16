#!/usr/bin/env python3
"""
Unit-тесты крипто-ядра: пороговая схема, гомоморфное шифрование,
тест-векторы, детекция аномалий SIEM.
"""
import json
import os
import sys
import unittest

# Добавляем корень проекта в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto_core.real_pqc import RealPQCHomomorphic


# ============================================================
# Тест-векторы
# ============================================================

VECTORS_PATH = os.path.join(os.path.dirname(__file__), "test_vectors.json")


def load_vectors():
    with open(VECTORS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class TestShamirThreshold(unittest.TestCase):
    """Тесты пороговой схемы Шамира."""

    def setUp(self):
        self.scheme = RealPQCHomomorphic(n_parties=5, threshold=3)
        self.vectors = load_vectors()

    def test_all_shares_generated(self):
        """Все 5 долей должны быть сгенерированы."""
        self.assertEqual(len(self.scheme.shares), 5)

    def test_shares_are_integers_in_field(self):
        """Все доли должны быть целыми числами в поле GF(p)."""
        p = self.scheme.prime
        for share_id, share_val in self.scheme.shares.items():
            self.assertIsInstance(share_val, int)
            self.assertGreaterEqual(share_val, 0)
            self.assertLess(share_val, p)

    def test_reconstruction_with_threshold_shares(self):
        """Любые t=3 доли должны восстанавливать секрет."""
        # Берём первые 3 доли
        partial = {i: self.scheme.shares[i] for i in [1, 2, 3]}
        recovered = self.scheme.reconstruct_secret(partial)
        self.assertEqual(recovered, self.scheme.master_secret)

    def test_reconstruction_different_combinations(self):
        """Разные комбинации по t долей дают одинаковый секрет."""
        combinations = [
            [1, 2, 3],
            [1, 2, 4],
            [1, 3, 5],
            [2, 4, 5],
            [3, 4, 5],
        ]
        for combo in combinations:
            partial = {i: self.scheme.shares[i] for i in combo}
            recovered = self.scheme.reconstruct_secret(partial)
            self.assertEqual(
                recovered, self.scheme.master_secret,
                f"Failed for combination {combo}"
            )

    def test_insufficient_shares_raises(self):
        """Меньше t долей должно вызывать ошибку."""
        partial = {1: self.scheme.shares[1], 2: self.scheme.shares[2]}
        with self.assertRaises(ValueError):
            self.scheme.reconstruct_secret(partial)

    def test_tampered_share_fails_reconstruction(self):
        """Подделанная доля должна давать неверный секрет."""
        partial = {
            1: self.scheme.shares[1],
            2: self.scheme.shares[2],
            3: (self.scheme.shares[3] + 1) % self.scheme.prime,  # подделка
        }
        recovered = self.scheme.reconstruct_secret(partial)
        self.assertNotEqual(recovered, self.scheme.master_secret)


class TestPaillierFHE(unittest.TestCase):
    """Тесты гомоморфного шифрования Paillier."""

    def setUp(self):
        self.scheme = RealPQCHomomorphic(n_parties=5, threshold=3)

    def test_encrypt_decrypt_roundtrip(self):
        """Enc(x) → decrypt → x."""
        for value in [0, 1, 42, 1000, -10]:
            enc = self.scheme.homomorphic_encrypt(value)
            dec = self.scheme.homomorphic_decrypt(enc)
            self.assertEqual(dec, value, f"Failed for value={value}")

    def test_homomorphic_addition(self):
        """Enc(a) + Enc(b) = Enc(a+b)."""
        cases = [
            (42, 58, 100),
            (0, 0, 0),
            (-10, 10, 0),
            (1000, 2000, 3000),
        ]
        for a, b, expected in cases:
            enc_a = self.scheme.homomorphic_encrypt(a)
            enc_b = self.scheme.homomorphic_encrypt(b)
            enc_sum = self.scheme.homomorphic_add(enc_a, enc_b)
            dec_sum = self.scheme.homomorphic_decrypt(enc_sum)
            self.assertEqual(dec_sum, expected, f"Failed for {a}+{b}")

    def test_homomorphic_addition_multiple(self):
        """Множественное гомоморфное сложение."""
        values = [10, 20, 30, 40]
        enc_sum = self.scheme.homomorphic_encrypt(0)
        for v in values:
            enc_sum = self.scheme.homomorphic_add(
                enc_sum, self.scheme.homomorphic_encrypt(v)
            )
        self.assertEqual(self.scheme.homomorphic_decrypt(enc_sum), sum(values))


class TestPQCKEM(unittest.TestCase):
    """Тесты PQC KEM (Kyber512 заглушка)."""

    def setUp(self):
        self.scheme = RealPQCHomomorphic(n_parties=5, threshold=3)

    def test_encrypt_decrypt_pqc(self):
        """PQC шифрование/расшифрование (заглушка)."""
        plaintext = b"test message"
        encrypted = self.scheme.encrypt_with_pqc(plaintext)
        self.assertIn("kem_ct", encrypted)
        self.assertIn("sym_ct", encrypted)
        self.assertIn("nonce", encrypted)


class TestSIEMAnomalyDetection(unittest.TestCase):
    """Тесты детекции аномалий SIEM."""

    def test_latency_degradation_threshold(self):
        """Latency > 200 мс → DEGRADATION."""
        # Импортируем evaluate из web_dashboard
        sys.path.insert(0, os.path.join(
            os.path.dirname(__file__), "..", "siem_monitoring"
        ))
        from web_dashboard import evaluate

        metrics = {
            "avg_latency_ms": 250,
            "max_latency_ms": 300,
            "max_payload": 100,
            "req_count": 100,
            "error_count": 2,
            "cpu_percent": 50,
        }
        is_anom, incidents = evaluate(metrics, None)
        self.assertTrue(is_anom)
        vectors_types = [v for _, v, _ in incidents]
        self.assertIn("DEGRADATION", vectors_types)

    def test_latency_critical_threshold(self):
        """Latency > 500 мс → CRYPTO_DOS."""
        sys.path.insert(0, os.path.join(
            os.path.dirname(__file__), "..", "siem_monitoring"
        ))
        from web_dashboard import evaluate

        metrics = {
            "avg_latency_ms": 600,
            "max_latency_ms": 800,
            "max_payload": 100,
            "req_count": 100,
            "error_count": 2,
            "cpu_percent": 50,
        }
        is_anom, incidents = evaluate(metrics, None)
        self.assertTrue(is_anom)
        vectors_types = [v for _, v, _ in incidents]
        self.assertIn("CRYPTO_DOS", vectors_types)

    def test_byzantine_error_rate(self):
        """Error rate > 10% → BYZANTINE."""
        sys.path.insert(0, os.path.join(
            os.path.dirname(__file__), "..", "siem_monitoring"
        ))
        from web_dashboard import evaluate

        metrics = {
            "avg_latency_ms": 50,
            "max_latency_ms": 60,
            "max_payload": 100,
            "req_count": 100,
            "error_count": 15,  # 15%
            "cpu_percent": 50,
        }
        is_anom, incidents = evaluate(metrics, None)
        self.assertTrue(is_anom)
        vectors_types = [v for _, v, _ in incidents]
        self.assertIn("BYZANTINE", vectors_types)

    def test_large_payload_crypto_dos(self):
        """Payload > 10 KB → CRYPTO_DOS (Algorithmic Complexity)."""
        sys.path.insert(0, os.path.join(
            os.path.dirname(__file__), "..", "siem_monitoring"
        ))
        from web_dashboard import evaluate

        metrics = {
            "avg_latency_ms": 50,
            "max_latency_ms": 60,
            "max_payload": 15000,
            "req_count": 100,
            "error_count": 2,
            "cpu_percent": 50,
        }
        is_anom, incidents = evaluate(metrics, None)
        self.assertTrue(is_anom)
        vectors_types = [v for _, v, _ in incidents]
        # Большой payload детектируется как CRYPTO_DOS (Algorithmic Complexity Attack)
        self.assertIn("CRYPTO_DOS", vectors_types)

    def test_no_anomaly_normal_metrics(self):
        """Нормальные метрики → нет аномалий."""
        sys.path.insert(0, os.path.join(
            os.path.dirname(__file__), "..", "siem_monitoring"
        ))
        from web_dashboard import evaluate

        metrics = {
            "avg_latency_ms": 50,
            "max_latency_ms": 60,
            "max_payload": 100,
            "req_count": 100,
            "error_count": 2,
            "cpu_percent": 50,
        }
        is_anom, incidents = evaluate(metrics, None)
        self.assertFalse(is_anom)
        self.assertEqual(len(incidents), 0)


if __name__ == "__main__":
    unittest.main()
