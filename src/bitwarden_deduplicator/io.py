"""JSON loaders and writers for Bitwarden export and audit report."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class InvalidVaultError(ValueError):
    """Raised when the input JSON does not look like a Bitwarden export."""


def load_vault(path: Path) -> dict[str, Any]:
    """Load a Bitwarden JSON export from ``path``.

    Validates that the top-level document contains ``folders`` and ``items`` arrays.
    """
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise InvalidVaultError("Top-level JSON must be an object")
    if "items" not in data or not isinstance(data["items"], list):
        raise InvalidVaultError("Missing or non-array 'items' field")
    if "folders" not in data or not isinstance(data["folders"], list):
        raise InvalidVaultError("Missing or non-array 'folders' field")
    return data


def write_vault(path: Path, data: dict[str, Any]) -> None:
    """Write a vault JSON document preserving insertion order."""
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=False)
        fh.write("\n")


def write_report(path: Path, report: dict[str, Any]) -> None:
    """Write the audit report JSON document."""
    with path.open("w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2, sort_keys=False)
        fh.write("\n")
