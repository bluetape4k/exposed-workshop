#!/usr/bin/env python3
"""Verify the published inputs consumed by the standalone JDBC fixture.

The H2/Kotlin checks retain the historical SHA-1/PGP fallback. Bluetape
snapshots use a checked-in manifest and fail closed until an independently
published release-signing key is pinned in ``upstream-signer-trust.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_TOTAL_METADATA_BYTES = 64 * 1024 * 1024
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 256 * 1024 * 1024
MAX_REQUESTS = 8192
MAX_REDIRECT_HOPS = 4
MAX_METADATA_NODES = 1024
MAX_EDGES = 8192
MAX_DEPTH = 64
MAX_PROVENANCE_SECONDS = 10 * 60
SNAPSHOT_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+-SNAPSHOT$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Artifact:
    label: str
    url: str
    expected_sha256: str
    signer_fingerprint: str
    signer_name: str
    key_url: str


ARTIFACTS = (
    Artifact(
        label="h2-2.5.250.jar",
        url="https://repo.maven.apache.org/maven2/com/h2database/h2/2.5.250/h2-2.5.250.jar",
        expected_sha256="82a80a2ac06901b03cdb233c663d21c4f49c884bf6d0cf85022729e8db9ab86f",
        signer_fingerprint="D09CCACA34B6BCB1A98068DD739D53C0A4CF0287",
        signer_name="Thomas Mueller Graf",
        key_url="https://keyserver.ubuntu.com/pks/lookup?op=get&search=0xD09CCACA34B6BCB1A98068DD739D53C0A4CF0287&options=mr",
    ),
    Artifact(
        label="h2-2.5.250.pom",
        url="https://repo.maven.apache.org/maven2/com/h2database/h2/2.5.250/h2-2.5.250.pom",
        expected_sha256="2255472c91077db93edf5d937ee3ead49954364164493a7b4eebd4fa55d0b51c",
        signer_fingerprint="D09CCACA34B6BCB1A98068DD739D53C0A4CF0287",
        signer_name="Thomas Mueller Graf",
        key_url="https://keyserver.ubuntu.com/pks/lookup?op=get&search=0xD09CCACA34B6BCB1A98068DD739D53C0A4CF0287&options=mr",
    ),
    Artifact(
        label="kotlin-serialization-plugin-marker-2.4.0.pom",
        url="https://repo.maven.apache.org/maven2/org/jetbrains/kotlin/plugin/serialization/org.jetbrains.kotlin.plugin.serialization.gradle.plugin/2.4.0/org.jetbrains.kotlin.plugin.serialization.gradle.plugin-2.4.0.pom",
        expected_sha256="64a5d4a494b04d240d18cab73f1ec271f12079971b38144701a1e045efc647fb",
        signer_fingerprint="6F538074CCEBF35F28AF9B066A0975F8B1127B83",
        signer_name="Kotlin Release",
        key_url="https://keys.openpgp.org/vks/v1/by-fingerprint/6F538074CCEBF35F28AF9B066A0975F8B1127B83",
    ),
)


class ProvenanceError(RuntimeError):
    """Raised for a fail-closed provenance violation."""


class SameResourceRedirectHandler(HTTPRedirectHandler):
    """Permit only HTTPS redirects that retain the original host and path."""

    def __init__(self, initial_url: str) -> None:
        self.initial = urlparse(initial_url)
        self.hops = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        target = urlparse(urljoin(req.full_url, newurl))
        self.hops += 1
        if self.hops > MAX_REDIRECT_HOPS:
            raise ProvenanceError(f"redirect hop count exceeds limit: {self.hops}")
        if (
            target.scheme != "https"
            or target.hostname != self.initial.hostname
            or target.path != self.initial.path
            or target.query != self.initial.query
        ):
            raise ProvenanceError(
                f"redirect leaves approved HTTPS resource: {target.geturl()}"
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@dataclass
class FetchBudget:
    """Bound network request count and aggregate response bytes."""

    requests: int = 0
    metadata_bytes: int = 0
    artifact_bytes: int = 0

    def fetch(self, url: str, *, max_bytes: int) -> bytes:
        self.requests += 1
        if self.requests > MAX_REQUESTS:
            raise ProvenanceError("provenance request budget exceeded")
        data = fetch(url, max_bytes=max_bytes)
        size = len(data or b"")
        if url.endswith("maven-metadata.xml") or url.endswith(".sha256"):
            self.metadata_bytes += size
            if self.metadata_bytes > MAX_TOTAL_METADATA_BYTES:
                raise ProvenanceError("provenance metadata byte budget exceeded")
        else:
            self.artifact_bytes += size
            if self.artifact_bytes > MAX_TOTAL_ARTIFACT_BYTES:
                raise ProvenanceError("provenance artifact byte budget exceeded")
        return data or b""


def fetch(url: str, *, allow_404: bool = False, max_bytes: int = MAX_METADATA_BYTES) -> bytes | None:
    request = Request(url, headers={"User-Agent": "bluetape4k-consumer-provenance/2"})
    opener = build_opener(SameResourceRedirectHandler(url))
    try:
        with opener.open(request, timeout=30) as response:
            data = response.read(max_bytes + 1)
    except HTTPError as error:
        if allow_404 and error.code == 404:
            return None
        raise ProvenanceError(f"HTTP {error.code} while fetching {url}") from error
    except URLError as error:
        raise ProvenanceError(f"network error while fetching {url}: {error.reason}") from error
    if len(data) > max_bytes:
        raise ProvenanceError(f"response exceeds byte limit ({max_bytes}): {url}")
    return data


def parse_sidecar(data: bytes, width: int, url: str) -> str:
    match = re.search(rf"\b([0-9a-fA-F]{{{width}}})\b", data.decode("utf-8", "replace"))
    if match is None:
        raise ProvenanceError(f"no {width}-character digest in {url}")
    return match.group(1).lower()


def parse_snapshot_metadata(data: bytes, base_version: str) -> dict[tuple[str, str], str]:
    """Return unique values keyed by ``(extension, classifier-or-empty)``."""

    if not SNAPSHOT_VERSION_RE.fullmatch(base_version):
        raise ProvenanceError(f"not a snapshot base version: {base_version}")
    if len(data) > MAX_METADATA_BYTES:
        raise ProvenanceError("snapshot metadata exceeds byte limit")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise ProvenanceError(f"invalid snapshot metadata XML: {error}") from error
    pairs: dict[tuple[str, str], str] = {}
    for node in root.findall(".//snapshotVersion"):
        extension = (node.findtext("extension") or "").strip()
        classifier = (node.findtext("classifier") or "").strip()
        value = (node.findtext("value") or "").strip()
        if not extension or not value:
            raise ProvenanceError("snapshot metadata contains an incomplete snapshotVersion")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", extension):
            raise ProvenanceError(f"invalid snapshot extension: {extension}")
        if not re.fullmatch(r"[A-Za-z0-9_.-]*", classifier):
            raise ProvenanceError(f"invalid snapshot classifier: {classifier}")
        key = (extension, classifier)
        if key in pairs:
            raise ProvenanceError(f"duplicate snapshot metadata pair: {key}")
        pairs[key] = value
    if not pairs:
        raise ProvenanceError("snapshot metadata has no snapshotVersion entries")
    return pairs


def verify_metadata_unchanged(before: Mapping[tuple[str, str], str], after: Mapping[tuple[str, str], str]) -> None:
    """Fail if post-resolution metadata differs from preflight metadata."""

    if dict(before) != dict(after):
        missing = sorted(set(before) - set(after))
        added = sorted(set(after) - set(before))
        changed = sorted(key for key in set(before) & set(after) if before[key] != after[key])
        raise ProvenanceError(f"snapshot metadata drift: missing={missing} added={added} changed={changed}")


def validate_redirect_chain(
    chain: list[Mapping[str, str]],
    *,
    expected_host: str,
    expected_path: str,
    max_hops: int = MAX_REDIRECT_HOPS,
) -> None:
    """Validate every redirect hop, not only the final response."""

    if not chain or len(chain) > max_hops + 1:
        raise ProvenanceError(f"redirect hop count exceeds limit: {len(chain)}")
    for hop in chain:
        if hop.get("scheme") != "https" or hop.get("host") != expected_host:
            raise ProvenanceError(f"redirect leaves approved HTTPS host: {dict(hop)}")
        if hop.get("path") != expected_path:
            raise ProvenanceError(f"redirect changes Maven path: {dict(hop)}")


def verify_artifact_bytes(file_name: str, data: bytes, expected_sha256: str) -> str:
    if len(data) > MAX_ARTIFACT_BYTES:
        raise ProvenanceError(f"artifact exceeds byte limit: {file_name}")
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected_sha256:
        raise ProvenanceError(f"SHA-256 drift for {file_name}: expected {expected_sha256}, got {actual}")
    return actual


def verify_snapshot_coordinate(
    coordinate: Mapping[str, Any],
    fetcher: Callable[[str], bytes],
    trust: Mapping[str, Any],
    allowlist: set[str],
    *,
    signing_key: bytes | None = None,
    allowed_signers: set[str] | None = None,
    signing_home: Path | None = None,
) -> None:
    """Verify one manifest coordinate using an injected fetcher."""

    group = str(coordinate.get("group", ""))
    artifact = str(coordinate.get("artifact", ""))
    base_version = str(coordinate.get("baseVersion", "2.2.0-SNAPSHOT"))
    key = f"{group}:{artifact}"
    if key not in allowlist:
        raise ProvenanceError(f"coordinate is outside the approved allowlist: {key}")
    if trust.get("status") != "verified":
        raise ProvenanceError("Bluetape signer trust is not verified; refusing snapshot signature validation")
    metadata_url = str(coordinate.get("metadataUrl", ""))
    metadata = fetcher(metadata_url)
    expected_metadata_sha = str(coordinate.get("metadataSha256", ""))
    verify_artifact_bytes(f"{artifact}/maven-metadata.xml", metadata, expected_metadata_sha)
    pairs = parse_snapshot_metadata(metadata, base_version)
    expected_unique = str(coordinate.get("uniqueValue", ""))
    if not expected_unique:
        raise ProvenanceError(f"manifest has no unique value: {key}")
    artifacts = coordinate.get("artifacts", [])
    selected = {(str(item.get("extension")), str(item.get("classifier", ""))): item for item in artifacts}
    if len(selected) != len(artifacts):
        raise ProvenanceError(f"duplicate artifact mapping: {key}")
    for (extension, classifier), item in selected.items():
        metadata_key = (extension, classifier)
        if pairs.get(metadata_key) != expected_unique:
            raise ProvenanceError(f"metadata unique value mismatch for {key} {metadata_key}")
        file_name = str(item.get("fileName", ""))
        expected_sha = str(item.get("sha256", ""))
        if not file_name or not SHA256_RE.fullmatch(expected_sha):
            raise ProvenanceError(f"invalid artifact manifest entry for {key} {metadata_key}")
        artifact_url = metadata_url.rsplit("/maven-metadata.xml", 1)[0] + f"/{file_name}"
        artifact_data = fetcher(artifact_url)
        verify_artifact_bytes(file_name, artifact_data, expected_sha)
        if signing_key is None or not allowed_signers or signing_home is None:
            raise ProvenanceError(f"missing signing-key verification inputs for {key} {file_name}")
        sidecar_url = f"{artifact_url}.sha256"
        sidecar = fetcher(sidecar_url)
        if parse_sidecar(sidecar, 64, sidecar_url) != expected_sha:
            raise ProvenanceError(f"SHA-256 sidecar mismatch for {file_name}")
        signature_url = f"{artifact_url}.asc"
        signature = fetcher(signature_url)
        verify_detached_signature(file_name, artifact_data, signature, signing_key, allowed_signers, signing_home)


def verify_dependency_closure(closure: Mapping[str, Any], coordinates: set[str], edges: set[str]) -> None:
    if closure.get("schemaVersion") != 1 or closure.get("configuration") != "testRuntimeClasspath":
        raise ProvenanceError("unsupported dependency closure schema")
    approved_coordinates = set(closure.get("coordinates", []))
    approved_edges = set(closure.get("edges", []))
    if coordinates != approved_coordinates:
        raise ProvenanceError("resolved coordinates differ from approved dependency closure")
    if edges != approved_edges:
        raise ProvenanceError("resolved dependency edges differ from approved dependency closure")
    if len(coordinates) > MAX_METADATA_NODES or len(edges) > MAX_EDGES:
        raise ProvenanceError("dependency closure exceeds resource limit")


def verify_signature(artifact: Artifact, data: bytes, signature: bytes, key: bytes, home: Path) -> None:
    artifact_path = home / artifact.label
    signature_path = home / f"{artifact.label}.asc"
    key_path = home / f"{artifact.label}.key"
    artifact_path.write_bytes(data)
    signature_path.write_bytes(signature)
    key_path.write_bytes(key)
    environment = os.environ.copy()
    environment["GNUPGHOME"] = str(home / "gnupg")
    Path(environment["GNUPGHOME"]).mkdir(mode=0o700, exist_ok=True)
    imported = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--import", str(key_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    listed = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--with-colons", "--list-keys", artifact.signer_fingerprint],
        check=False, capture_output=True, text=True, env=environment,
    )
    if artifact.signer_fingerprint not in listed.stdout:
        raise ProvenanceError(f"could not import pinned key for {artifact.label}: {imported.stderr.strip()}")
    verified = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--status-fd", "1", "--verify", str(signature_path), str(artifact_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    status_lines = verified.stdout.splitlines()
    valid_fingerprints = [line.split()[2] for line in status_lines if line.startswith("[GNUPG:] VALIDSIG ")]
    good_signatures = [line for line in status_lines if line.startswith("[GNUPG:] GOODSIG ")]
    if verified.returncode != 0 or artifact.signer_fingerprint not in valid_fingerprints:
        raise ProvenanceError(f"invalid PGP signature for {artifact.label}: status={status_lines}")
    if not any(artifact.signer_name in line for line in good_signatures):
        raise ProvenanceError(f"unexpected PGP signer for {artifact.label}")


def verify_detached_signature(
    file_name: str,
    data: bytes,
    signature: bytes,
    key: bytes,
    allowed_fingerprints: set[str],
    home: Path,
) -> None:
    """Verify one detached signature against the pinned release key."""

    artifact_path = home / file_name
    signature_path = home / f"{file_name}.asc"
    key_path = home / "signer-key.asc"
    artifact_path.write_bytes(data)
    signature_path.write_bytes(signature)
    key_path.write_bytes(key)
    environment = os.environ.copy()
    environment["GNUPGHOME"] = str(home / "gnupg")
    Path(environment["GNUPGHOME"]).mkdir(mode=0o700, exist_ok=True)
    imported = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--import", str(key_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    if imported.returncode != 0:
        raise ProvenanceError(f"could not import pinned Bluetape key: {imported.stderr.strip()}")
    verified = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--status-fd", "1", "--verify", str(signature_path), str(artifact_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    status_lines = verified.stdout.splitlines()
    valid_fingerprints = {
        line.split()[2]
        for line in status_lines
        if line.startswith("[GNUPG:] VALIDSIG ") and len(line.split()) > 2
    }
    if verified.returncode != 0 or not valid_fingerprints & allowed_fingerprints:
        raise ProvenanceError(
            f"invalid Bluetape PGP signature for {file_name}: status={status_lines}"
        )


def verify_signer_key(key: bytes, trust: Mapping[str, Any], home: Path) -> set[str]:
    """Pin the fetched public key bytes and verify its declared fingerprints."""

    expected_sha = str(trust.get("publicKeySha256", ""))
    if not SHA256_RE.fullmatch(expected_sha):
        raise ProvenanceError("upstream signer trust has no valid publicKeySha256")
    actual_sha = hashlib.sha256(key).hexdigest()
    if actual_sha != expected_sha:
        raise ProvenanceError(f"signer public-key SHA-256 drift: expected {expected_sha}, got {actual_sha}")
    key_path = home / "signer-key.asc"
    key_path.write_bytes(key)
    environment = os.environ.copy()
    environment["GNUPGHOME"] = str(home / "gnupg")
    Path(environment["GNUPGHOME"]).mkdir(mode=0o700, exist_ok=True)
    listed = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--with-colons", "--show-keys", str(key_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    if listed.returncode != 0:
        raise ProvenanceError(f"could not inspect pinned Bluetape key: {listed.stderr.strip()}")
    primary: str | None = None
    fingerprints: list[str] = []
    for line in listed.stdout.splitlines():
        fields = line.split(":")
        if line.startswith("fpr:") and len(fields) > 9:
            fingerprints.append(fields[9].upper())
    if not fingerprints:
        raise ProvenanceError("pinned Bluetape key has no fingerprint")
    primary = fingerprints[0]
    expected_primary = str(trust.get("primaryFingerprint", "")).upper()
    allowed_subkeys = {str(value).upper() for value in trust.get("allowedSubkeyFingerprints", [])}
    if primary != expected_primary:
        raise ProvenanceError(f"signer primary fingerprint drift: expected {expected_primary}, got {primary}")
    if not allowed_subkeys.issubset(set(fingerprints[1:])):
        raise ProvenanceError("pinned Bluetape key is missing an allowed signing subkey")
    imported = subprocess.run(
        ["gpg", "--batch", "--no-options", "--no-autostart", "--import", str(key_path)],
        check=False, capture_output=True, text=True, env=environment,
    )
    if imported.returncode != 0:
        raise ProvenanceError(f"could not import pinned Bluetape key: {imported.stderr.strip()}")
    return {primary, *allowed_subkeys}


def verify_historical_artifact(artifact: Artifact, home: Path) -> None:
    data = fetch(artifact.url, max_bytes=MAX_ARTIFACT_BYTES)
    if data is None:
        raise ProvenanceError(f"missing artifact: {artifact.label}")
    actual_sha256 = verify_artifact_bytes(artifact.label, data, artifact.expected_sha256)
    sha256_url = f"{artifact.url}.sha256"
    sha256_sidecar = fetch(sha256_url, allow_404=True)
    if sha256_sidecar is not None and parse_sidecar(sha256_sidecar, 64, sha256_url) != actual_sha256:
        raise ProvenanceError(f"SHA-256 sidecar mismatch for {artifact.label}")
    sha1_url = f"{artifact.url}.sha1"
    sha1_sidecar = fetch(sha1_url)
    actual_sha1 = hashlib.sha1(data).hexdigest()
    if parse_sidecar(sha1_sidecar or b"", 40, sha1_url) != actual_sha1:
        raise ProvenanceError(f"SHA-1 sidecar mismatch for {artifact.label}")
    signature = fetch(f"{artifact.url}.asc", max_bytes=MAX_METADATA_BYTES)
    key = fetch(artifact.key_url, max_bytes=MAX_METADATA_BYTES)
    if signature is None or key is None:
        raise ProvenanceError(f"missing PGP material for {artifact.label}")
    verify_signature(artifact, data, signature, key, home)
    print(f"PROVENANCE_OK:{artifact.label}:sha1={actual_sha1}:sha256={actual_sha256}:fingerprint={artifact.signer_fingerprint}")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ProvenanceError(f"invalid JSON manifest {path}: {error}") from error
    if not isinstance(value, dict):
        raise ProvenanceError(f"manifest root must be an object: {path}")
    return value


def verify_bluetape_manifest(root: Path, *, verify_network: bool = True) -> None:
    manifest = load_json(root / "upstream-provenance.json")
    trust = load_json(root / "upstream-signer-trust.json")
    allowlist_manifest = load_json(root / "approved-upstream-coordinates.json")
    allowlist = set(str(value) for value in allowlist_manifest.get("coordinates", []))
    coordinates = manifest.get("coordinates", [])
    if not isinstance(coordinates, list) or not coordinates:
        raise ProvenanceError("upstream provenance manifest has no coordinates")
    seen: set[str] = set()
    signing_key: bytes | None = None
    allowed_signers: set[str] | None = None
    with tempfile.TemporaryDirectory(prefix="bt-signer-", dir="/tmp") as signer_directory:
        signer_home = Path(signer_directory)
        budget = FetchBudget()
        if trust.get("status") == "verified" and verify_network:
            key_url = str(trust.get("publicKeyUrl", ""))
            if not key_url.startswith("https://keys.openpgp.org/"):
                raise ProvenanceError("signer public-key URL is not an approved HTTPS source")
            signing_key = budget.fetch(key_url, max_bytes=MAX_METADATA_BYTES)
            allowed_signers = verify_signer_key(signing_key, trust, signer_home)
            document_url = str(trust.get("documentRawUrl", ""))
            document_sha = str(trust.get("documentSha256", ""))
            if document_url and SHA256_RE.fullmatch(document_sha):
                verify_artifact_bytes(
                    "signer-trust-document",
                    budget.fetch(document_url, max_bytes=MAX_METADATA_BYTES),
                    document_sha,
                )
        for coordinate in coordinates:
            key = f"{coordinate.get('group')}:{coordinate.get('artifact')}"
            if key in seen or key not in allowlist:
                raise ProvenanceError(f"manifest coordinate is duplicate or not approved: {key}")
            seen.add(key)
            if verify_network:
                verify_snapshot_coordinate(
                    coordinate,
                    lambda url: budget.fetch(url, max_bytes=MAX_ARTIFACT_BYTES),
                    trust,
                    allowlist,
                    signing_key=signing_key,
                    allowed_signers=allowed_signers,
                    signing_home=signer_home,
                )
    if seen != allowlist:
        raise ProvenanceError(f"manifest/allowlist mismatch: missing={allowlist - seen} extra={seen - allowlist}")
    if trust.get("status") != "verified":
        raise ProvenanceError("upstream-signer-trust.json is not verified; official public-key provenance is required")
    print(f"BLUETAPE_PROVENANCE_OK:coordinates={len(coordinates)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--skip-historical", action="store_true", help="only validate the Bluetape manifest")
    parser.add_argument("--skip-bluetape-network", action="store_true", help="validate schema without network access")
    args = parser.parse_args()
    started = time.monotonic()
    try:
        if not args.skip_historical:
            with tempfile.TemporaryDirectory(prefix="bt-provenance-", dir="/tmp") as directory:
                home = Path(directory)
                for artifact in ARTIFACTS:
                    verify_historical_artifact(artifact, home)
        verify_bluetape_manifest(args.root, verify_network=not args.skip_bluetape_network)
        if time.monotonic() - started > MAX_PROVENANCE_SECONDS:
            raise ProvenanceError("provenance verification exceeded time limit")
    except ProvenanceError as error:
        print(f"PROVENANCE_FAILED:{error}", file=sys.stderr)
        return 1
    print("UPSTREAM_PROVENANCE_OK:sha256-or-sha1-plus-pgp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
