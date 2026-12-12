#!/usr/bin/env python3
"""Validate a downloaded consumer-fixture evidence bundle as untrusted input."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path


DEFAULT_MAX_BYTES = 16 * 1024 * 1024
DEFAULT_ALLOWLIST = (
    "status.json",
    "graph-results.json",
    "graph-logs",
    "resolved-snapshot-artifacts.json",
    "verified-snapshot-artifacts.json",
    "verification-metadata.xml",
    "junit",
)


class BundleError(RuntimeError):
    pass


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(64 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verify_bundle(root: Path, allowlist: list[str], max_bytes: int) -> dict[str, object]:
    if not root.is_dir() or root.is_symlink():
        raise BundleError(f"bundle root is not a directory: {root}")
    allowed = set(allowlist)
    files: list[Path] = []
    total = 0
    for entry in root.rglob("*"):
        relative = entry.relative_to(root)
        top = relative.parts[0]
        if top not in allowed:
            raise BundleError(f"path is outside the evidence allowlist: {relative}")
        if entry.is_symlink():
            raise BundleError(f"symlink is not allowed: {relative}")
        if entry.is_file():
            files.append(entry)
            total += entry.stat().st_size
        elif not entry.is_dir():
            raise BundleError(f"unsupported bundle entry: {relative}")
    if total > max_bytes:
        raise BundleError(f"evidence bundle exceeds byte limit: {total} > {max_bytes}")
    required = {"status.json", "graph-results.json"}
    missing = sorted(path for path in required if not (root / path).is_file())
    if missing:
        raise BundleError(f"required evidence files are missing: {missing}")
    try:
        status = json.loads((root / "status.json").read_text(encoding="utf-8"))
        graph = json.loads((root / "graph-results.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise BundleError(f"malformed JSON evidence: {error}") from error
    if status.get("schemaVersion") != 1 or graph.get("schemaVersion") != 1:
        raise BundleError("unsupported evidence schema")
    return {"files": len(files), "bytes": total, "sha256": {str(file.relative_to(root)): digest(file) for file in files}}


def self_test() -> None:
    with tempfile.TemporaryDirectory(prefix="consumer-evidence-") as directory:
        root = Path(directory)
        (root / "status.json").write_text('{"schemaVersion":1}\n', encoding="utf-8")
        (root / "graph-results.json").write_text('{"schemaVersion":1,"checks":[]}\n', encoding="utf-8")
        (root / "graph-logs").mkdir()
        verify_bundle(root, list(DEFAULT_ALLOWLIST), DEFAULT_MAX_BYTES)
        (root / "secret.txt").write_text("no", encoding="utf-8")
        try:
            verify_bundle(root, list(DEFAULT_ALLOWLIST), DEFAULT_MAX_BYTES)
        except BundleError:
            pass
        else:
            raise AssertionError("unexpected bundle file was accepted")
        (root / "secret.txt").unlink()
        (root / "link").symlink_to(root / "status.json")
        try:
            verify_bundle(root, list(DEFAULT_ALLOWLIST) + ["link"], DEFAULT_MAX_BYTES)
        except BundleError:
            pass
        else:
            raise AssertionError("symlink was accepted")
    print("CONSUMER_EVIDENCE_BUNDLE_SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--allowlist", nargs="+", default=list(DEFAULT_ALLOWLIST))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
            return 0
        result = verify_bundle(args.root, args.allowlist, args.max_bytes)
        print(f"CONSUMER_EVIDENCE_BUNDLE_OK:files={result['files']}:bytes={result['bytes']}")
        return 0
    except (BundleError, OSError, ValueError) as error:
        print(f"CONSUMER_EVIDENCE_BUNDLE_FAILED:{error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
