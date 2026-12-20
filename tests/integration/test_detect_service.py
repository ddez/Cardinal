import pytest

from cardinal.cli import main
from cardinal.domain.models import Contact
from cardinal.services.detect_duplicates import ReviewInProgressError, detect_duplicates


def add(repo, n, prenom, nom, emails=()):
    source = repo.add_source(f"f{n}.vcf", f"fh{n}")
    contact = Contact(prenom=prenom, nom=nom, fn=f"{prenom} {nom}",
                      emails=tuple(emails), raw_hash=f"h{n}")
    return repo.add_contact(contact, source)[0]


@pytest.fixture
def trois_contacts(repo):
    return (
        add(repo, 1, "Alice", "Martin", ["a@x.fr"]),
        add(repo, 2, "Paul", "Durand", ["a@x.fr"]),
        add(repo, 3, "Bob", "Leroy", ["b@x.fr"]),
    )


def rows(conn):
    return conn.execute(
        "SELECT group_id, contact_id, score, raison FROM doublons ORDER BY contact_id"
    ).fetchall()


def test_detect_remplit_doublons(repo, conn, trois_contacts):
    id1, id2, _ = trois_contacts
    report = detect_duplicates(repo)
    assert (report.contacts_analyses, report.groupes, report.groupes_surs) == (3, 1, 1)
    assert [(r["contact_id"], r["score"]) for r in rows(conn)] == [(id1, 100), (id2, 100)]
    assert rows(conn)[0]["group_id"] == rows(conn)[1]["group_id"]


def test_detect_ne_modifie_pas_les_contacts(repo, trois_contacts):
    avant = repo.list_all()
    detect_duplicates(repo)
    assert repo.list_all() == avant


def test_relancer_remplace_les_groupes(repo, conn, trois_contacts):
    detect_duplicates(repo)
    detect_duplicates(repo)
    assert len(rows(conn)) == 2


def test_contacts_fusionnes_ou_a_supprimer_sont_ignores(repo, conn, trois_contacts):
    conn.execute("UPDATE contacts SET statut = 'fusionne' WHERE id = ?", (trois_contacts[1],))
    assert detect_duplicates(repo).groupes == 0


def test_refuse_d_ecraser_une_revue_en_cours(repo, conn, trois_contacts):
    detect_duplicates(repo)
    conn.execute("UPDATE doublons SET garder = 1 WHERE contact_id = ?", (trois_contacts[0],))
    with pytest.raises(ReviewInProgressError):
        detect_duplicates(repo)
    assert len(rows(conn)) == 2
    detect_duplicates(repo, force=True)
    assert conn.execute("SELECT COUNT(*) FROM doublons WHERE garder = 1").fetchone()[0] == 0


def test_cli_detect_sur_base_vide(tmp_path, capsys):
    assert main(["--db", str(tmp_path / "c.db"), "detect"]) == 0
    assert "0 groupe(s)" in capsys.readouterr().out