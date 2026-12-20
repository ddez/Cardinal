"""Contrats que l'infrastructure doit remplir."""

from contextlib import AbstractContextManager
from typing import Protocol
from collections.abc import Sequence

from cardinal.domain.models import Contact, DuplicateGroup

class ContactRepository(Protocol):
    def transaction(self) -> AbstractContextManager[None]:
        """Tout ce qui est fait dans le bloc est validé ensemble, ou annulé."""

    def has_source(self, file_hash: str) -> bool: ...

    def add_source(self, fichier: str, file_hash: str) -> int: ...

    def add_contact(self, contact: Contact, source_id: int) -> tuple[int, bool]:
        """Ajoute le contact et le relie à sa source.

        Retourne (id, créé). Si une carte identique existe déjà (même raw_hash),
        rien n'est dupliqué : on renvoie l'id existant et créé=False.
        """

    def get(self, contact_id: int) -> Contact | None: ...

    def list_all(self) -> list[Contact]: ...

    def count(self) -> int: ...


class ContactRepository(Protocol):
    ...  # méthodes existantes

    def has_reviewed_groups(self) -> bool:
        """Vrai si un choix de revue (garder = 1) existe dans les doublons."""

    def replace_duplicate_groups(self, groups: Sequence[DuplicateGroup]) -> None:
        """Remplace tout le contenu de `doublons`. À appeler dans transaction()."""