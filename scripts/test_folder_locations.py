"""Unit and CLI-level tests for folder_locations.py. All paths are invented."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from folder_locations import check

SCRIPT_PATH = Path(__file__).resolve().parent / "folder_locations.py"
VALID = "- **Folder locations:** `<DocsRoot>/<YYYY>/`, `<DocsRoot>/Archive/<YYYY>/`"
TABLE = "## Abstract rules\n\n| IF | THEN target path | THEN target filename |\n|---|---|---|\n| a | `b/` | `c` |\n"


@pytest.mark.parametrize(
    "preamble",
    [
        VALID,
        VALID.removeprefix("- "),
        VALID + "\n- **Folder locations:** `<A1>/<Client>`, `<A1>/old/<Client>`, `<A1>/older/<Client>`",
        "Scan roots: 1. Folder locations are not listed.",
    ],
    ids=["one line", "no bullet", "two groups", "line missing"],
)
def test_valid(preamble):
    assert check(f"{preamble}\n\n{TABLE}") == []


@pytest.mark.parametrize(
    "line, message",
    [
        ("- **Folder locations:** `<DocsRoot>/<YYYY>/`", "at least two paths"),
        ("- **Folder locations:**", "at least two paths"),
        ("- **Folder locations:** `<DocsRoot>/<YYYY>/`, `<DocsRoot>/Archive/`", "same placeholders"),
        ("- **Folder locations:** `D:/docs/<YYYY>/`, `D:/docs/Archive/<YYYY>/`", "root placeholder"),
        ("- **Folder locations:** `<Docs Root>/<YYYY>/`, `<Docs Root>/Archive/<YYYY>/`", "root placeholder"),
        ("- **Folder locations:** `<DocsRoot>/<YYYY>/`, `<DocsRoot>/<YYYY>`", "listed twice"),
        (VALID + ", <DocsRoot>/old/<YYYY>/", "own backticks"),
        (VALID.replace("Folder locations", "Folder Locations"), "label must read exactly"),
        (VALID.replace("**", ""), "label must read exactly"),
    ],
)
def test_invalid(line, message):
    errors = check(f"intro\n{line}\n\n{TABLE}")
    assert errors
    assert all(error.startswith("line 2: ") and message in error for error in errors)


def test_line_below_the_rules_heading_is_rejected():
    errors = check(f"{TABLE}\n{VALID}\n")
    assert len(errors) == 1 and "before the 'Abstract rules' heading" in errors[0]


@pytest.mark.parametrize("line, code", [(VALID, 0), ("**Folder locations:** `D:/docs/`", 1)])
def test_cli_exit_code(tmp_path, line, code):
    file = tmp_path / "rules.md"
    file.write_text(f"{line}\n\n{TABLE}", encoding="utf-8")
    proc = subprocess.run([sys.executable, str(SCRIPT_PATH), str(file)], capture_output=True, text=True, check=False)
    assert proc.returncode == code
    assert bool(proc.stderr) == bool(code)
