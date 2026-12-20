import sqlite3
from dataclasses import replace

import pytest

from cardinal.domain.models import Contact
from cardinal.infra.sqlite.connection import migrate


def make(**kw) -> Contact:
    base = dict(
        nom="Dupont", prenom="Jeanne", fn="Jeanne Dupont",
        emails=("a@x.fr", "b@y.fr"), tels=("+33612345678",),
        raw_vcard="BEGIN:VCARD\nEND:VCARD", raw_hash="h1",
    )
    return Contact(**{**base, **kw})


def test_migrate_est_idempotent(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    assert version >= 1
    assert migrate(conn) == version


def test_aller_retour(repo):
    cid, created = repo.add_contact(make(), repo.add_source("a.vcf", "fh1"))
    assert created
    assert repo.get(cid) == replace(make(), id=cid)


def test_get_inconnu(repo):
    assert repo.get(999) is None


def test_meme_carte_dans_deux_fichiers_n_est_stockee_qu_une_fois(repo, conn):
    s1, s2 = repo.add_source("a.vcf", "fh1"), repo.add_source("b.vcf", "fh2")
    id1, created1 = repo.add_contact(make(), s1)
    id2, created2 = repo.add_contact(make(), s2)
    assert (created1, created2) == (True, False)
    assert id1 == id2
    assert repo.count() == 1
    links = conn.execute(
        "SELECT COUNT(*) FROM contact_sources WHERE contact_id = ?", (id1,)
    ).fetchone()[0]
    assert links == 2


def test_cartes_differentes_sont_distinctes(repo):
    s = repo.add_source("a.vcf", "fh1")
    repo.add_contact(make(raw_hash="h1"), s)
    repo.add_contact(make(raw_hash="h2", nom="Martin"), s)
    assert [c.nom for c in repo.list_all()] == ["Dupont", "Martin"]


def test_has_source(repo):
    assert not repo.has_source("fh1")
    repo.add_source("a.vcf", "fh1")
    assert repo.has_source("fh1")


def test_transaction_validee(repo):
    with repo.transaction():
        repo.add_source("a.vcf", "fh1")
    assert repo.has_source("fh1")


def test_transaction_annulee_en_cas_d_erreur(repo):
    with pytest.raises(RuntimeError):
        with repo.transaction():
            repo.add_source("a.vcf", "fh1")
            raise RuntimeError("boom")
    assert not repo.has_source("fh1")


def test_statut_invalide_refuse(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO contacts (statut, raw_hash) VALUES ('bidule', 'h')")


def test_separateurs_saisis_a_la_main_sont_toleres(repo, conn):
    cid, _ = repo.add_contact(make(), repo.add_source("a.vcf", "fh1"))
    conn.execute("UPDATE contacts SET emails = ? WHERE id = ?", ("a@x.fr|  b@y.fr ", cid))
    assert repo.get(cid).emails == ("a@x.fr", "b@y.fr")
    
def test_add_source_est_idempotent(repo):
    assert repo.add_source("a.vcf", "fh1") == repo.add_source("a.vcf", "fh1")