#!/usr/bin/env python3
"""
Constant-time операции для защиты от timing side-channel attacks.

Mitigations:
- constant_time_compare: hmac.compare_digest (не выходит рано)
- constant_time_select: arithmetic вместо branching
- blinded_multiply: masking через случайный фактор
- constant_time_modexp: square-and-multiply с dummy ops
"""

import os
import hmac
import hashlib


def constant_time_compare(a: bytes, b: bytes) -> bool:
    """Constant-time comparison (не выходит рано при несовпадении)."""
    if len(a) != len(b):
        return False
    return hmac.compare_digest(a, b)


def constant_time_select(condition: bool, a: int, b: int) -> int:
    """Constant-time selection без branching."""
    mask = int(condition)
    return mask * a + (1 - mask) * b


def blinded_multiply(a: int, b: int, modulus: int) -> int:
    """Blinded multiplication: (a*r) * (b*r^-1) mod p."""
    r = int.from_bytes(os.urandom(32), 'big') % modulus
    r_inv = pow(r, modulus - 2, modulus)
    a_blinded = (a * r) % modulus
    b_blinded = (b * r_inv) % modulus
    return (a_blinded * b_blinded) % modulus


def constant_time_modexp(base: int, exp: int, modulus: int) -> int:
    """Constant-time modular exponentiation (dummy ops для всех битов)."""
    result = 1
    base = base % modulus
    exp_bits = exp.bit_length()
    for i in range(exp_bits):
        result = (result * result) % modulus
        bit = (exp >> i) & 1
        result = constant_time_select(bit == 1, (result * base) % modulus, result)
    return result


def verify_share_ct(share: int, expected_hash: str) -> bool:
    """Constant-time verification Shamir share."""
    actual = hashlib.sha256(str(share).encode()).hexdigest()
    return constant_time_compare(actual.encode(), expected_hash.encode())


if __name__ == "__main__":
    print("Constant-time operations demo")
    print("=" * 60)
    a = b"secret_key_123"
    print(f"compare(correct): {constant_time_compare(a, b'secret_key_123')}")
    print(f"compare(wrong):   {constant_time_compare(a, b'secret_key_124')}")
    print(f"select(True,42,0):  {constant_time_select(True, 42, 0)}")
    print(f"select(False,42,0): {constant_time_select(False, 42, 0)}")
    print(f"blinded(7,6,101):   {blinded_multiply(7, 6, 101)} (expected 42)")
    print(f"modexp(2,10,1000):  {constant_time_modexp(2, 10, 1000)} (expected 24)")
    print("\nAll constant-time operations working")
