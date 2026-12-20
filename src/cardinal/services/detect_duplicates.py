"""Cas d'usage : détecter les doublons et préparer la revue."""

from dataclasses import dataclass

from cardinal.domain.matching import SCORE_TEL, find_duplicate_groups
from cardinal.domain.models import Statut
from cardinal.domain.ports import ContactRepository

ANALYSES = (Statut.A_VERIFIER, Statut.OK)  # ni fusionnés, ni à supprimer


class ReviewInProgressError(Exception):
    """Relancer la détection écraserait des choix de revue."""


@dataclass(slots=True)
class DetectReport:
    contacts_analyses: int
    groupes: int
    groupes_surs: int          # liés uniquement par email ou téléphone identique
    contacts_concernes: int


def detect_duplicates(repo: ContactRepository, *, force: bool = False) -> DetectReport:
    """Remplit `doublons`. Ne modifie jamais `contacts`."""
    with repo.transaction():
        if repo.has_reviewed_groups() and not force:
            raise ReviewInProgressError(
                "Des groupes ont déjà été validés (garder = 1) : relancer la détection "
                "les écraserait. Utilise --force pour repartir de zéro."
            )
        contacts = [c for c in repo.list_all() if c.statut in ANALYSES]
        groups = find_duplicate_groups(contacts)
        repo.replace_duplicate_groups(groups)

    return DetectReport(
        contacts_analyses=len(contacts),
        groupes=len(groups),
        groupes_surs=sum(1 for g in groups if g.score >= SCORE_TEL),
        contacts_concernes=sum(len(g.contact_ids) for g in groups),
    )