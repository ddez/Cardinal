"""Analyse tolérante de lignes vCard (2.1 à 4.0) : groupes, paramètres, QUOTED-PRINTABLE."""

import binascii
import re
from dataclasses import dataclass

_ENCODINGS = {"QUOTED-PRINTABLE", "BASE64", "B", "8BIT", "7BIT"}
_ESCAPE = re.compile(r"\\(.)", re.DOTALL)


@dataclass(frozen=True, slots=True)
class Property:
    name: str                            # en majuscules : "EMAIL", "TEL"...
    group: str                           # "item1" pour "item1.EMAIL", sinon ""
    params: dict[str, tuple[str, ...]]   # clés en majuscules : {"TYPE": ("CELL",)}
    raw: str                             # valeur brute, encodage non défait

    @property
    def is_qp(self) -> bool:
        return "QUOTED-PRINTABLE" in self.params.get("ENCODING", ())

    @property
    def charset(self) -> str:
        values = self.params.get("CHARSET", ())
        return values[0] if values else ""

    def text(self) -> str:
        """Valeur textuelle simple (FN, EMAIL, TEL, NOTE...)."""
        return self._decode(self.raw)

    def components(self) -> list[str]:
        """Valeur structurée (N, ORG, ADR) : composants séparés par ';'.

        Le découpage se fait AVANT le décodage QP, pour qu'un ';' encodé (=3B)
        reste dans son composant.
        """
        if self.is_qp:
            return [self._decode(part) for part in self.raw.split(";")]
        return [
            " ".join(_unescape(item) for item in _split_unescaped(part, ",") if item)
            for part in _split_unescaped(self.raw, ";")
        ]

    def _decode(self, value: str) -> str:
        return _decode_qp(value, self.charset) if self.is_qp else _unescape(value)


def parse_properties(raw: str) -> list[Property]:
    """Propriétés d'un bloc vCard. Ne lève pas d'exception : les lignes illisibles sont ignorées."""
    props: list[Property] = []
    for line in _logical_lines(raw):
        split = _split_head_value(line)
        if split is None:
            continue
        head, value = split
        tokens = _split_outside_quotes(head, ";")
        group, _, name = tokens[0].rpartition(".")
        name = name.strip().upper()
        if not name or name in ("BEGIN", "END"):
            continue
        props.append(Property(name, group.strip(), _parse_params(tokens[1:]), value))
    return props


def _logical_lines(raw: str) -> list[str]:
    """Déplie les lignes : pliage (espace/tab en début) et sauts souples QP (fin par '=')."""
    lines: list[str] = []
    soft_break = False  # la ligne précédente est du QP terminée par "="
    for physical in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if soft_break:
            lines[-1] = lines[-1][:-1] + physical.rstrip(" \t")
        elif physical[:1] in (" ", "\t") and lines:
            lines[-1] += physical[1:]
        elif physical.strip():
            lines.append(physical.rstrip())
        else:
            continue  # ligne vide (fin d'un PHOTO base64 en 2.1, par exemple)
        soft_break = _is_qp(lines[-1]) and lines[-1].endswith("=")
    return lines


def _is_qp(line: str) -> bool:
    return "QUOTED-PRINTABLE" in line.split(":", 1)[0].upper()


def _split_head_value(line: str) -> tuple[str, str] | None:
    """Coupe au premier ':' hors guillemets."""
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == ":" and not in_quotes:
            return line[:i], line[i + 1:]
    return None


def _split_outside_quotes(text: str, sep: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    in_quotes = False
    for ch in text:
        if ch == '"':
            in_quotes = not in_quotes
        if ch == sep and not in_quotes:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    return parts


def _parse_params(tokens: list[str]) -> dict[str, tuple[str, ...]]:
    params: dict[str, list[str]] = {}
    for token in tokens:
        key, eq, value = token.partition("=")
        if not eq:
            # vCard 2.1 : paramètre sans nom (TEL;CELL;VOICE, ou ;QUOTED-PRINTABLE)
            value = key
            key = "ENCODING" if value.strip().upper() in _ENCODINGS else "TYPE"
        key = key.strip().upper()
        values = [v.strip().strip('"') for v in value.split(",")]
        if key == "ENCODING":
            values = [v.upper() for v in values]
        params.setdefault(key, []).extend(v for v in values if v)
    return {k: tuple(v) for k, v in params.items()}


def _split_unescaped(value: str, sep: str) -> list[str]:
    """Découpe sur `sep` sauf s'il est précédé d'un antislash (les échappements sont conservés)."""
    parts: list[str] = []
    current: list[str] = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            current.append(value[i:i + 2])
            i += 2
            continue
        if ch == sep:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    parts.append("".join(current))
    return parts


def _unescape(value: str) -> str:
    return _ESCAPE.sub(lambda m: "\n" if m.group(1) in "nN" else m.group(1), value)


def _decode_qp(value: str, charset: str) -> str:
    """=C3=89 -> É. Charset annoncé, sinon UTF-8, sinon cp1252 (cas fréquent en France)."""
    data = binascii.a2b_qp(value.encode("utf-8"))
    for encoding in (charset or "utf-8", "utf-8", "cp1252"):
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("latin-1")