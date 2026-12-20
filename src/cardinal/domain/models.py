"""Modèles du domaine : Python pur, aucune I/O."""

from dataclasses import dataclass, field
from enum import StrEnum


class Statut(StrEnum):
    A_VERIFIER = "a_verifier"
    OK = "ok"
    FUSIONNE = "fusionne"
    A_SUPPRIMER = "a_supprimer"


@dataclass(frozen=True, slots=True)
class Contact:
    """Un contact. Immuable : pour le modifier, on utilise dataclasses.replace()."""

    id: int | None = None          # None tant que le contact n'est pas en base
    nom: str = ""
    prenom: str = ""
    fn: str = ""                   # nom complet affiché (FN du vCard)
    org: str = ""
    emails: tuple[str, ...] = ()   # déjà normalisés (minuscules)
    tels: tuple[str, ...] = ()     # déjà normalisés (E.164)
    note: str = ""
    statut: Statut = Statut.A_VERIFIER
    merged_into: int | None = None
    raw_vcard: str = ""            # vCard d'origine, pour les champs non modélisés
    raw_hash: str = ""             # empreinte du vCard brut, évite les réimports
    source_files: tuple[str, ...] = field(default=(), compare=False)

    @property
    def display_name(self) -> str:
        """Meilleur nom disponible pour l'affichage et les logs."""
        return self.fn or f"{self.prenom} {self.nom}".strip() or self.org or "(sans nom)"

@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    """Contacts qui semblent désigner la même personne."""

    contact_ids: tuple[int, ...]
    score: int                  # confiance du maillon le plus faible (échelle ordinale)
    raisons: tuple[str, ...]