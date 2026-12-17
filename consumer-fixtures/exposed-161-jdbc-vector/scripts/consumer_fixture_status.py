#!/usr/bin/env python3
"""Create retry-aware status receipts for the JDBC consumer fixture."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


MAX_LOG_BYTES = 1024 * 1024
MAX_EVIDENCE_BYTES = 16 * 1024 * 1024
CHECK_IDS = (
    "published-graph-online",
    "provenance-postflight",
    "dependency-report",
    "exposed-jdbc-insight",
    "mysql-vector-insight",
    "repository-contract",
)
STEP_NAMES = ("provenance", "graph", "compile", "test")
PREREQUISITES = {"provenance": (), "graph": ("provenance",), "compile": ("graph",), "test": ("compile",)}
SUPPORTED_OUTCOMES = {"success", "failure", "cancelled", "skipped", "not_run"}


class StatusError(RuntimeError):
    pass


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
        temporary = Path(handle.name)
    temporary.replace(path)


def identity(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "repository": args.repository,
        "workflow": args.workflow,
        "job": args.job,
        "runId": str(args.run_id),
        "runAttempt": int(args.run_attempt),
        "event": args.event,
        "runHeadSha": args.run_head_sha,
        "sourceHeadSha": args.source_head_sha,
    }


def new_receipt(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "runAttempt": int(args.run_attempt),
        "identity": identity(args),
        "steps": {name: {"state": "not_run", "rawOutcome": None} for name in STEP_NAMES},
        "graphChecks": [{"id": check_id, "state": "not_run", "exitCode": None, "logPath": None} for check_id in CHECK_IDS],
        "resolvedArtifactReceipt": None,
        "evidenceCompleteness": None,
        "junit": {"status": "not_run", "tests": None, "failures": None, "errors": None, "skipped": None},
    }


def normalize_outcome(raw: str | None, prerequisites_ok: bool) -> tuple[str, str | None]:
    if raw is None or raw == "":
        return "not_run", raw
    if raw not in SUPPORTED_OUTCOMES:
        return "failure", raw
    if raw == "cancelled":
        return "failure", raw
    if raw == "skipped" and not prerequisites_ok:
        return "not_run", raw
    return raw, raw


def file_sha256(path: Path, max_bytes: int = MAX_LOG_BYTES) -> str:
    if path.is_symlink() or not path.is_file():
        raise StatusError(f"evidence path is not a regular file: {path}")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(64 * 1024):
            size += len(chunk)
            if size > max_bytes:
                raise StatusError(f"evidence file exceeds byte limit: {path}")
            digest.update(chunk)
    return digest.hexdigest()


def junit_counts(root: Path) -> dict[str, Any]:
    files = sorted(root.rglob("*.xml")) if root.is_dir() else []
    if not files:
        return {"status": "not_run", "tests": None, "failures": None, "errors": None, "skipped": None}
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    try:
        for file in files:
            if file.is_symlink() or not file.is_file():
                raise StatusError(f"JUnit path is not a regular file: {file}")
            root_node = ET.parse(file).getroot()
            for key in totals:
                totals[key] += int(root_node.attrib.get(key, "0"))
    except (ET.ParseError, ValueError) as error:
        raise StatusError(f"invalid JUnit XML: {error}") from error
    return {"status": "success", **totals}


def load_graph_results(path: Path, evidence_root: Path) -> tuple[list[dict[str, Any]], list[str], int]:
    evidence_root = evidence_root.resolve()
    if not path.is_file() or path.is_symlink():
        raise StatusError(f"graph result is missing: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise StatusError(f"invalid graph result JSON: {error}") from error
    records = payload.get("checks") if isinstance(payload, dict) else None
    if not isinstance(records, list) or {item.get("id") for item in records} != set(CHECK_IDS):
        raise StatusError("graph result does not contain the required checks")
    logs = []
    total_bytes = path.stat().st_size
    normalized = []
    for record in records:
        item = dict(record)
        log_path = Path(str(item.get("logPath", "")))
        if not log_path.is_absolute():
            log_path = evidence_root / log_path
        log_path = log_path.resolve()
        digest = file_sha256(log_path)
        total_bytes += log_path.stat().st_size
        logs.append(str(log_path))
        item["logPath"] = str(log_path.relative_to(evidence_root))
        item["logSha256"] = digest
        normalized.append(item)
    if total_bytes > MAX_EVIDENCE_BYTES:
        raise StatusError("graph evidence exceeds total byte limit")
    return normalized, logs, total_bytes


def finalize(args: argparse.Namespace) -> int:
    output = Path(args.output)
    evidence_root = Path(args.evidence_root).resolve()
    if not output.is_file():
        raise StatusError(f"initial status receipt is missing: {output}")
    receipt = json.loads(output.read_text(encoding="utf-8"))
    expected_identity = identity(args)
    if receipt.get("identity") != expected_identity:
        raise StatusError("finalizer identity differs from initialized receipt")
    raw_outcomes = {
        "provenance": args.provenance_outcome,
        "graph": args.graph_outcome,
        "compile": args.compile_outcome,
        "test": args.test_outcome,
    }
    normalized_steps: dict[str, dict[str, Any]] = {}
    for name in STEP_NAMES:
        prerequisites_ok = all(normalized_steps[item]["state"] == "success" for item in PREREQUISITES[name])
        state, raw = normalize_outcome(raw_outcomes[name], prerequisites_ok)
        normalized_steps[name] = {"state": state, "rawOutcome": raw}
    receipt["steps"] = normalized_steps
    if args.graph_results:
        try:
            checks, _, _ = load_graph_results(Path(args.graph_results), evidence_root)
            receipt["graphChecks"] = checks
        except StatusError:
            receipt["evidenceCompleteness"] = {"complete": False, "missingFiles": [args.graph_results]}
    if args.resolved_artifact_receipt:
        receipt_path = Path(args.resolved_artifact_receipt)
        if receipt_path.is_file() and not receipt_path.is_symlink():
            receipt_path = receipt_path.resolve()
            receipt["resolvedArtifactReceipt"] = {
                "path": str(receipt_path.relative_to(evidence_root)),
                "sha256": file_sha256(receipt_path, max_bytes=MAX_EVIDENCE_BYTES),
            }
    receipt["junit"] = junit_counts(Path(args.junit_root))
    missing: list[str] = []
    if normalized_steps["graph"]["state"] == "success":
        if not args.graph_results or not Path(args.graph_results).is_file():
            missing.append(args.graph_results or "graph-results.json")
        if receipt["resolvedArtifactReceipt"] is None:
            missing.append(args.resolved_artifact_receipt or "verified-snapshot-artifacts.json")
        if any(item["logPath"] is None for item in receipt["graphChecks"]):
            missing.append("graph-logs")
    if normalized_steps["test"]["state"] == "success" and receipt["junit"]["status"] != "success":
        missing.append("junit")
    receipt["evidenceCompleteness"] = {"complete": not missing, "missingFiles": sorted(set(missing))}
    atomic_write_json(output, receipt)
    if any(step["state"] not in {"success", "skipped"} for step in normalized_steps.values()):
        return 1
    if not receipt["evidenceCompleteness"]["complete"]:
        return 1
    if receipt["junit"]["status"] == "success" and receipt["junit"]["tests"] <= receipt["junit"]["skipped"]:
        return 1
    return 0


def self_test() -> None:
    with tempfile.TemporaryDirectory(prefix="consumer-status-") as directory:
        root = Path(directory)
        args = argparse.Namespace(
            repository="bluetape4k/exposed-workshop", workflow="CI", job="consumer-fixture-jdbc-vector",
            event="pull_request", run_id="1", run_attempt=1, run_head_sha="run", source_head_sha="source",
        )
        receipt_path = root / "status.json"
        atomic_write_json(receipt_path, new_receipt(args))
        graph_results = root / "graph-results.json"
        logs = root / "graph-logs"
        logs.mkdir()
        checks = [{"id": check_id, "state": "success", "exitCode": 0, "logPath": str(logs / f"{check_id}.log")} for check_id in CHECK_IDS]
        for check in checks:
            Path(check["logPath"]).write_text("ok\n", encoding="utf-8")
        graph_results.write_text(json.dumps({"checks": checks}), encoding="utf-8")
        receipt_file = root / "verified-snapshot-artifacts.json"
        receipt_file.write_text("{}", encoding="utf-8")
        junit = root / "junit"
        junit.mkdir()
        (junit / "TEST-ok.xml").write_text('<testsuite tests="1" failures="0" errors="0" skipped="0"/>', encoding="utf-8")
        finalize_args = argparse.Namespace(**vars(args), output=str(receipt_path), evidence_root=str(root),
            graph_results=str(graph_results), resolved_artifact_receipt=str(receipt_file), junit_root=str(junit),
            provenance_outcome="success", graph_outcome="success", compile_outcome="success", test_outcome="success")
        if finalize(finalize_args) != 0:
            raise AssertionError("successful status fixture did not finalize")
        bad_values = vars(finalize_args).copy()
        bad_values["graph_results"] = str(root / "missing.json")
        bad_args = argparse.Namespace(**bad_values)
        if finalize(bad_args) == 0:
            raise AssertionError("missing graph evidence was accepted")
    print("CONSUMER_STATUS_SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--initialize", action="store_true")
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--run-id", required=False, default="0")
    parser.add_argument("--run-attempt", type=int, required=False, default=1)
    parser.add_argument("--repository", default="")
    parser.add_argument("--workflow", default="")
    parser.add_argument("--job", default="")
    parser.add_argument("--event", default="")
    parser.add_argument("--run-head-sha", default="")
    parser.add_argument("--source-head-sha", default="")
    parser.add_argument("--output", default="status.json")
    parser.add_argument("--evidence-root", default=".")
    parser.add_argument("--log-dir")
    parser.add_argument("--graph-results")
    parser.add_argument("--resolved-artifact-receipt")
    parser.add_argument("--junit-root", default=".")
    for name in STEP_NAMES:
        parser.add_argument(f"--{name}-outcome")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        if args.initialize:
            atomic_write_json(Path(args.output), new_receipt(args))
        if args.finalize:
            return finalize(args)
    except (StatusError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"CONSUMER_STATUS_FAILED:{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
