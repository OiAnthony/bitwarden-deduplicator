from bitwarden_deduplicator.merging import merge_group


def _login(**over):
    base = {
        "id": "x",
        "type": 1,
        "name": "N",
        "notes": None,
        "favorite": False,
        "folderId": None,
        "fields": [],
        "revisionDate": "2025-01-01T00:00:00.000Z",
        "login": {"username": "u", "password": "p", "totp": None, "uris": []},
    }
    base.update(over)
    return base


def test_single_item_group_is_copy():
    it = _login(id="a")
    out = merge_group([it])
    assert out == it
    assert out is not it


def test_shortest_name_wins():
    a = _login(id="a", name="Google Account Login")
    b = _login(id="b", name="Google")
    c = _login(id="c", name="")
    out = merge_group([a, b, c])
    assert out["name"] == "Google"


def test_uris_union_preserves_order_and_dedupes():
    a = _login(id="a")
    a["login"]["uris"] = [{"uri": "A"}]
    b = _login(id="b")
    b["login"]["uris"] = [{"uri": "B"}, {"uri": "C"}]
    c = _login(id="c")
    c["login"]["uris"] = [{"uri": "B"}, {"uri": "D"}]
    out = merge_group([a, b, c])
    assert [u["uri"] for u in out["login"]["uris"]] == ["A", "B", "C", "D"]


def test_latest_revision_primary_id_wins():
    a = _login(id="a", revisionDate="2025-01-01T00:00:00.000Z")
    b = _login(id="b", revisionDate="2025-06-01T00:00:00.000Z")
    c = _login(id="c", revisionDate="2025-03-01T00:00:00.000Z")
    out = merge_group([a, b, c])
    assert out["id"] == "b"
    assert out["revisionDate"] == "2025-06-01T00:00:00.000Z"


def test_favorite_logical_or_and_first_nonempty_fields():
    a = _login(id="a", favorite=False, notes=None, folderId=None)
    a["login"]["totp"] = None
    b = _login(id="b", favorite=True, notes="hello", folderId="F")
    b["login"]["totp"] = "OTP"
    out = merge_group([a, b])
    assert out["favorite"] is True
    assert out["notes"] == "hello"
    assert out["folderId"] == "F"
    assert out["login"]["totp"] == "OTP"


def test_fields_unioned_by_name():
    a = _login(id="a")
    a["fields"] = [{"name": "k1", "value": "v1", "type": 0}]
    b = _login(id="b")
    b["fields"] = [
        {"name": "k1", "value": "other", "type": 0},
        {"name": "k2", "value": "v2", "type": 0},
    ]
    out = merge_group([a, b])
    names = [f["name"] for f in out["fields"]]
    assert names == ["k1", "k2"]
    assert out["fields"][0]["value"] == "v1"
