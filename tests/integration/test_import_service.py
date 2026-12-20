from cardinal.cli import main
from cardinal.services.import_vcards import import_vcards


def card(name: str, email: str) -> str:
    return f"BEGIN:VCARD\nVERSION:3.0\nFN:{name}\nN:{name};;;;\nEMAIL:{email}\nEND:VCARD\n"


def write(root, name: str, content: str):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_import_cree_les_contacts(tmp_path, repo):
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr") + card("Bob", "b@x.fr"))
    report = import_vcards(tmp_path, repo)
    assert (report.fichiers_lus, report.contacts_crees) == (1, 2)
    assert report.erreurs == []
    assert repo.count() == 2


def test_reimport_ne_change_rien(tmp_path, repo):
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr"))
    import_vcards(tmp_path, repo)
    report = import_vcards(tmp_path, repo)
    assert (report.fichiers_lus, report.fichiers_ignores, report.contacts_crees) == (0, 1, 0)
    assert repo.count() == 1


def test_fichier_modifie_n_ajoute_que_le_nouveau(tmp_path, repo):
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr"))
    import_vcards(tmp_path, repo)
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr") + card("Bob", "b@x.fr"))
    report = import_vcards(tmp_path, repo)
    assert (report.fichiers_lus, report.contacts_crees, report.contacts_connus) == (1, 1, 1)
    assert repo.count() == 2


def test_meme_carte_dans_deux_fichiers(tmp_path, repo, conn):
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr"))
    write(tmp_path, "b.vcf", card("Alice", "a@x.fr") + card("Bob", "b@x.fr"))
    report = import_vcards(tmp_path, repo)
    assert (report.contacts_crees, report.contacts_connus) == (2, 1)
    liens = conn.execute("SELECT COUNT(*) FROM contact_sources").fetchone()[0]
    assert liens == 3


def test_carte_cassee_est_signalee_et_les_autres_importees(tmp_path, repo):
    write(tmp_path, "a.vcf", "BEGIN:VCARD\nVERSION:3.0\nFN:Sans fin\n" + card("Alice", "a@x.fr"))
    report = import_vcards(tmp_path, repo)
    assert report.contacts_crees == 1
    assert len(report.erreurs) == 1
    assert "a.vcf" in report.erreurs[0]


def test_source_enregistree_avec_chemin_relatif(tmp_path, repo, conn):
    write(tmp_path, "sous/x.vcf", card("Alice", "a@x.fr"))
    import_vcards(tmp_path, repo)
    assert conn.execute("SELECT fichier FROM sources").fetchone()["fichier"] == "sous/x.vcf"


def test_import_d_un_fichier_unique(tmp_path, repo):
    f = write(tmp_path, "a.vcf", card("Alice", "a@x.fr"))
    assert import_vcards(f, repo).contacts_crees == 1


def test_cli_import(tmp_path, capsys):
    write(tmp_path / "vcf", "a.vcf", card("Alice", "a@x.fr"))
    db = tmp_path / "data" / "contacts.db"
    code = main(["--db", str(db), "import", str(tmp_path / "vcf")])
    assert code == 0
    assert db.exists()
    assert "1 contact(s) créé(s)" in capsys.readouterr().out


def test_cli_source_introuvable(tmp_path, capsys):
    code = main(["--db", str(tmp_path / "x.db"), "import", str(tmp_path / "nope")])
    assert code == 1
    assert "introuvable" in capsys.readouterr().err

def test_force_reimporte_sans_creer_de_doublons(tmp_path, repo):
    write(tmp_path, "a.vcf", card("Alice", "a@x.fr"))
    import_vcards(tmp_path, repo)
    report = import_vcards(tmp_path, repo, force=True)
    assert (report.fichiers_lus, report.fichiers_ignores) == (1, 0)
    assert (report.contacts_crees, report.contacts_connus) == (0, 1)
    assert repo.count() == 1