#!/usr/bin/env python3
"""Check that the standalone fixture cannot silently resolve local projects."""

from __future__ import annotations

import argparse
from pathlib import Path


SNAPSHOT_URL = "https://central.sonatype.com/repository/maven-snapshots/"
BLUETAPE_GROUPS = ("io.github.bluetape4k", "io.github.bluetape4k.exposed")


class ContractError(RuntimeError):
    pass


def validate_settings(text: str) -> None:
    if SNAPSHOT_URL not in text:
        raise ContractError("Central Snapshots repository URL is missing")
    for group in BLUETAPE_GROUPS:
        if f'includeGroup("{group}")' not in text:
            raise ContractError(f"exclusiveContent filter is missing {group}")
    if "mavenLocal()" in text:
        raise ContractError("mavenLocal() is forbidden in the standalone fixture")
    if "includeBuild(" in text or "dependencySubstitution" in text:
        raise ContractError("composite-build substitution is forbidden in the standalone fixture")
    exclusive_content = text[text.find("exclusiveContent {") :] if "exclusiveContent {" in text else ""
    if "artifact()" in exclusive_content:
        raise ContractError("metadata-less artifact fallback is forbidden")


def validate_build(text: str) -> None:
    required = (
        "ProjectComponentIdentifier",
        "ModuleComponentIdentifier",
        "unsupported component identifier",
        "non-root project components are forbidden",
        "UnresolvedDependencyResult",
        "approved-dependency-closure.json",
        "bluetape4k-exposed-mysql8",
        "com.mysql:mysql-connector-j",
    )
    missing = [marker for marker in required if marker not in text]
    if missing:
        raise ContractError(f"fail-closed graph guard markers are missing: {missing}")


def validate_fixture(root: Path) -> None:
    validate_settings((root / "settings.gradle.kts").read_text(encoding="utf-8"))
    validate_build((root / "build.gradle.kts").read_text(encoding="utf-8"))


def self_test() -> None:
    good_settings = f'''repositories {{ exclusiveContent {{ forRepository {{ maven {{ url = uri("{SNAPSHOT_URL}") }} }} filter {{ includeGroup("io.github.bluetape4k") includeGroup("io.github.bluetape4k.exposed") }} }} }}'''
    validate_settings(good_settings)
    for bad in (good_settings.replace(SNAPSHOT_URL, "https://example.invalid/"), good_settings + "\nmavenLocal()", good_settings + "\nincludeBuild(\"../included\")", good_settings + "\nartifact()"):
        try:
            validate_settings(bad)
        except ContractError:
            pass
        else:
            raise AssertionError("negative repository contract was accepted")
    good_build = " ".join(
        (
            "ProjectComponentIdentifier",
            "ModuleComponentIdentifier",
            "unsupported component identifier",
            "non-root project components are forbidden",
            "UnresolvedDependencyResult",
            "approved-dependency-closure.json",
            "bluetape4k-exposed-mysql8",
            "com.mysql:mysql-connector-j",
        ),
    )
    validate_build(good_build)
    try:
        validate_build(good_build.replace("ModuleComponentIdentifier", ""))
    except ContractError:
        pass
    else:
        raise AssertionError("negative component guard was accepted")
    print("REPOSITORY_CONTRACT_SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        validate_fixture(args.root)
    except (ContractError, OSError) as error:
        print(f"REPOSITORY_CONTRACT_FAILED:{error}")
        return 1
    print("REPOSITORY_CONTRACT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
