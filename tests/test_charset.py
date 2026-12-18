from __future__ import annotations

import json
from pathlib import Path

import pytest

from heraldpica_charset import Charset, CharsetError, canonical_digest, load_charset, write_charset


def test_digest_is_order_sensitive_and_legacy_compatible(tmp_path: Path) -> None:
    left = tmp_path / "left.json"
    right = tmp_path / "right.json"
    left.write_text(json.dumps({"characters": ["甲", "乙", "丙"]}, ensure_ascii=False), encoding="utf-8")
    right.write_text(json.dumps({"characters": ["甲", "丙", "乙"]}, ensure_ascii=False), encoding="utf-8")
    a, b = load_charset(left), load_charset(right)
    assert a.digest == canonical_digest(["甲", "乙", "丙"])
    assert a.digest != b.digest
    assert a.ordering != b.ordering
    assert a.identity_status == "unknown"
    assert a.identity()["id"] == "unknown"


def test_legacy_order_matches_known_contract_digest(tmp_path: Path) -> None:
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps({"total": 3, "characters": ["甲", "乙", "丙"]}, ensure_ascii=False), encoding="utf-8")
    charset = load_charset(path)
    assert charset.classes == 3
    assert charset.identity() == {
        "schema_version": "heraldpica-charset-v1",
        "id": "unknown",
        "identity_status": "unknown",
        "classes": 3,
        "digest": canonical_digest(["甲", "乙", "丙"]),
        "ordering_sha256": charset.ordering,
    }


def test_duplicate_and_empty_are_rejected() -> None:
    with pytest.raises(CharsetError, match="duplicate"):
        Charset(characters=("甲", "甲"))
    with pytest.raises(CharsetError, match="at least one"):
        Charset(characters=())
    with pytest.raises(CharsetError, match="exactly one"):
        Charset(characters=("甲乙",))


def test_declared_digest_or_count_mismatch_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"classes": 2, "digest": "0" * 16, "characters": ["甲"]}), encoding="utf-8")
    with pytest.raises(CharsetError, match="classes"):
        load_charset(path)
    path.write_text(json.dumps({"digest": "0" * 16, "characters": ["甲"]}), encoding="utf-8")
    with pytest.raises(CharsetError, match="digest"):
        load_charset(path)


def test_write_roundtrip_and_index_stability(tmp_path: Path) -> None:
    charset = Charset(characters=("乙", "甲"), id="charset@2", relations={"variants": {"甲": "甲"}})
    target = write_charset(charset, tmp_path / "nested" / "charset.json")
    loaded = load_charset(target)
    assert loaded == charset
    assert loaded.index() == {"乙": 0, "甲": 1}
    assert loaded.identity()["id"] == "charset@2"
    assert loaded.identity_status == "known"
