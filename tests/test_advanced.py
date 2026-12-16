#!/usr/bin/env python3
"""
Дополнительные unit-тесты: производительность, edge cases, интеграция.
"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto_core.real_pqc import RealPQCHomomorphic


class TestPerformance(unittest.TestCase):
    """Тесты производительности."""
    
    def test_paillier_key_generation_time(self):
        """Генерация ключей Paillier должна занимать разумное время."""
        t0 = time.perf_counter()
        scheme = RealPQCHomomorphic(n_parties=5, threshold=3, paillier_key_length=1024)
        t1 = time.perf_counter()
        elapsed = t1 - t0
        
        # Для 1024 бит должно быть < 60 секунд
        self.assertLess(elapsed, 60, f"Key generation took {elapsed:.1f}s, expected < 60s")
        print(f"  Paillier 1024-bit key generation: {elapsed:.2f}s")
    
    def test_homomorphic_encrypt_decrypt_time(self):
        """Шифрование/расшифровка должны быть быстрыми."""
        scheme = RealPQCHomomorphic(n_parties=5, threshold=3, paillier_key_length=1024)
        
        t0 = time.perf_counter()
        for _ in range(10):
            enc = scheme.homomorphic_encrypt(42)
            dec = scheme.homomorphic_decrypt(enc)
        t1 = time.perf_counter()
        
        avg_time = (t1 - t0) / 10 * 1000  # мс
        self.assertLess(avg_time, 100, f"Encrypt+decrypt took {avg_time:.1f}ms, expected < 100ms")
        print(f"  Paillier encrypt+decrypt (avg): {avg_time:.2f}ms")
    
    def test_shamir_share_generation_time(self):
        """Генерация долей Шамира должна быть быстрой (отдельно от Paillier)."""
        # Создаём схему один раз (включает Paillier 1024 бит — это медленно на VM)
        scheme = RealPQCHomomorphic(n_parties=5, threshold=3, paillier_key_length=1024)
        
        # Меряем только перегенерацию долей (без Paillier)
        t0 = time.perf_counter()
        shares = scheme._generate_shamir_shares()
        t1 = time.perf_counter()
        
        elapsed = (t1 - t0) * 1000  # мс
        self.assertLess(elapsed, 10, f"Share generation took {elapsed:.1f}ms, expected < 10ms")
        self.assertEqual(len(shares), 5)
        print(f"  Shamir share generation only: {elapsed:.3f}ms")


class TestEdgeCases(unittest.TestCase):
    """Тесты граничных случаев."""
    
    def setUp(self):
        self.scheme = RealPQCHomomorphic(n_parties=5, threshold=3, paillier_key_length=1024)
    
    def test_encrypt_zero(self):
        """Шифрование нуля."""
        enc = self.scheme.homomorphic_encrypt(0)
        dec = self.scheme.homomorphic_decrypt(enc)
        self.assertEqual(dec, 0)
    
    def test_encrypt_large_number(self):
        """Шифрование большого числа (в пределах модуля Paillier)."""
        large_num = 10**100
        enc = self.scheme.homomorphic_encrypt(large_num)
        dec = self.scheme.homomorphic_decrypt(enc)
        self.assertEqual(dec, large_num)
    
    def test_homomorphic_add_commutativity(self):
        """Гомоморфное сложение коммутативно: Enc(a)+Enc(b) = Enc(b)+Enc(a)."""
        a, b = 42, 58
        enc_a = self.scheme.homomorphic_encrypt(a)
        enc_b = self.scheme.homomorphic_encrypt(b)
        
        sum1 = self.scheme.homomorphic_add(enc_a, enc_b)
        sum2 = self.scheme.homomorphic_add(enc_b, enc_a)
        
        dec1 = self.scheme.homomorphic_decrypt(sum1)
        dec2 = self.scheme.homomorphic_decrypt(sum2)
        
        self.assertEqual(dec1, dec2)
        self.assertEqual(dec1, a + b)
    
    def test_homomorphic_add_associativity(self):
        """Гомоморфное сложение ассоциативно."""
        a, b, c = 10, 20, 30
        enc_a = self.scheme.homomorphic_encrypt(a)
        enc_b = self.scheme.homomorphic_encrypt(b)
        enc_c = self.scheme.homomorphic_encrypt(c)
        
        # (a + b) + c
        sum1 = self.scheme.homomorphic_add(
            self.scheme.homomorphic_add(enc_a, enc_b), enc_c
        )
        
        # a + (b + c)
        sum2 = self.scheme.homomorphic_add(
            enc_a, self.scheme.homomorphic_add(enc_b, enc_c)
        )
        
        self.assertEqual(
            self.scheme.homomorphic_decrypt(sum1),
            self.scheme.homomorphic_decrypt(sum2)
        )
    
    def test_shamir_all_combinations(self):
        """Все комбинации по t долей восстанавливают секрет."""
        from itertools import combinations
        
        for combo in combinations(range(1, 6), 3):
            partial = {i: self.scheme.shares[i] for i in combo}
            recovered = self.scheme.reconstruct_secret(partial)
            self.assertEqual(recovered, self.scheme.master_secret,
                           f"Failed for combination {combo}")


class TestPQCIntegration(unittest.TestCase):
    """Тесты интеграции PQC KEM."""
    
    def test_pqc_encrypt_decrypt_roundtrip(self):
        """PQC шифрование/расшифрование (реальный или заглушка)."""
        scheme = RealPQCHomomorphic(n_parties=5, threshold=3)
        
        plaintext = b"test message for PQC"
        encrypted = scheme.encrypt_with_pqc(plaintext)
        decrypted = scheme.decrypt_with_pqc(encrypted)
        
        self.assertEqual(decrypted, plaintext)
        self.assertIn("pqc_mode", encrypted)
        print(f"  PQC mode: {encrypted['pqc_mode']}")
    
    def test_pqc_different_plaintexts(self):
        """PQC работает для разных plaintext."""
        scheme = RealPQCHomomorphic(n_parties=5, threshold=3)
        
        for msg in [b"hello", b"world", b"1234567890", b"x" * 100]:
            encrypted = scheme.encrypt_with_pqc(msg)
            decrypted = scheme.decrypt_with_pqc(encrypted)
            self.assertEqual(decrypted, msg, f"Failed for message: {msg}")


if __name__ == "__main__":
    unittest.main()
