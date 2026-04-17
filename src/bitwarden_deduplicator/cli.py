"""CLI entry point for bitwarden-dedup."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from .grouping import build_index, find_password_conflicts, group_key, partition
from .io import InvalidVaultError, load_vault, write_report, write_vault
from .merging import merge_group
from .report import build_report


def _default_output(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}.dedup.json")


def _default_report(output_path: Path) -> Path:
    stem = output_path.stem
    return output_path.with_name(f"{stem}.report{output_path.suffix}")


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bitwarden-dedup",
        description="Deduplicate a Bitwarden JSON export offline.",
    )
    parser.add_argument("input", type=Path, help="Path to the Bitwarden JSON export")
    parser.add_argument(
        "-o", "--output", type=Path, default=None, help="Dedup output path"
    )
    parser.add_argument(
        "--report", type=Path, default=None, help="Audit report output path"
    )
    return parser.parse_args(argv)


def _dedup(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    items: list[dict[str, Any]] = data["items"]
    groupable, passthrough = partition(items)
    index = build_index(groupable)

    # Preserve order by the first appearance of each group key.
    key_first_index: dict[tuple[str, str, str], int] = {}
    for idx, item in groupable:
        key = group_key(item)
        if key is not None and key not in key_first_index:
            key_first_index[key] = idx

    output_entries: list[tuple[int, dict[str, Any]]] = []
    merged_report: list[dict[str, Any]] = []

    for key, entries in index.items():
        group_items = [it for _i, it in entries]
        merged_item = merge_group(group_items)
        first_idx = key_first_index[key]
        output_entries.append((first_idx, merged_item))
        if len(entries) >= 2:
            kept_id = merged_item.get("id")
            removed_ids = [
                it.get("id") for _i, it in entries if it.get("id") != kept_id
            ]
            merged_report.append(
                {
                    "kept_id": kept_id,
                    "removed_ids": removed_ids,
                    "group_key": {
                        "domain": key[0],
                        "username": key[1],
                        "password_sha256_prefix": _hash_prefix(key[2]),
                    },
                }
            )

    for idx, item in passthrough:
        output_entries.append((idx, item))

    output_entries.sort(key=lambda t: t[0])
    out_items = [it for _i, it in output_entries]

    conflicts = find_password_conflicts(index)

    new_vault: dict[str, Any] = {}
    for k, v in data.items():
        new_vault[k] = v
    new_vault["items"] = out_items

    report = build_report(
        input_count=len(items),
        output_count=len(out_items),
        merged_groups=merged_report,
        conflicts=conflicts,
        passthrough_count=len(passthrough),
    )
    return new_vault, report


def _hash_prefix(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    input_path: Path = args.input
    output_path: Path = args.output or _default_output(input_path)
    report_path: Path = args.report or _default_report(output_path)

    try:
        data = load_vault(input_path)
    except FileNotFoundError:
        print(f"error: input not found: {input_path}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        return 1
    except InvalidVaultError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    new_vault, report = _dedup(data)

    try:
        write_vault(output_path, new_vault)
        write_report(report_path, report)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
