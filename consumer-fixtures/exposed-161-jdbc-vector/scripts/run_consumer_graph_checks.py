#!/usr/bin/env python3
"""Run bounded online/offline graph checks with explicit prerequisites."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Any


MAX_LOG_BYTES = 1024 * 1024
CHECK_IDS = (
    "published-graph-online",
    "provenance-postflight",
    "dependency-report",
    "exposed-jdbc-insight",
    "mysql-vector-insight",
    "repository-contract",
)


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
        temporary = Path(handle.name)
    temporary.replace(path)


def run_command(command: list[str], log_path: Path, timeout: int, max_log_bytes: int) -> dict[str, Any]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        output = completed.stdout + completed.stderr
        timed_out = False
        exit_code = completed.returncode
    except subprocess.TimeoutExpired as error:
        output = (error.stdout or "") + (error.stderr or "") + "\nTIMEOUT\n"
        timed_out = True
        exit_code = None
    encoded = output.encode("utf-8", "replace")
    if len(encoded) > max_log_bytes:
        log_path.write_bytes(encoded[:max_log_bytes])
        return {"state": "failure", "exitCode": exit_code, "timedOut": timed_out, "logPath": str(log_path), "reason": "log-byte-limit"}
    log_path.write_bytes(encoded)
    state = "failure" if timed_out or exit_code != 0 else "success"
    return {"state": state, "exitCode": exit_code, "timedOut": timed_out, "logPath": str(log_path)}


def execute(args: argparse.Namespace) -> int:
    fixture = Path(args.fixture).resolve()
    results_path = Path(args.results_path).resolve()
    log_dir = Path(args.log_dir).resolve()
    gradle = str(Path(args.gradle).resolve())
    results = {"schemaVersion": 1, "checks": [{"id": check_id, "state": "not_run", "exitCode": None, "logPath": None} for check_id in CHECK_IDS]}
    by_id = {record["id"]: record for record in results["checks"]}
    common = ["--no-daemon", "--no-configuration-cache", "--console=plain"]
    commands = {
        "published-graph-online": [gradle, "-p", str(fixture), "assertPublishedGraph", "writeResolvedSnapshotArtifacts", "--refresh-dependencies", "--dependency-verification=strict", *common],
        "provenance-postflight": [sys.executable, str(fixture / "scripts/verify_upstream_provenance.py"), "--root", str(fixture / "scripts")],
        "dependency-report": [gradle, "-p", str(fixture), "dependencies", "--configuration", "testRuntimeClasspath", "--offline", "--dependency-verification=strict", *common],
        "exposed-jdbc-insight": [gradle, "-p", str(fixture), "dependencyInsight", "--dependency", "org.jetbrains.exposed:exposed-jdbc", "--configuration", "testRuntimeClasspath", "--offline", "--dependency-verification=strict", *common],
        "mysql-vector-insight": [gradle, "-p", str(fixture), "dependencyInsight", "--dependency", "bluetape4k-exposed-mysql8", "--configuration", "testRuntimeClasspath", "--offline", "--dependency-verification=strict", *common],
        "repository-contract": [sys.executable, str(fixture / "scripts/verify_consumer_repository_contract.py"), "--root", str(fixture)],
    }
    for check_id in ("published-graph-online", "repository-contract"):
        by_id[check_id].update(run_command(commands[check_id], log_dir / f"{check_id}.log", args.command_timeout_seconds, args.max_log_bytes))
    if by_id["published-graph-online"]["state"] == "success":
        by_id["provenance-postflight"].update(run_command(commands["provenance-postflight"], log_dir / "provenance-postflight.log", args.command_timeout_seconds, args.max_log_bytes))
    if by_id["published-graph-online"]["state"] == "success" and by_id["provenance-postflight"]["state"] == "success":
        for check_id in ("dependency-report", "exposed-jdbc-insight", "mysql-vector-insight"):
            by_id[check_id].update(run_command(commands[check_id], log_dir / f"{check_id}.log", args.command_timeout_seconds, args.max_log_bytes))
    raw_receipt = fixture / "build/verification/resolved-snapshot-artifacts.json"
    normalized_receipt = Path(args.resolved_receipt_path).resolve()
    if by_id["published-graph-online"]["state"] == "success" and raw_receipt.is_file():
        normalized_receipt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(raw_receipt, normalized_receipt)
    atomic_json(results_path, results)
    return 0 if all(record["state"] == "success" for record in results["checks"]) else 1


def self_test() -> None:
    with tempfile.TemporaryDirectory(prefix="consumer-graph-") as directory:
        root = Path(directory)
        fixture = root / "fixture"
        scripts = fixture / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "verify_upstream_provenance.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
        (scripts / "verify_consumer_repository_contract.py").write_text("print('ok')\n", encoding="utf-8")
        gradle = root / "gradle"
        gradle.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        gradle.chmod(0o755)
        args = argparse.Namespace(
            fixture=str(fixture), results_path=str(root / "results.json"), log_dir=str(root / "logs"), gradle=str(gradle),
            resolved_receipt_path=str(root / "verified-snapshot-artifacts.json"),
            command_timeout_seconds=10, max_log_bytes=1024,
        )
        if execute(args) == 0:
            raise AssertionError("failed online graph was accepted")
        payload = json.loads((root / "results.json").read_text(encoding="utf-8"))
        by_id = {record["id"]: record for record in payload["checks"]}
        if by_id["published-graph-online"]["state"] != "failure":
            raise AssertionError("online failure was not recorded")
        if by_id["provenance-postflight"]["state"] != "not_run":
            raise AssertionError("provenance prerequisite was not enforced")
        if by_id["repository-contract"]["state"] != "success":
            raise AssertionError("independent repository check did not run")
    print("CONSUMER_GRAPH_SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--gradle", default="./gradlew")
    parser.add_argument("--fixture", default="consumer-fixtures/exposed-161-jdbc-vector")
    parser.add_argument("--results-path", default="build/consumer-fixture-evidence/graph-results.json")
    parser.add_argument("--resolved-receipt-path", default="build/consumer-fixture-evidence/verified-snapshot-artifacts.json")
    parser.add_argument("--log-dir", default="build/consumer-fixture-evidence/graph-logs")
    parser.add_argument("--command-timeout-seconds", type=int, default=600)
    parser.add_argument("--max-log-bytes", type=int, default=MAX_LOG_BYTES)
    parser.add_argument("--max-evidence-bytes", type=int, default=16 * 1024 * 1024)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    return execute(args)


if __name__ == "__main__":
    raise SystemExit(main())
