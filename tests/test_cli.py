import json
from pathlib import Path

from bitwarden_deduplicator.cli import main


def _run(input_path: Path, *extra: str) -> int:
    return main([str(input_path), *extra])


def test_end_to_end(vault_path: Path, tmp_path: Path):
    out = tmp_path / "out.json"
    rep = tmp_path / "out.report.json"
    assert _run(vault_path, "-o", str(out), "--report", str(rep)) == 0

    data = json.loads(out.read_text())
    ids = [it["id"] for it in data["items"]]

    # g1/g2/g3 merged → kept g2 (latest revision)
    assert "g2" in ids
    assert "g1" not in ids
    assert "g3" not in ids

    # password conflict → both kept
    assert "gh1" in ids and "gh2" in ids

    # cross-domain multi-URI: x1 merges into github.com group with y1; z1 solo
    assert "z1" in ids
    assert ("x1" in ids) ^ ("y1" in ids)  # one kept, the other removed

    # passthrough items kept
    assert "n1" in ids
    assert "nouri" in ids

    report = json.loads(rep.read_text())
    assert report["stats"]["input"] == 10
    assert report["stats"]["output"] == len(data["items"])
    assert report["stats"]["input"] - report["stats"]["output"] == sum(
        len(m["removed_ids"]) for m in report["merged"]
    )
    assert any(c["reason"] == "password mismatch" for c in report["conflicts"])
    assert report["passthrough_count"] == 2


def test_default_paths(vault_path: Path):
    assert _run(vault_path) == 0
    out = vault_path.with_name("vault.dedup.json")
    rep = vault_path.with_name("vault.dedup.report.json")
    assert out.exists()
    assert rep.exists()


def test_idempotent(vault_path: Path, tmp_path: Path):
    out1 = tmp_path / "o1.json"
    rep1 = tmp_path / "o1.report.json"
    out2 = tmp_path / "o2.json"
    rep2 = tmp_path / "o2.report.json"

    assert _run(vault_path, "-o", str(out1), "--report", str(rep1)) == 0
    assert _run(out1, "-o", str(out2), "--report", str(rep2)) == 0

    assert out1.read_bytes() == out2.read_bytes()
    r2 = json.loads(rep2.read_text())
    assert r2["stats"]["input"] == r2["stats"]["output"]
    assert r2["merged"] == []


def test_invalid_json(tmp_path: Path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert _run(bad) == 1


def test_missing_items(tmp_path: Path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"folders": []}))
    assert _run(bad) == 2


def test_missing_file(tmp_path: Path):
    assert _run(tmp_path / "nope.json") == 1
