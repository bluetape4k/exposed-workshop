#!/usr/bin/env python3
"""Offline regression tests for the fail-closed provenance helpers."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("verify_upstream_provenance.py")
SPEC = importlib.util.spec_from_file_location("verify_upstream_provenance", MODULE_PATH)
assert SPEC and SPEC.loader
provenance = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = provenance
SPEC.loader.exec_module(provenance)


METADATA = b"""
<metadata>
  <versioning>
    <snapshotVersions>
      <snapshotVersion><extension>pom</extension><value>2.2.0-20261212.102805-16</value></snapshotVersion>
      <snapshotVersion><extension>module</extension><value>2.2.0-20261212.102805-16</value></snapshotVersion>
    </snapshotVersions>
  </versioning>
</metadata>
"""


class SnapshotMetadataTest(unittest.TestCase):
    def test_parse_snapshot_metadata(self) -> None:
        self.assertEqual(
            provenance.parse_snapshot_metadata(METADATA, "2.2.0-SNAPSHOT"),
            {("pom", ""): "2.2.0-20261212.102805-16", ("module", ""): "2.2.0-20261212.102805-16"},
        )

    def test_duplicate_pair_is_rejected(self) -> None:
        duplicate = METADATA.replace(
            b"</snapshotVersions>",
            b"<snapshotVersion><extension>pom</extension><value>other</value></snapshotVersion></snapshotVersions>",
        )
        with self.assertRaises(provenance.ProvenanceError):
            provenance.parse_snapshot_metadata(duplicate, "2.2.0-SNAPSHOT")

    def test_malformed_base_version_is_rejected(self) -> None:
        with self.assertRaises(provenance.ProvenanceError):
            provenance.parse_snapshot_metadata(METADATA, "2.2.0")

    def test_metadata_drift_is_rejected(self) -> None:
        before = {("pom", ""): "v1"}
        with self.assertRaisesRegex(provenance.ProvenanceError, "drift"):
            provenance.verify_metadata_unchanged(before, {("pom", ""): "v2"})


class BoundaryTest(unittest.TestCase):
    def test_redirect_chain_requires_same_https_host_and_path(self) -> None:
        provenance.validate_redirect_chain(
            [{"scheme": "https", "host": "central.sonatype.com", "path": "/repository/maven-snapshots/a"}],
            expected_host="central.sonatype.com",
            expected_path="/repository/maven-snapshots/a",
        )
        with self.assertRaises(provenance.ProvenanceError):
            provenance.validate_redirect_chain(
                [{"scheme": "http", "host": "central.sonatype.com", "path": "/repository/maven-snapshots/a"}],
                expected_host="central.sonatype.com",
                expected_path="/repository/maven-snapshots/a",
            )

    def test_redirect_hop_limit_is_rejected(self) -> None:
        chain = [{"scheme": "https", "host": "central.sonatype.com", "path": "/p"}] * 6
        with self.assertRaises(provenance.ProvenanceError):
            provenance.validate_redirect_chain(chain, expected_host="central.sonatype.com", expected_path="/p")

    def test_bad_artifact_bytes_are_rejected(self) -> None:
        with self.assertRaises(provenance.ProvenanceError):
            provenance.verify_artifact_bytes("candidate.jar", b"wrong", "0" * 64)

    def test_unverified_signer_is_rejected_before_fetch(self) -> None:
        calls: list[str] = []

        def fetcher(url: str) -> bytes:
            calls.append(url)
            return METADATA

        coordinate = {
            "group": "io.github.bluetape4k.exposed",
            "artifact": "bluetape4k-exposed-mysql8",
            "uniqueValue": "2.2.0-20261212.102805-16",
            "metadataSha256": "0" * 64,
            "metadataUrl": "https://central.sonatype.com/repository/maven-snapshots/x/maven-metadata.xml",
            "artifacts": [],
        }
        with self.assertRaisesRegex(provenance.ProvenanceError, "not verified"):
            provenance.verify_snapshot_coordinate(
                coordinate,
                fetcher,
                {"status": "unavailable"},
                {"io.github.bluetape4k.exposed:bluetape4k-exposed-mysql8"},
            )
        self.assertEqual(calls, [])

    def test_allowlist_and_closure_are_fail_closed(self) -> None:
        with self.assertRaises(provenance.ProvenanceError):
            provenance.verify_snapshot_coordinate(
                {"group": "evil", "artifact": "module"},
                lambda _: b"",
                {"status": "verified"},
                set(),
            )
        closure = {"schemaVersion": 1, "configuration": "testRuntimeClasspath", "coordinates": ["a:b:1"], "edges": []}
        provenance.verify_dependency_closure(closure, {"a:b:1"}, set())
        with self.assertRaises(provenance.ProvenanceError):
            provenance.verify_dependency_closure(closure, {"a:b:2"}, set())

    def test_json_manifest_is_machine_readable(self) -> None:
        root = Path(__file__).parent
        manifest = json.loads((root / "upstream-provenance.json").read_text())
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertEqual(len(manifest["coordinates"]), 11)


if __name__ == "__main__":
    unittest.main()
