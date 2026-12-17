#!/usr/bin/env python3
"""
Параметризованная криптосистема с настраиваемыми параметрами безопасности.

Security profiles:
- demo:     n=5,  t=3, f=1, Paillier 1024-bit
- standard: n=7,  t=4, f=2, Paillier 2048-bit
- high:     n=10, t=5, f=3, Paillier 3072-bit

Условие BFT: n >= 3f + 1
"""

try:
    from pqcrypto.kem.ml_kem_512 import crypto_kem_keypair, crypto_kem_enc, crypto_kem_dec
    PQC_AVAILABLE = True
except ImportError:
    PQC_AVAILABLE = False

from phe import paillier
import hashlib
import os
import random


SECURITY_PROFILES = {
    "demo":     {"n": 5,  "t": 3, "paillier_bits": 1024},
    "standard": {"n": 7,  "t": 4, "paillier_bits": 2048},
    "high":     {"n": 10, "t": 5, "paillier_bits": 3072},
}


class RealPQCHomomorphic:
    def __init__(self, n_parties=None, threshold=None, paillier_key_length=None,
                 security_profile="demo"):
        profile = SECURITY_PROFILES.get(security_profile, SECURITY_PROFILES["demo"])
        self.n = n_parties or profile["n"]
        self.t = threshold or profile["t"]
        key_length = paillier_key_length or profile["paillier_bits"]
        self.f = (self.n - 1) // 3  # BFT: f = floor((n-1)/3)

        if self.n < 3 * self.f + 1:
            raise ValueError(f"BFT violated: n={self.n} < 3f+1={3*self.f+1}")
        if self.t <= self.f:
            raise ValueError(f"Threshold t={self.t} must be > f={self.f}")

        print(f"[Crypto] Profile: {security_profile}")
        print(f"[Crypto] Parameters: n={self.n}, t={self.t}, f={self.f}")
        print(f"[Crypto] Paillier: {key_length}-bit (quantum-vulnerable)")
        print(f"[Crypto] BFT: n={self.n} >= 3f+1={3*self.f+1} OK")

        # PQC KEM
        if PQC_AVAILABLE:
            self.kem_pk, self.kem_sk = crypto_kem_keypair()
            self.pqc_mode = "real"
        else:
            self.kem_pk = os.urandom(32)
            self.kem_sk = os.urandom(32)
            self.pqc_mode = "stub"

        # Paillier FHE
        print(f"[Crypto] Generating Paillier keys ({key_length}-bit)...")
        self.paillier_pub, self.paillier_priv = paillier.generate_paillier_keypair(
            n_length=key_length)
        print(f"[Crypto] Paillier keys generated (mode: {self.pqc_mode})")

        # Shamir
        self.prime = 2**127 - 1
        self.master_secret = int.from_bytes(
            hashlib.sha256(b"master").digest(), 'big') % self.prime
        self.shares = self._generate_shamir_shares()

    def _generate_shamir_shares(self):
        random.seed(42)
        coeffs = [self.master_secret] + [
            random.randint(1, self.prime-1) for _ in range(self.t-1)]
        shares = {}
        for i in range(1, self.n+1):
            val = sum(c * pow(i, j, self.prime) for j, c in enumerate(coeffs)) % self.prime
            shares[i] = val
        return shares

    def encrypt_with_pqc(self, plaintext):
        if PQC_AVAILABLE:
            shared_secret, ciphertext = crypto_kem_enc(self.kem_pk)
            key = hashlib.sha256(shared_secret).digest()
        else:
            key = hashlib.sha256(self.kem_pk).digest()
            ciphertext = b"stub"
        nonce = os.urandom(12)
        ct = bytes(a ^ b for a, b in zip(plaintext, key * (len(plaintext) // 32 + 1)))
        return {"kem_ct": ciphertext.hex() if isinstance(ciphertext, bytes) else ciphertext,
                "sym_ct": ct.hex(), "nonce": nonce.hex(), "pqc_mode": self.pqc_mode}

    def decrypt_with_pqc(self, data):
        ct = bytes.fromhex(data["sym_ct"])
        if PQC_AVAILABLE and data.get("pqc_mode") == "real":
            ss = crypto_kem_dec(bytes.fromhex(data["kem_ct"]), self.kem_sk)
            key = hashlib.sha256(ss).digest()
        else:
            key = hashlib.sha256(self.kem_pk).digest()
        return bytes(a ^ b for a, b in zip(ct, key * (len(ct) // 32 + 1)))

    def homomorphic_encrypt(self, value):
        return self.paillier_pub.encrypt(value)

    def homomorphic_add(self, a, b):
        return a + b

    def homomorphic_decrypt(self, enc):
        return self.paillier_priv.decrypt(enc)

    def get_share(self, party_id):
        return self.shares.get(party_id)

    def reconstruct_secret(self, partial):
        if len(partial) < self.t:
            raise ValueError(f"Need {self.t} shares, got {len(partial)}")
        secret = 0
        items = list(partial.items())
        for i, (xi, yi) in enumerate(items):
            num, den = 1, 1
            for j, (xj, _) in enumerate(items):
                if i != j:
                    num = (num * (-xj)) % self.prime
                    den = (den * (xi - xj)) % self.prime
            lag = (num * pow(den, self.prime-2, self.prime)) % self.prime
            secret = (secret + yi * lag) % self.prime
        return secret

    def get_security_summary(self):
        return {"n": self.n, "t": self.t, "f": self.f,
                "paillier_bits": self.paillier_pub.key_size,
                "bft": f"n={self.n} >= 3f+1={3*self.f+1}",
                "pq_fhe": False, "pq_transport": self.pqc_mode == "real"}


if __name__ == "__main__":
    for prof in ["demo", "standard", "high"]:
        print(f"\n{'='*60}\n{prof.upper()}\n{'='*60}")
        s = RealPQCHomomorphic(security_profile=prof)
        print(s.get_security_summary())
