"""Grouping: classify items and build the dedup index."""

from __future__ import annotations

from collections import defaultdict
from typing import Any
from urllib.parse import urlparse

import tldextract

_extractor = tldextract.TLDExtract(suffix_list_urls=(), fallback_to_snapshot=True)


def normalize_domain(uri: str) -> str | None:
    """Return the registrable domain of ``uri`` (lower-cased).

    Returns ``None`` when the URI has no host.  Falls back to the raw host for
    IPs, ``localhost``, and other hostnames that have no registrable domain.
    """
    if not uri:
        return None
    candidate = uri if "://" in uri else f"//{uri}"
    try:
        host = urlparse(candidate).hostname
    except ValueError:
        return None
    if not host:
        return None
    host = host.lower()
    ext = _extractor(host)
    registered = ext.top_domain_under_public_suffix
    if registered:
        return registered.lower()
    return host


def _first_uri(item: dict[str, Any]) -> str | None:
    login = item.get("login") or {}
    uris = login.get("uris") or []
    if not uris:
        return None
    first = uris[0]
    if not isinstance(first, dict):
        return None
    uri = first.get("uri")
    return uri if isinstance(uri, str) and uri else None


def is_groupable_login(item: dict[str, Any]) -> bool:
    """A login item with a non-empty first URI and non-empty username."""
    if item.get("type") != 1:
        return False
    login = item.get("login") or {}
    username = login.get("username")
    if not isinstance(username, str) or not username:
        return False
    return _first_uri(item) is not None


def group_key(item: dict[str, Any]) -> tuple[str, str, str] | None:
    """Return ``(domain, username, password)`` key, or ``None`` if ungroupable."""
    if not is_groupable_login(item):
        return None
    uri = _first_uri(item)
    assert uri is not None
    domain = normalize_domain(uri)
    if domain is None:
        return None
    login = item["login"]
    username = login["username"]
    password = login.get("password") or ""
    return (domain, username, password)


def partition(
    items: list[dict[str, Any]],
) -> tuple[list[tuple[int, dict[str, Any]]], list[tuple[int, dict[str, Any]]]]:
    """Split items into ``(groupable, passthrough)`` preserving original indices."""
    groupable: list[tuple[int, dict[str, Any]]] = []
    passthrough: list[tuple[int, dict[str, Any]]] = []
    for idx, item in enumerate(items):
        if is_groupable_login(item) and group_key(item) is not None:
            groupable.append((idx, item))
        else:
            passthrough.append((idx, item))
    return groupable, passthrough


def build_index(
    groupable: list[tuple[int, dict[str, Any]]],
) -> dict[tuple[str, str, str], list[tuple[int, dict[str, Any]]]]:
    """Index groupable items by ``(domain, username, password)``."""
    index: dict[tuple[str, str, str], list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for idx, item in groupable:
        key = group_key(item)
        if key is None:
            continue
        index[key].append((idx, item))
    return dict(index)


def find_password_conflicts(
    index: dict[tuple[str, str, str], list[tuple[int, dict[str, Any]]]],
) -> list[dict[str, Any]]:
    """Find clusters with the same ``(domain, username)`` but different passwords."""
    by_du: dict[tuple[str, str], list[tuple[str, list[tuple[int, dict[str, Any]]]]]] = defaultdict(list)
    for (domain, username, password), entries in index.items():
        by_du[(domain, username)].append((password, entries))

    conflicts: list[dict[str, Any]] = []
    for (domain, username), buckets in by_du.items():
        if len(buckets) < 2:
            continue
        item_ids: list[str] = []
        for _password, entries in buckets:
            for _idx, item in entries:
                item_id = item.get("id")
                if isinstance(item_id, str):
                    item_ids.append(item_id)
        conflicts.append(
            {
                "group_key": {"domain": domain, "username": username},
                "item_ids": item_ids,
                "reason": "password mismatch",
            }
        )
    conflicts.sort(key=lambda c: (c["group_key"]["domain"], c["group_key"]["username"]))
    return conflicts
