"""Point d'entrée en ligne de commande."""

import argparse
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from cardinal.infra.sqlite.connection import connect, migrate
from cardinal.infra.sqlite.repository import SqliteContactRepository
from cardinal.services.detect_duplicates import (
    DetectReport,
    ReviewInProgressError,
    detect_duplicates,
)
from cardinal.services.import_vcards import ImportReport, import_vcards

DEFAULT_DB = "data/contacts.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cardinal", description="Lecture et dédoublonnage de contacts vCard."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path(os.environ.get("CARDINAL_DB", DEFAULT_DB)),
        help=f"fichier SQLite (défaut : $CARDINAL_DB ou {DEFAULT_DB})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_import = sub.add_parser("import", help="importer un dossier ou un fichier .vcf")
    p_import.add_argument("source", type=Path)
    p_import.add_argument(
        "--force", action="store_true",
        help="relit aussi les fichiers déjà importés (sans créer de doublons)",
    )
    p_import.set_defaults(func=_cmd_import)

    p_detect = sub.add_parser("detect", help="détecter les doublons (remplit la table doublons)")
    p_detect.add_argument(
        "--force", action="store_true", help="écrase aussi les groupes déjà validés"
    )
    p_detect.set_defaults(func=_cmd_detect)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


@contextmanager
def _open_repository(db: Path) -> Iterator[SqliteContactRepository]:
    conn = connect(db)
    try:
        migrate(conn)
        yield SqliteContactRepository(conn)
    finally:
        conn.close()


def _cmd_import(args: argparse.Namespace) -> int:
    if not args.source.exists():
        print(f"Source introuvable : {args.source}", file=sys.stderr)
        return 1
    with _open_repository(args.db) as repo:
        report = import_vcards(args.source, repo, force=args.force)
    _print_import(report)
    return 0


def _cmd_detect(args: argparse.Namespace) -> int:
    with _open_repository(args.db) as repo:
        try:
            report = detect_duplicates(repo, force=args.force)
        except ReviewInProgressError as exc:
            print(exc, file=sys.stderr)
            return 1
    _print_detect(report)
    return 0


def _print_import(r: ImportReport) -> None:
    print(f"{r.fichiers_lus} fichier(s) lu(s), {r.fichiers_ignores} ignoré(s) (déjà importés)")
    print(f"{r.contacts_crees} contact(s) créé(s), {r.contacts_connus} déjà connu(s)")
    if r.erreurs:
        print(f"\n{len(r.erreurs)} erreur(s) :", file=sys.stderr)
        for erreur in r.erreurs:
            print(f"  - {erreur}", file=sys.stderr)


def _print_detect(r: DetectReport) -> None:
    print(
        f"{r.contacts_analyses} contact(s) analysé(s) : {r.groupes} groupe(s) de doublons "
        f"({r.contacts_concernes} contacts concernés)"
    )
    print(
        f"  dont {r.groupes_surs} sûr(s) (email/téléphone identique) "
        f"et {r.groupes - r.groupes_surs} à examiner"
    )