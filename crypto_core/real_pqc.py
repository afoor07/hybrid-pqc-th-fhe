#!/usr/bin/env python3
"""
Реальная постквантовая криптография + пороговая схема + FHE
- PQC: ML-KEM-512 (Kyber512) для инкапсуляции ключей
- FHE: Paillier 1024 бит (баланс безопасности и скорости)
- Пороговая схема: Shamir в GF(p), p=2^127-1
"""

try:
    from pqcrypto.kem.ml_kem_512 import crypto_kem_keypair, crypto_kem_enc, crypto_kem_dec
    PQC_AVAILABLE = True
except ImportError:
    PQC_AVAILABLE = False
    print("⚠️  pqcrypto не установлен — PQC KEM будет работать в режиме заглушки")
    print("   Установите: pip install pqcrypto")

from phe import paillier
import hashlib
import os


class RealPQCHomomorphic:
    def __init__(self, n_parties, threshold, paillier_key_length=1024):
        """
        Args:
            n_parties: количество узлов
            threshold: порог для восстановления секрета (t из n)
            paillier_key_length: длина ключа Paillier (1024 для демо, 2048+ для production)
        """
        self.n = n_parties
        self.t = threshold
        
        # 1. PQC KEM (Kyber512) — реальный или заглушка
        if PQC_AVAILABLE:
            self.kem_pk, self.kem_sk = crypto_kem_keypair()
            self.pqc_mode = "real"
        else:
            self.kem_pk = os.urandom(32)
            self.kem_sk = os.urandom(32)
            self.pqc_mode = "stub"
        
        # 2. Paillier FHE (1024 бит для демо)
        print(f"[Crypto] Генерация ключей Paillier ({paillier_key_length} бит)...")
        self.paillier_pub, self.paillier_priv = paillier.generate_paillier_keypair(
            n_length=paillier_key_length
        )
        print(f"[Crypto] ✓ Ключи Paillier сгенерированы (режим: {self.pqc_mode})")
        
        # 3. Пороговая схема Шамира
        self.prime = 2**127 - 1
        self.master_secret = int.from_bytes(hashlib.sha256(b"master").digest(), 'big') % self.prime
        self.shares = self._generate_shamir_shares()
    
    def _generate_shamir_shares(self):
        """Генерация долей Шамира в GF(p)."""
        import random
        random.seed(42)
        coeffs = [self.master_secret] + [random.randint(1, self.prime-1) for _ in range(self.t-1)]
        shares = {}
        for i in range(1, self.n+1):
            val = sum(c * pow(i, j, self.prime) for j, c in enumerate(coeffs)) % self.prime
            shares[i] = val
        return shares
    
    def encrypt_with_pqc(self, plaintext):
        """
        Шифрование с помощью PQC KEM.
        Если pqcrypto доступен — использует реальный Kyber512.
        Иначе — заглушка (XOR с хешем ключа).
        """
        if PQC_AVAILABLE:
            # Реальный KEM: инкапсуляция ключа
            shared_secret, ciphertext = crypto_kem_enc(self.kem_pk)
            key = hashlib.sha256(shared_secret).digest()
        else:
            # Заглушка
            key = hashlib.sha256(self.kem_pk).digest()
            ciphertext = b"stub_ciphertext"
        
        # Симметричное шифрование (XOR для демо, в production — AES-GCM)
        nonce = os.urandom(12)
        ct = bytes(a ^ b for a, b in zip(plaintext, key * (len(plaintext) // 32 + 1)))
        
        return {
            "kem_ct": ciphertext.hex() if isinstance(ciphertext, bytes) else ciphertext,
            "sym_ct": ct.hex(),
            "nonce": nonce.hex(),
            "pqc_mode": self.pqc_mode
        }
    
    def decrypt_with_pqc(self, encrypted_data):
        """Расшифровка PQC KEM."""
        ct_hex = encrypted_data["sym_ct"]
        ct = bytes.fromhex(ct_hex)
        
        if PQC_AVAILABLE and encrypted_data.get("pqc_mode") == "real":
            kem_ct = bytes.fromhex(encrypted_data["kem_ct"])
            shared_secret = crypto_kem_dec(kem_ct, self.kem_sk)
            key = hashlib.sha256(shared_secret).digest()
        else:
            key = hashlib.sha256(self.kem_pk).digest()
        
        plaintext = bytes(a ^ b for a, b in zip(ct, key * (len(ct) // 32 + 1)))
        return plaintext
    
    def homomorphic_encrypt(self, value):
        """Гомоморфное шифрование Paillier."""
        return self.paillier_pub.encrypt(value)
    
    def homomorphic_add(self, enc1, enc2):
        """Гомоморфное сложение: Enc(a) + Enc(b) = Enc(a+b)."""
        return enc1 + enc2
    
    def homomorphic_decrypt(self, encrypted):
        """Расшифровка Paillier."""
        return self.paillier_priv.decrypt(encrypted)
    
    def get_share(self, party_id):
        """Получить долю Шамира."""
        return self.shares.get(party_id)
    
    def reconstruct_secret(self, partial_shares):
        """Восстановление секрета (интерполяция Лагранжа в GF(p))."""
        if len(partial_shares) < self.t:
            raise ValueError(f"Недостаточно долей: {len(partial_shares)} < {self.t}")
        
        secret = 0
        for i, (xi, yi) in enumerate(partial_shares.items()):
            num = 1
            den = 1
            for j, (xj, _) in enumerate(partial_shares.items()):
                if i != j:
                    num = (num * (-xj)) % self.prime
                    den = (den * (xi - xj)) % self.prime
            lagrange_coeff = (num * pow(den, self.prime-2, self.prime)) % self.prime
            secret = (secret + yi * lagrange_coeff) % self.prime
        
        return secret
