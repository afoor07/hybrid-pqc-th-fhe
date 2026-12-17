#!/usr/bin/env python3
"""
Coordinator rotation + multi-sig verification + byzantine detection.

Mitigations against byzantine coordinator:
1. Coordinator rotation: coordinator меняется каждый раунд (round % n)
2. Multi-sig verification: узлы подписывают доли, нужен threshold подписей
3. Cross-verification: детекция если координатор даёт разные результаты
"""

import hashlib
import hmac
from typing import Dict, List, Optional


class CoordinatorRotation:
    """Rotation координатора: каждый раунд — новый coordinator."""

    def __init__(self, n_nodes: int):
        self.n_nodes = n_nodes

    def get_coordinator(self, round_number: int) -> int:
        return (round_number % self.n_nodes) + 1

    def is_coordinator(self, node_id: int, round_number: int) -> bool:
        return self.get_coordinator(round_number) == node_id


class MultiSigVerification:
    """Multi-sig verification долей."""

    def __init__(self, threshold: int):
        self.threshold = threshold

    def sign_share(self, node_id: int, share: int, round_number: int) -> str:
        msg = f"{node_id}:{share}:{round_number}".encode()
        return hashlib.sha256(msg).hexdigest()

    def verify_signature(self, node_id: int, share: int,
                         round_number: int, signature: str) -> bool:
        expected = self.sign_share(node_id, share, round_number)
        return hmac.compare_digest(expected, signature)

    def verify_quorum(self, signed_shares: Dict[int, tuple],
                      round_number: int) -> bool:
        valid = sum(1 for nid, (share, sig) in signed_shares.items()
                    if self.verify_signature(nid, share, round_number, sig))
        return valid >= self.threshold


class ByzantineCoordinatorDetection:
    """Детекция византийского координатора через cross-verification."""

    def __init__(self):
        self.history: Dict[int, List[str]] = {}

    def record_result(self, round_number: int, result_hash: str):
        self.history.setdefault(round_number, []).append(result_hash)

    def detect_byzantine(self, round_number: int) -> bool:
        results = self.history.get(round_number, [])
        return len(set(results)) > 1


if __name__ == "__main__":
    print("Coordinator protection demo")
    print("=" * 60)

    rot = CoordinatorRotation(5)
    print("\nCoordinator rotation (rounds 0-9):")
    for r in range(10):
        print(f"  Round {r}: Node {rot.get_coordinator(r)}")

    ver = MultiSigVerification(3)
    shares = {i: (i*1000, ver.sign_share(i, i*1000, 0)) for i in [1,2,3]}
    print(f"\nQuorum valid: {ver.verify_quorum(shares, 0)}")

    det = ByzantineCoordinatorDetection()
    det.record_result(0, "hash_a")
    det.record_result(0, "hash_b")
    print(f"Byzantine detected: {det.detect_byzantine(0)}")
