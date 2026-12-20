"""Lecture de fichiers vCard (3.0) vers des Contact."""

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import vobject

from cardinal.domain.models import Contact
from cardinal.domain.normalize import normalize_email, normalize_phone, unique

VCF_SUFFIXES = {".vcf", ".vcard"}


@dataclass(slots=True)
class FileResult:
    """Résultat de la lecture d'un fichier : jamais d'exception, les problèmes sont listés."""

    path: Path
    file_hash: str
    contacts: list[Contact] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def iter_vcf_files(root: Path) -> Iterator[Path]:
    """Fichiers .vcf/.vcard d'un dossier (récursif, ordre stable), ou le fichier lui-même."""
    if root.is_file():
        yield root
        return
    yield from sorted(
        p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in VCF_SUFFIXES
    )


def read_file(path: Path) -> FileResult:
    data = path.read_bytes()
    result = FileResult(path=path, file_hash=hashlib.sha256(data).hexdigest())
    blocks, errors = split_cards(_decode(data))
    result.errors.extend(errors)
    for i, block in enumerate(blocks, start=1):
        try:
            result.contacts.append(parse_card(block, source=path.name))
        except Exception as exc:  # une carte cassée ne doit pas bloquer le lot
            result.errors.append(f"carte n°{i} : {type(exc).__name__}: {exc}")
    return result


def split_cards(text: str) -> tuple[list[str], list[str]]:
    """Découpe un texte en blocs BEGIN:VCARD ... END:VCARD.

    Retourne (blocs, erreurs). Une carte non terminée est signalée puis ignorée,
    les suivantes sont lues normalement.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks: list[str] = []
    errors: list[str] = []
    current: list[str] | None = None
    start_line = 0

    for lineno, line in enumerate(text.split("\n"), start=1):
        # rstrip seulement : une ligne pliée commence par un espace et n'est jamais une balise
        tag = line.rstrip().upper()
        if tag == "BEGIN:VCARD":
            if current is not None:
                errors.append(f"ligne {start_line} : carte sans END:VCARD, ignorée")
            current, start_line = [line], lineno
        elif tag == "END:VCARD" and current is not None:
            current.append(line)
            blocks.append("\n".join(current))
            current = None
        elif current is not None:
            current.append(line)

    if current is not None:
        errors.append(f"ligne {start_line} : carte sans END:VCARD en fin de fichier, ignorée")
    return blocks, errors


def parse_card(raw: str, source: str = "") -> Contact:
    """Un bloc vCard -> Contact (emails et téléphones normalisés)."""
    card = vobject.readOne(raw)

    name = next(iter(_values(card, "n")), None)
    nom = _text(getattr(name, "family", ""))
    prenom = " ".join(
        p for p in (_text(getattr(name, "given", "")), _text(getattr(name, "additional", ""))) if p
    )

    emails = unique(e for v in _values(card, "email") if (e := normalize_email(_text(v))))
    tels = unique(t for v in _values(card, "tel") if (t := normalize_phone(_text(v))))

    return Contact(
        nom=nom,
        prenom=prenom,
        fn=_text(next(iter(_values(card, "fn")), "")),
        org=_text(next(iter(_values(card, "org")), "")),
        emails=emails,
        tels=tels,
        note="\n".join(n for v in _values(card, "note") if (n := _text(v))),
        raw_vcard=raw,
        raw_hash=hashlib.sha256(raw.strip().encode("utf-8")).hexdigest(),
        source_files=(source,) if source else (),
    )


def _values(card, name: str) -> list:
    """Valeurs de toutes les lignes d'une propriété (les préfixes itemN. sont ignorés)."""
    return [line.value for line in card.contents.get(name, [])]


def _text(value) -> str:
    """Valeur vobject (str ou liste de str) -> texte nettoyé."""
    if isinstance(value, (list, tuple)):
        return " ".join(t for v in value if (t := _text(v)))
    return str(value or "").strip()


def _decode(data: bytes) -> str:
    """UTF-8 (avec ou sans BOM), sinon cp1252 : ne lève jamais d'exception."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")