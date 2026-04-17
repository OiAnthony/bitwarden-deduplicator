"""Build the dedup audit report."""

from __future__ import annotations

from typing import Any


def build_report(
    input_count: int,
    output_count: int,
    merged_groups: list[dict[str, Any]],
    conflicts: list[dict[str, Any]],
    passthrough_count: int,
) -> dict[str, Any]:
    """Assemble the audit report dictionary."""
    return {
        "merged": merged_groups,
        "conflicts": conflicts,
        "passthrough_count": passthrough_count,
        "stats": {
            "input": input_count,
            "output": output_count,
            "merged_groups": len(merged_groups),
        },
    }
