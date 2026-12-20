"""Cas d'usage : importer un dossier (ou un fichier) de vCards dans la base."""

from dataclasses import dataclass, field
from pathlib import Path

from cardinal.domain.ports import ContactRepository
from cardinal.infra.vcard.reader import iter_vcf_files, read_file


@dataclass(slots=True)
class ImportReport:
    fichiers_lus: int = 0
    fichiers_ignores: int = 0   # contenu déjà importé
    contacts_crees: int = 0
    contacts_connus: int = 0    # carte identique déjà en base
    erreurs: list[str] = field(default_factory=list)


def import_vcards(source: Path, repo: ContactRepository, *, force: bool = False) -> ImportReport:
    """Un fichier = une transaction : jamais de fichier à moitié importé.

    force=True relit aussi les fichiers déjà vus (sans créer de doublons).
    """
    report = ImportReport()

    for path in iter_vcf_files(source):
        label = _label(path, source)
        try:
            result = read_file(path)
        except OSError as exc:  # permissions, fichier disparu...
            report.erreurs.append(f"{label} : {exc}")
            continue

        if not force and repo.has_source(result.file_hash):
            report.fichiers_ignores += 1
            continue

        with repo.transaction():
            source_id = repo.add_source(label, result.file_hash)
            for contact in result.contacts:
                _, created = repo.add_contact(contact, source_id)
                if created:
                    report.contacts_crees += 1
                else:
                    report.contacts_connus += 1

        report.fichiers_lus += 1
        report.erreurs.extend(f"{label} : {e}" for e in result.errors)

    return report


def _label(path: Path, root: Path) -> str:
    """Nom enregistré dans `sources` : chemin relatif au dossier importé."""
    return path.name if root.is_file() else path.relative_to(root).as_posix()