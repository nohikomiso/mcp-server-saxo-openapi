"""Release metadata consistency (pyproject, runtime, CHANGELOG, README, SPEC_FRESHNESS)."""

from __future__ import annotations

import re
import tomllib
import unittest
from pathlib import Path

from mcp_server_saxo_openapi import __version__

ROOT = Path(__file__).resolve().parents[1]


def _project_version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def _changelog_head_version() -> str:
    for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            return line.split()[1]
    raise AssertionError("CHANGELOG.md has no version heading")


def _spec_freshness_version() -> str:
    text = (ROOT / "SPEC_FRESHNESS.md").read_text(encoding="utf-8")
    m = re.search(r"\| `package_version` \| ([0-9]+\.[0-9]+\.[0-9]+) \|", text)
    assert m, "SPEC_FRESHNESS.md missing package_version row"
    return m.group(1)


def _readme_en_version() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"\*\*Version:\*\* ([0-9]+\.[0-9]+\.[0-9]+)", text)
    assert m, "README.md missing **Version:** X.Y.Z"
    return m.group(1)


def _readme_ja_version() -> str:
    text = (ROOT / "README.ja.md").read_text(encoding="utf-8")
    m = re.search(r"\*\*版 ([0-9]+\.[0-9]+\.[0-9]+)\*\*", text)
    assert m, "README.ja.md missing **版 X.Y.Z**"
    return m.group(1)


class TestReleaseMetadata(unittest.TestCase):
    def test_aligned(self) -> None:
        expected = _project_version()
        self.assertEqual(__version__, expected)
        self.assertEqual(_changelog_head_version(), expected)
        self.assertEqual(_spec_freshness_version(), expected)
        self.assertEqual(_readme_en_version(), expected)
        self.assertEqual(_readme_ja_version(), expected)


if __name__ == "__main__":
    unittest.main()