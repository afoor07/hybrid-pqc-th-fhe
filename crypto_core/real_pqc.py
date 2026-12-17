#!/usr/bin/env python3
"""
Крипто-ядро с ИСПРАВЛЕННОЙ моделью безопасности:
- PQC KEM: ML-KEM-512 (Kyber512) для инкапсуляции ключей
- FHE: Paillier 1024 бит (МОК: не постквантовый, уязвим к Шору)
- Пороговая схема: Shamir t=3 из n=5, f=1 (максимум 1 византийский узел)

ВАЖНО: При n=5, t=3, f=1 условие BFT выполняется: n ≥ 3f+1 → 5 ≥ 4 ✓
При f=2 условие нарушалось: 5 ≥ 7 ✗ — это была фундаментальная ошибка.
"""

try:
    from pqcrypto.kem.ml_kem_512 import crypto_kem_keypair, crypto_kem_enc, crypto_kem_dec
    PQC_AVAILABLE = True
except ImportError:
    PQC_AVAILABLE = False
    print("⚠️  pqcrypto не установлен — PQC KEM работает в режиме заглушки")

from phe import paillier
import hashlib
import os


class RealPQCHomomorphic:
    # Константы безопасности
    N_PARTIES = 5
    THRESHOLD = 3
    MAX_BYZANTINE = 1  # ИСПРАВЛЕНО: было 2, теперь 1 (BFT: n ≥ 3f+1 → 5 ≥ 4)
    PAILLIER_KEY_LENGTH = 1024  # МОК: не постквантовый, рекомендуется 2048+
    
    def __init__(self, n_parties=None, threshold=None, paillier_key_length=None):
        """
        Args:
            n_parties: количество узлов (по умолчанию 5)
            threshold: порог для восстановления секрета (по умолчанию 3)
            paillier_key_length: длина ключа Paillier (по умолчанию 1024)
        """
        self.n = n_parties or self.N_PARTIES
        self.t = threshold or self.THRESHOLD
        key_length = paillier_key_length or self.PAILLIER_KEY_LENGTH
        
        # Проверка условия BFT
        if self.n < 3 * self.MAX_BYZANTINE + 1:
            raise ValueError(
                f"Нарушено условие BFT: n={self.n} < 3f+1={3*self.MAX_BYZANTINE+1}. "
                f"Максимум византийских узлов: f={self.MAX_BYZANTINE}"
            )
        
        # Проверка порога
        if self.t <= self.MAX_BYZANTINE:
            raise ValueError(
                f"Порог t={self.t} должен быть > f={self.MAX_BYZANTINE}, "
                f"иначе византийские узлы могут восстановить секрет"
            )
        
        # 1. PQC KEM
        if PQC_AVAILABLE:
            self.kem_pk, self.kem_sk = crypto_kem_keypair()
            self.pqc_mode = "real"
        else:
            self.kem_pk = os.urandom(32)
            self.kem_sk = os.urandom(32)
            self.pqc_mode = "stub"
        
        # 2. Paillier FHE (1024 бит — МОК, не постквантовый)
        print(f"[Crypto] Генерация ключей Paillier ({key_length} бит)...")
        print(f"[Crypto] ⚠️  Paillier НЕ постквантовый (уязвим к алгоритму Шора)")
        self.paillier_pub, self.paillier_priv = paillier.generate_paillier_keypair(
            n_length=key_length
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
        """Шифрование с помощью PQC KEM."""
        if PQC_AVAILABLE:
            shared_secret, ciphertext = crypto_kem_enc(self.kem_pk)
            key = hashlib.sha256(shared_secret).digest()
        else:
            key = hashlib.sha256(self.kem_pk).digest()
            ciphertext = b"stub_ciphertext"
        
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
        """Гомоморфное сложение."""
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
        
        # Проверка: не слишком ли много византийских узлов
        # (в реальной системе это проверяется через верификацию долей)
        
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
