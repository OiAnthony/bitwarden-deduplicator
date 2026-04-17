"""Shared pytest fixtures: a small synthetic Bitwarden vault."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest


def _login(
    *,
    item_id: str,
    name: str,
    username: str | None,
    password: str | None,
    uris: list[str],
    revision: str = "2025-01-01T00:00:00.000Z",
    notes: str | None = None,
    totp: str | None = None,
    folder_id: str | None = None,
    favorite: bool = False,
    fields: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "id": item_id,
        "type": 1,
        "name": name,
        "notes": notes,
        "favorite": favorite,
        "folderId": folder_id,
        "fields": fields or [],
        "revisionDate": revision,
        "login": {
            "username": username,
            "password": password,
            "totp": totp,
            "uris": [{"match": None, "uri": u} for u in uris],
        },
    }


def _note(item_id: str, name: str) -> dict[str, Any]:
    return {
        "id": item_id,
        "type": 2,
        "name": name,
        "notes": "top secret",
        "favorite": False,
        "folderId": None,
        "fields": [],
        "revisionDate": "2025-01-01T00:00:00.000Z",
        "secureNote": {"type": 0},
    }


@pytest.fixture
def vault() -> dict[str, Any]:
    """Vault with (a) duplicates (b) subdomain variants (c) password conflict
    (d) cross-domain multi-uri item (e) secure note."""
    items = [
        # (a+b) Google: 3 subdomain variants, identical creds → merge
        _login(
            item_id="g1",
            name="Google Account Login Page",
            username="alice@x.com",
            password="P",
            uris=["https://mail.google.com"],
            revision="2025-01-01T10:00:00.000Z",
        ),
        _login(
            item_id="g2",
            name="Google",
            username="alice@x.com",
            password="P",
            uris=["https://accounts.google.com"],
            revision="2025-03-01T10:00:00.000Z",
        ),
        _login(
            item_id="g3",
            name="",
            username="alice@x.com",
            password="P",
            uris=["google.com"],
            revision="2025-02-01T10:00:00.000Z",
        ),
        # (c) password conflict on github.com / bob
        _login(
            item_id="gh1",
            name="GitHub",
            username="bob",
            password="pw1",
            uris=["https://github.com"],
        ),
        _login(
            item_id="gh2",
            name="GitHub",
            username="bob",
            password="pw2",
            uris=["https://github.com/login"],
        ),
        # (d) cross-domain multi-URI: only github.com counts
        _login(
            item_id="x1",
            name="X",
            username="carol",
            password="pwX",
            uris=["https://github.com", "https://gitlab.com"],
        ),
        _login(
            item_id="y1",
            name="Y",
            username="carol",
            password="pwX",
            uris=["https://github.com/carol"],
        ),
        _login(
            item_id="z1",
            name="Z",
            username="carol",
            password="pwX",
            uris=["https://gitlab.com/carol"],
        ),
        # (e) secure note passthrough
        _note("n1", "My Recovery Phrase"),
        # Login without URIs → passthrough
        _login(
            item_id="nouri",
            name="Legacy",
            username="u",
            password="p",
            uris=[],
        ),
    ]
    return {
        "encrypted": False,
        "folders": [],
        "items": items,
    }


@pytest.fixture
def vault_path(tmp_path: Path, vault: dict[str, Any]) -> Path:
    p = tmp_path / "vault.json"
    p.write_text(json.dumps(vault), encoding="utf-8")
    return p


@pytest.fixture
def make_login():
    return _login


@pytest.fixture
def clone_vault():
    return copy.deepcopy
