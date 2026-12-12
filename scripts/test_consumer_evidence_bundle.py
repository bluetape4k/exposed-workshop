#!/usr/bin/env python3
"""Unit tests for evidence bundle boundary validation."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("verify_consumer_evidence_bundle.py")
SPEC = importlib.util.spec_from_file_location("verify_consumer_evidence_bundle", MODULE_PATH)
assert SPEC and SPEC.loader
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


class EvidenceBundleTest(unittest.TestCase):
    def test_valid_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "status.json").write_text('{"schemaVersion":1}', encoding="utf-8")
            (root / "graph-results.json").write_text('{"schemaVersion":1}', encoding="utf-8")
            result = bundle.verify_bundle(root, list(bundle.DEFAULT_ALLOWLIST), bundle.DEFAULT_MAX_BYTES)
            self.assertEqual(result["files"], 2)

    def test_missing_required_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "status.json").write_text('{"schemaVersion":1}', encoding="utf-8")
            with self.assertRaises(bundle.BundleError):
                bundle.verify_bundle(root, list(bundle.DEFAULT_ALLOWLIST), bundle.DEFAULT_MAX_BYTES)

    def test_size_limit_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "status.json").write_text('{"schemaVersion":1}', encoding="utf-8")
            (root / "graph-results.json").write_text('{"schemaVersion":1}', encoding="utf-8")
            with self.assertRaises(bundle.BundleError):
                bundle.verify_bundle(root, list(bundle.DEFAULT_ALLOWLIST), 1)


if __name__ == "__main__":
    unittest.main()
