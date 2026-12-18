"""Character identity and order-preserving charset snapshots.

The short ``digest`` is byte-for-byte compatible with legacy
``heraldglyph.core.pack.charset_digest``: the first 16 hex characters of
SHA-256 over the concatenation of the ordered characters in UTF-8.  Changing
the order changes the digest, even when the set of characters is unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

CHARSET_SCHEMA = "heraldpica-charset-v1"


class CharsetError(ValueError):
    """Raised when a charset snapshot violates the versioned contract."""


def canonical_digest(characters: Iterable[str]) -> str:
    """Return the legacy-compatible 16-hex digest of an ordered character list."""
    return hashlib.sha256("".join(characters).encode("utf-8")).hexdigest()[:16]


def ordering_sha256(characters: Iterable[str]) -> str:
    """Return a full SHA-256 over the compact, ordered JSON character list."""
    payload = json.dumps(list(characters), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class Charset:
    """An immutable, ordered class list plus optional variant relations.

    ``id`` is ``None`` for legacy snapshots whose identity cannot be proven.
    Consumers must expose that state as ``identity_status="unknown"`` rather
    than inventing an id from a file path.
    """

    characters: tuple[str, ...]
    id: str | None = None
    relations: dict[str, Any] = field(default_factory=dict)
    source: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.characters:
            raise CharsetError("charset must contain at least one character")
        seen: set[str] = set()
        for position, character in enumerate(self.characters):
            if not isinstance(character, str) or len(character) != 1:
                raise CharsetError(f"class {position} is not exactly one Unicode scalar")
            if character in seen:
                raise CharsetError(f"duplicate character at class {position}: U+{ord(character):04X}")
            seen.add(character)

    @property
    def classes(self) -> int:
        return len(self.characters)

    @property
    def digest(self) -> str:
        return canonical_digest(self.characters)

    @property
    def ordering(self) -> str:
        return ordering_sha256(self.characters)

    @property
    def identity_status(self) -> str:
        return "known" if self.id else "unknown"

    def index(self) -> dict[str, int]:
        """Map a character identity to its frozen model class index."""
        return {character: position for position, character in enumerate(self.characters)}

    def identity(self) -> dict[str, Any]:
        """Versioned identity consumed by OCR packs and prediction manifests."""
        result: dict[str, Any] = {
            "schema_version": CHARSET_SCHEMA,
            "id": self.id or "unknown",
            "identity_status": self.identity_status,
            "classes": self.classes,
            "digest": self.digest,
            "ordering_sha256": self.ordering,
        }
        return result

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schemaVersion": CHARSET_SCHEMA,
            "id": self.id or "unknown",
            "identity_status": self.identity_status,
            "classes": self.classes,
            "digest": self.digest,
            "ordering_sha256": self.ordering,
            "characters": list(self.characters),
        }
        if self.relations:
            payload["relations"] = self.relations
        if self.source:
            payload["source"] = self.source
        return payload


def _parse(data: Any) -> Charset:
    if isinstance(data, list):
        if not all(isinstance(item, str) and len(item) == 1 for item in data):
            raise CharsetError("a bare charset list must contain single-character strings")
        return Charset(characters=tuple(data))
    if not isinstance(data, dict):
        raise CharsetError("charset JSON must be an object or a list of characters")

    raw = data.get("characters")
    if not isinstance(raw, list):
        raise CharsetError("charset JSON is missing a characters list")
    characters = tuple(raw)
    charset = Charset(
        characters=characters,
        id=data.get("id") if isinstance(data.get("id"), str) and data.get("id") not in ("", "unknown") else None,
        relations=data.get("relations") if isinstance(data.get("relations"), dict) else {},
        source=data.get("source") if isinstance(data.get("source"), dict) else {},
    )
    for key in ("classes", "total"):
        if key in data and data[key] != charset.classes:
            raise CharsetError(f"declared {key}={data[key]!r} != actual classes={charset.classes}")
    if "digest" in data and data["digest"] != charset.digest:
        raise CharsetError(f"declared digest {data['digest']!r} != computed {charset.digest!r}")
    if "ordering_sha256" in data and data["ordering_sha256"] != charset.ordering:
        raise CharsetError("declared ordering_sha256 does not match the ordered characters")
    if data.get("schemaVersion") == CHARSET_SCHEMA and "id" not in data:
        raise CharsetError(f"{CHARSET_SCHEMA} snapshots must include an id or explicit 'unknown'")
    return charset


def load_charset(path: str | Path) -> Charset:
    """Load legacy or versioned charset JSON without changing its class order."""
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CharsetError(f"cannot read charset {source}: {error}") from error
    return _parse(data)


def write_charset(charset: Charset, path: str | Path) -> Path:
    """Write a self-describing UTF-8 snapshot, deterministically."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(charset.to_dict(), ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target
