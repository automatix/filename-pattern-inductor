"""The documented Folder locations examples must pass the check the skill runs before saving."""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from folder_locations import LABEL, check  # noqa: E402


@pytest.mark.parametrize("name", ["SKILL.md", "README.md"])
def test_documented_examples_are_valid(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    blocks = [block for block in re.findall(r"^```\n(.*?)^```$", text, re.DOTALL | re.MULTILINE) if LABEL in block]
    assert blocks, f"{name} shows no Folder locations example"
    for block in blocks:
        assert check(block) == []
