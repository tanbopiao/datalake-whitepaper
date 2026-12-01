# -*- coding: utf-8 -*-
"""lake_guard 单元测试（stdlib only）。"""

import unittest

from lake_guard import (
    LedgerError,
    LakeGuard,
    ManifestError,
    RegistryError,
    ReconcileError,
    TamperError,
)

GOOD_MANIFEST = {
    "zongyuan-root": {"core.md": {"size": 1024, "sha256": "a" * 64}},
    "kunlun-assets": {"poster.png": {"size": 3 * 1024 * 1024, "sha256": "b" * 64}},
}
GOOD_REGISTRY = {
    "entries": {
        "poster": {"rel_path": "kunlun-assets/poster.png", "size": 3 * 1024 * 1024,
                   "sha256": "b" * 64},
    }
}
GOOD_LEDGER = "core.md,%s,\nindex.json,%s,\n" % ("a" * 64, "c" * 64)


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.g = LakeGuard()

    def test_good(self):
        self.assertEqual(self.g.check_manifest(GOOD_MANIFEST), [])

    def test_empty(self):
        with self.assertRaises(ManifestError):
            self.g.check_manifest({})

    def test_domain_not_dict(self):
        problems = self.g.check_manifest({"d": "x"})
        self.assertTrue(any("不是 dict" in p for p in problems))

    def test_bad_sha256(self):
        problems = self.g.check_manifest(
            {"d": {"f": {"size": 1, "sha256": "xyz"}}})
        self.assertTrue(any("sha256" in p for p in problems))

    def test_missing_size(self):
        problems = self.g.check_manifest(
            {"d": {"f": {"sha256": "a" * 64}}})
        self.assertTrue(any("size" in p for p in problems))

    def test_entry_not_dict(self):
        problems = self.g.check_manifest({"d": {"f": "x"}})
        self.assertTrue(any("不是 dict" in p for p in problems))


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.g = LakeGuard()

    def test_good(self):
        self.assertEqual(self.g.check_media_registry(GOOD_REGISTRY), [])

    def test_not_dict(self):
        with self.assertRaises(RegistryError):
            self.g.check_media_registry([1, 2])

    def test_missing_fields(self):
        problems = self.g.check_media_registry(
            {"entries": {"x": {"rel_path": "d/x"}}})
        self.assertTrue(any("size" in p for p in problems))
        self.assertTrue(any("sha256" in p for p in problems))

    def test_inline_content_forbidden(self):
        problems = self.g.check_media_registry(
            {"entries": {"x": {"rel_path": "d/x", "size": 10,
                               "sha256": "a" * 64, "content": "RAW"}}})
        self.assertTrue(any("引用化" in p for p in problems))

    def test_big_file_physical_in_repo(self):
        problems = self.g.check_media_registry(
            {"entries": {"x": {"rel_path": "d/x", "size": 3 * 1024 * 1024,
                               "sha256": "a" * 64, "physical_in_repo": True}}})
        self.assertTrue(any(">2MB" in p for p in problems))


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.g = LakeGuard()

    def test_good(self):
        self.assertEqual(self.g.check_ledger(GOOD_LEDGER), [])

    def test_short_row(self):
        problems = self.g.check_ledger("only-path\n")
        self.assertTrue(any("列数不足" in p for p in problems))

    def test_bad_hash(self):
        problems = self.g.check_ledger("f.txt,nothash,\n")
        self.assertTrue(any("非法" in p for p in problems))

    def test_blank_lines_skipped(self):
        self.assertEqual(self.g.check_ledger("\n\n%s\n" % ("x.md," + "a" * 64 + ",")), [])


class ReconcileTest(unittest.TestCase):
    def setUp(self):
        self.g = LakeGuard()

    def test_balanced(self):
        result = self.g.reconcile(GOOD_MANIFEST, GOOD_REGISTRY, ["core.md"])
        self.assertTrue(result["ok"])

    def test_unregistered_domain(self):
        bad = {"entries": {"x": {"rel_path": "ghost-domain/x", "size": 1,
                                 "sha256": "a" * 64}}}
        with self.assertRaises(ReconcileError):
            self.g.reconcile(GOOD_MANIFEST, bad, [])

    def test_ledger_path_unknown(self):
        with self.assertRaises(ReconcileError):
            self.g.reconcile(GOOD_MANIFEST, GOOD_REGISTRY, ["ghost.md"])


class RunSealVerifyTest(unittest.TestCase):
    def setUp(self):
        self.g = LakeGuard()

    def test_run_ok(self):
        report = self.g.run(manifest=GOOD_MANIFEST, registry=GOOD_REGISTRY,
                            ledger_text=GOOD_LEDGER)
        self.assertTrue(report["ok"])

    def test_run_fail(self):
        report = self.g.run(manifest=GOOD_MANIFEST, registry=GOOD_REGISTRY,
                            ledger_text="bad-row\n")
        self.assertFalse(report["ok"])

    def test_seal_verify_roundtrip(self):
        self.g.run(manifest=GOOD_MANIFEST)
        self.g.seal("key-1")
        self.assertTrue(self.g.verify("key-1"))

    def test_tamper_detected(self):
        self.g.run(manifest=GOOD_MANIFEST)
        self.g.seal("key-1")
        self.g._report["ok"] = False
        with self.assertRaises(TamperError):
            self.g.verify("key-1")

    def test_seal_without_report(self):
        with self.assertRaises(Exception):
            LakeGuard().seal("k")

    def test_verify_without_seal(self):
        self.g.run(manifest=GOOD_MANIFEST)
        with self.assertRaises(Exception):
            self.g.verify("k")

    def test_safe_mode_flag(self):
        self.assertTrue(LakeGuard(safe_mode=True).safe_mode)


if __name__ == "__main__":
    unittest.main()
