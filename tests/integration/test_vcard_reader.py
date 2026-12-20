from cardinal.infra.vcard.reader import iter_vcf_files, parse_card, read_file

# Attention : les lignes de continuation de PHOTO commencent par UN espace, à conserver.
SAMPLE = """\
BEGIN:VCARD
VERSION:3.0
FN:Duc de Chambord
N:de Chambord;Duc;;;
TEL;TYPE=CELL:06 12 12 12 12
item1.ORG:Dupont & Co
item1.X-ABLabel:Other
END:VCARD
BEGIN:VCARD
VERSION:3.0
FN:Jeanne Jacques DUPONT
N:DUPONT;Jeanne;Jacques;;
item1.EMAIL;TYPE=INTERNET:Jeanne.Jacques.Dupont@gmail.com
item1.X-ABLabel:INTERNET
item2.TEL:+33 1 12 23 23 23
item2.X-ABLabel:Domicile
TEL;TYPE=CELL:+33 6 21 21 21 21
item3.ADR:;;18\\, avenue Gambetta;Rambouillet;;78120;
item3.X-ABLabel:Domicile
END:VCARD
BEGIN:VCARD
VERSION:3.0
FN:Alexis D'Agnèssy
N:D'Agnèssy;Alexis;;;
TEL;TYPE=CELL:06 31 31 31 31
PHOTO:https://example.com/-yIk-1fSFSss/UNrhlH3TYci/AAAAAAAAAA
 A/y4OGnfzkZfIE5ZyEZd1F56Tr3FH9aT6UQCOQCEAE/photo.jpg
END:VCARD
BEGIN:VCARD
VERSION:3.0
FN:Ana Laura De Ponzi
N:Ponzi;Ana Laura;De;;
EMAIL;TYPE=INTERNET;TYPE=HOME:anitaponzi@hotmail.com
END:VCARD
"""


def write(tmp_path, name, content, encoding="utf-8"):
    path = tmp_path / name
    path.write_bytes(content.encode(encoding))
    return path


def test_lit_toutes_les_cartes_du_fichier(tmp_path):
    result = read_file(write(tmp_path, "c.vcf", SAMPLE))
    assert result.errors == []
    assert [c.fn for c in result.contacts] == [
        "Duc de Chambord", "Jeanne Jacques DUPONT", "Alexis D'Agnèssy", "Ana Laura De Ponzi",
    ]


def test_groupes_itemN_et_nom_structure(tmp_path):
    duc, *_ = read_file(write(tmp_path, "c.vcf", SAMPLE)).contacts
    assert (duc.nom, duc.prenom, duc.org) == ("de Chambord", "Duc", "Dupont & Co")


def test_prenoms_composes_et_particule(tmp_path):
    _, jeanne, _, ana = read_file(write(tmp_path, "c.vcf", SAMPLE)).contacts
    assert jeanne.prenom == "Jeanne Jacques"
    assert (ana.nom, ana.prenom) == ("Ponzi", "Ana Laura De")


def test_emails_et_tels_normalises(tmp_path):
    duc, jeanne, *_ = read_file(write(tmp_path, "c.vcf", SAMPLE)).contacts
    assert duc.tels == ("+33612121212",)
    assert jeanne.emails == ("jeanne.jacques.dupont@gmail.com",)
    assert jeanne.tels == ("+33112232323", "+33621212121")


def test_ligne_pliee_et_raw_vcard_conserve(tmp_path):
    alexis = read_file(write(tmp_path, "c.vcf", SAMPLE)).contacts[2]
    assert alexis.tels == ("+33631313131",)
    assert alexis.raw_vcard.startswith("BEGIN:VCARD")
    assert "photo.jpg" in alexis.raw_vcard


def test_carte_sans_end_est_signalee_sans_bloquer_les_suivantes(tmp_path):
    text = "BEGIN:VCARD\nVERSION:3.0\nFN:Sans fin\n" + SAMPLE
    result = read_file(write(tmp_path, "c.vcf", text))
    assert len(result.errors) == 1
    assert len(result.contacts) == 4


def test_encodage_cp1252(tmp_path):
    text = "BEGIN:VCARD\nVERSION:3.0\nFN:Hélène\nN:Martin;Hélène;;;\nEND:VCARD\n"
    result = read_file(write(tmp_path, "c.vcf", text, encoding="cp1252"))
    assert result.contacts[0].prenom == "Hélène"


def test_meme_carte_meme_hash():
    block = "BEGIN:VCARD\nVERSION:3.0\nFN:A B\nN:B;A;;;\nEND:VCARD"
    assert parse_card(block).raw_hash == parse_card(block + "\n").raw_hash


def test_iter_vcf_files_recursif_et_filtre(tmp_path):
    (tmp_path / "sous").mkdir()
    for name in ("b.vcf", "sous/a.VCF", "notes.txt"):
        (tmp_path / name).write_text("x")
    found = [p.relative_to(tmp_path).as_posix() for p in iter_vcf_files(tmp_path)]
    assert found == ["b.vcf", "sous/a.VCF"]