#!/usr/bin/env python3
"""Тесты security profiles и coordinator protection."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crypto_core.real_pqc import RealPQCHomomorphic, SECURITY_PROFILES
from crypto_core.constant_time import (
    constant_time_compare, constant_time_select, blinded_multiply)
from distributed_net.coordinator_protection import (
    CoordinatorRotation, MultiSigVerification, ByzantineCoordinatorDetection)


class TestSecurityProfiles(unittest.TestCase):
    """Тесты security profiles."""

    def test_demo_profile(self):
        s = RealPQCHomomorphic(security_profile="demo")
        self.assertEqual(s.n, 5)
        self.assertEqual(s.t, 3)
        self.assertEqual(s.f, 1)
        self.assertGreaterEqual(s.n, 3 * s.f + 1)

    def test_standard_profile(self):
        s = RealPQCHomomorphic(security_profile="standard")
        self.assertEqual(s.n, 7)
        self.assertEqual(s.t, 4)
        self.assertEqual(s.f, 2)
        self.assertGreaterEqual(s.n, 3 * s.f + 1)

    def test_high_profile(self):
        s = RealPQCHomomorphic(security_profile="high")
        self.assertEqual(s.n, 10)
        self.assertEqual(s.t, 5)
        self.assertEqual(s.f, 3)
        self.assertGreaterEqual(s.n, 3 * s.f + 1)

    def test_bft_condition_all_profiles(self):
        for prof in SECURITY_PROFILES:
            s = RealPQCHomomorphic(security_profile=prof)
            self.assertGreaterEqual(s.n, 3 * s.f + 1,
                                    f"BFT violated for {prof}")

    def test_threshold_gt_f(self):
        for prof in SECURITY_PROFILES:
            s = RealPQCHomomorphic(security_profile=prof)
            self.assertGreater(s.t, s.f,
                               f"t must be > f for {prof}")

    def test_reconstruction_standard_profile(self):
        s = RealPQCHomomorphic(security_profile="standard")
        partial = {i: s.shares[i] for i in range(1, s.t + 1)}
        self.assertEqual(s.reconstruct_secret(partial), s.master_secret)


class TestConstantTime(unittest.TestCase):
    """Тесты constant-time операций."""

    def test_compare_equal(self):
        self.assertTrue(constant_time_compare(b"abc", b"abc"))

    def test_compare_different(self):
        self.assertFalse(constant_time_compare(b"abc", b"abd"))

    def test_compare_different_length(self):
        self.assertFalse(constant_time_compare(b"abc", b"ab"))

    def test_select_true(self):
        self.assertEqual(constant_time_select(True, 42, 0), 42)

    def test_select_false(self):
        self.assertEqual(constant_time_select(False, 42, 0), 0)

    def test_blinded_multiply(self):
        result = blinded_multiply(7, 6, 101)
        self.assertEqual(result, 42)


class TestCoordinatorProtection(unittest.TestCase):
    """Тесты coordinator protection."""

    def test_rotation(self):
        rot = CoordinatorRotation(5)
        self.assertEqual(rot.get_coordinator(0), 1)
        self.assertEqual(rot.get_coordinator(4), 5)
        self.assertEqual(rot.get_coordinator(5), 1)

    def test_is_coordinator(self):
        rot = CoordinatorRotation(5)
        self.assertTrue(rot.is_coordinator(1, 0))
        self.assertFalse(rot.is_coordinator(2, 0))

    def test_multisig_quorum(self):
        ver = MultiSigVerification(3)
        shares = {i: (i*1000, ver.sign_share(i, i*1000, 0)) for i in [1,2,3]}
        self.assertTrue(ver.verify_quorum(shares, 0))

    def test_multisig_insufficient(self):
        ver = MultiSigVerification(3)
        shares = {i: (i*1000, ver.sign_share(i, i*1000, 0)) for i in [1,2]}
        self.assertFalse(ver.verify_quorum(shares, 0))

    def test_byzantine_detection(self):
        det = ByzantineCoordinatorDetection()
        det.record_result(0, "hash_a")
        det.record_result(0, "hash_b")
        self.assertTrue(det.detect_byzantine(0))

    def test_no_byzantine(self):
        det = ByzantineCoordinatorDetection()
        det.record_result(0, "hash_a")
        det.record_result(0, "hash_a")
        self.assertFalse(det.detect_byzantine(0))


if __name__ == "__main__":
    unittest.main()
