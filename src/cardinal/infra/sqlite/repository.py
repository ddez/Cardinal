"""Implémentation SQLite de ContactRepository."""

import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from cardinal.domain.models import Contact, DuplicateGroup, Statut

SEP = " | "

_COLUMNS = ("id, nom, prenom, fn, org, emails, tels, note, statut, merged_into, "
            "raw_vcard, raw_hash")

_INSERT = """
INSERT INTO contacts (nom, prenom, fn, org, emails, tels, note, statut, merged_into,
                      raw_vcard, raw_hash)
VALUES (:nom, :prenom, :fn, :org, :emails, :tels, :note, :statut, :merged_into,
        :raw_vcard, :raw_hash)
ON CONFLICT (raw_hash) DO NOTHING
"""


class SqliteContactRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Transaction d'écriture (BEGIN IMMEDIATE). Pas d'imbrication."""
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        else:
            self._conn.execute("COMMIT")

    def has_source(self, file_hash: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM sources WHERE file_hash = ?", (file_hash,)
        ).fetchone()
        return row is not None

    def add_source(self, fichier: str, file_hash: str) -> int:
        self._conn.execute(
            "INSERT OR IGNORE INTO sources (fichier, file_hash) VALUES (?, ?)",
            (fichier, file_hash),
        )
        row = self._conn.execute(
            "SELECT id FROM sources WHERE file_hash = ?", (file_hash,)
        ).fetchone()
        return row["id"]

    def add_contact(self, contact: Contact, source_id: int) -> tuple[int, bool]:
        cur = self._conn.execute(_INSERT, _to_params(contact))
        created = cur.rowcount == 1
        if created:
            contact_id = cur.lastrowid
        else:
            contact_id = self._conn.execute(
                "SELECT id FROM contacts WHERE raw_hash = ?", (contact.raw_hash,)
            ).fetchone()["id"]
        self._conn.execute(
            "INSERT OR IGNORE INTO contact_sources (contact_id, source_id) VALUES (?, ?)",
            (contact_id, source_id),
        )
        return contact_id, created

    def get(self, contact_id: int) -> Contact | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM contacts WHERE id = ?", (contact_id,)
        ).fetchone()
        return _to_contact(row) if row else None

    def list_all(self) -> list[Contact]:
        rows = self._conn.execute(f"SELECT {_COLUMNS} FROM contacts ORDER BY id").fetchall()
        return [_to_contact(r) for r in rows]

    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]

    def has_reviewed_groups(self) -> bool:
        row = self._conn.execute("SELECT 1 FROM doublons WHERE garder = 1 LIMIT 1").fetchone()
        return row is not None

    def replace_duplicate_groups(self, groups: Sequence[DuplicateGroup]) -> None:
        self._conn.execute("DELETE FROM doublons")
        rows = [
            (group_id, contact_id, group.score, ", ".join(group.raisons))
            for group_id, group in enumerate(groups, start=1)
            for contact_id in group.contact_ids
        ]
        self._conn.executemany(
            "INSERT INTO doublons (group_id, contact_id, score, raison) VALUES (?, ?, ?, ?)",
            rows,
        )


def _to_params(c: Contact) -> dict:
    return {
        "nom": c.nom, "prenom": c.prenom, "fn": c.fn, "org": c.org,
        "emails": SEP.join(c.emails), "tels": SEP.join(c.tels), "note": c.note,
        "statut": c.statut.value, "merged_into": c.merged_into,
        "raw_vcard": c.raw_vcard, "raw_hash": c.raw_hash,
    }


def _split(value: str) -> tuple[str, ...]:
    """Tolère les séparateurs saisis à la main dans NocoDB ("a|b", espaces en trop)."""
    return tuple(part.strip() for part in value.split("|") if part.strip())


def _to_contact(row: sqlite3.Row) -> Contact:
    return Contact(
        id=row["id"], nom=row["nom"], prenom=row["prenom"], fn=row["fn"], org=row["org"],
        emails=_split(row["emails"]), tels=_split(row["tels"]), note=row["note"],
        statut=Statut(row["statut"]), merged_into=row["merged_into"],
        raw_vcard=row["raw_vcard"], raw_hash=row["raw_hash"],
    )