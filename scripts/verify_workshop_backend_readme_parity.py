#!/usr/bin/env python3
"""Validate the JDBC/R2DBC choice table and bilingual command parity."""

from __future__ import annotations

import argparse
import re
import tempfile
from pathlib import Path


START = "<!-- BACKEND-CHOICE-TABLE:START -->"
END = "<!-- BACKEND-CHOICE-TABLE:END -->"
REQUIRED = (
    "DataSource",
    "Database",
    "transaction { }",
    "IntEntity",
    "IntEntityClass",
    "newSuspendedTransaction",
    "JdbcTransaction",
    "ConnectionFactory",
    "R2dbcDatabase",
    "suspendTransaction { }",
    "withTransaction { }",
    "bluetape4k-exposed-r2dbc-dao",
    "ExperimentalR2dbcDaoApi",
    "https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc/README.md",
    "https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc-dao/README.md",
    "https://github.com/bluetape4k/bluetape4k-exposed/issues/1004",
)


class ParityError(RuntimeError):
    pass


def table_block(text: str) -> str:
    if text.count(START) != 1 or text.count(END) != 1:
        raise ParityError("backend choice markers must occur exactly once")
    block = text.split(START, 1)[1].split(END, 1)[0]
    missing = [token for token in REQUIRED if token not in block]
    if missing:
        raise ParityError(f"backend choice table is missing identifiers: {missing}")
    return block


def links(text: str) -> set[str]:
    return set(re.findall(r"\[[^\]]+\]\((https?://[^)]+)\)", text))


def commands(text: str) -> list[str]:
    output: list[str] = []
    for block in re.findall(r"```(?:bash|sh|shell)\s*\n(.*?)```", text, flags=re.IGNORECASE | re.DOTALL):
        current = ""
        for raw in block.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if current:
                current += " " + line
            else:
                current = line
            if current.endswith("\\"):
                current = current[:-1].rstrip()
                continue
            output.append(re.sub(r"\s+", " ", current))
            current = ""
        if current:
            output.append(re.sub(r"\s+", " ", current))
    return output


def verify(english: Path, korean: Path) -> None:
    english_text = english.read_text(encoding="utf-8")
    korean_text = korean.read_text(encoding="utf-8")
    english_block = table_block(english_text)
    korean_block = table_block(korean_text)
    if links(english_block) != links(korean_block):
        raise ParityError("backend table link targets differ between locales")
    if commands(english_text) != commands(korean_text):
        raise ParityError("ordered shell command lists differ between locales")


def self_test() -> None:
    english = """<!-- BACKEND-CHOICE-TABLE:START -->\nDataSource Database transaction { } IntEntity IntEntityClass newSuspendedTransaction JdbcTransaction ConnectionFactory R2dbcDatabase suspendTransaction { } withTransaction { } bluetape4k-exposed-r2dbc-dao ExperimentalR2dbcDaoApi [core](https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc/README.md) [dao](https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc-dao/README.md) [issue](https://github.com/bluetape4k/bluetape4k-exposed/issues/1004)\n<!-- BACKEND-CHOICE-TABLE:END -->\n```bash\n./gradlew test \\\n  --tests Example\n```\n"""
    korean = english.replace("DataSource", "DataSource 한국어")
    with tempfile.TemporaryDirectory(prefix="readme-parity-") as directory:
        root = Path(directory)
        en = root / "README.md"
        ko = root / "README.ko.md"
        en.write_text(english, encoding="utf-8")
        ko.write_text(korean, encoding="utf-8")
        verify(en, ko)
        ko.write_text(korean.replace("exposed/r2dbc/README.md", "exposed/other/README.md"), encoding="utf-8")
        try:
            verify(en, ko)
        except ParityError:
            pass
        else:
            raise AssertionError("link drift was accepted")
    print("WORKSHOP_BACKEND_README_SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--english", type=Path, default=Path("03-exposed-basic/exposed-dao-example/README.md"))
    parser.add_argument("--korean", type=Path, default=Path("03-exposed-basic/exposed-dao-example/README.ko.md"))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
            return 0
        verify(args.english, args.korean)
    except (ParityError, OSError) as error:
        print(f"WORKSHOP_BACKEND_README_FAILED:{error}")
        return 1
    print("WORKSHOP_BACKEND_README_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
