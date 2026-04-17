"""Field-level merging of login items sharing the same group key."""

from __future__ import annotations

import copy
from typing import Any


def _shortest_nonempty(values: list[str]) -> str:
    candidates = [v for v in values if isinstance(v, str) and v]
    if not candidates:
        return next((v for v in values if isinstance(v, str)), "")
    return min(candidates, key=len)


def _first_nonempty(values: list[Any]) -> Any:
    for v in values:
        if v:
            return v
    return values[0] if values else None


def _union_uris(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for uris in groups:
        for entry in uris or []:
            if not isinstance(entry, dict):
                continue
            uri = entry.get("uri")
            if not isinstance(uri, str):
                continue
            if uri in seen:
                continue
            seen.add(uri)
            out.append(copy.deepcopy(entry))
    return out


def _union_fields(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for fields in groups:
        for entry in fields or []:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            key = name if isinstance(name, str) else ""
            if key in seen:
                continue
            seen.add(key)
            out.append(copy.deepcopy(entry))
    return out


def _pick_primary(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Item with the latest ``revisionDate``; ties broken by first appearance."""
    best = items[0]
    for it in items[1:]:
        if (it.get("revisionDate") or "") > (best.get("revisionDate") or ""):
            best = it
    return best


def merge_group(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Merge a group of groupable login items into one output item.

    Single-item groups are returned as a deep copy of the input so downstream
    code can treat all groups uniformly.
    """
    if len(items) == 1:
        return copy.deepcopy(items[0])

    primary = _pick_primary(items)
    merged = copy.deepcopy(primary)

    merged["id"] = primary.get("id")
    merged["name"] = _shortest_nonempty([it.get("name", "") for it in items])
    merged["notes"] = _first_nonempty([it.get("notes") for it in items])
    merged["folderId"] = _first_nonempty([it.get("folderId") for it in items])
    merged["favorite"] = any(bool(it.get("favorite")) for it in items)
    merged["fields"] = _union_fields([it.get("fields") or [] for it in items])
    merged["revisionDate"] = max(
        (it.get("revisionDate") or "") for it in items
    )

    login_out = copy.deepcopy(primary.get("login") or {})
    login_out["totp"] = _first_nonempty(
        [(it.get("login") or {}).get("totp") for it in items]
    )
    login_out["uris"] = _union_uris(
        [(it.get("login") or {}).get("uris") or [] for it in items]
    )
    merged["login"] = login_out

    return merged
