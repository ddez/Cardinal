from cardinal.domain.matching import find_duplicate_groups
from cardinal.domain.models import Contact


def c(id, prenom="", nom="", emails=(), tels=()):
    return Contact(id=id, prenom=prenom, nom=nom, fn=f"{prenom} {nom}".strip(),
                   emails=tuple(emails), tels=tuple(tels))


def test_meme_email():
    groups = find_duplicate_groups([
        c(1, "Alice", "Martin", emails=["a@x.fr"]),
        c(2, "Paul", "Durand", emails=["a@x.fr"]),
        c(3, "Bob", "Leroy", emails=["b@x.fr"]),
    ])
    assert len(groups) == 1
    assert (groups[0].contact_ids, groups[0].score, groups[0].raisons) == (
        (1, 2), 100, ("email identique",))


def test_meme_telephone():
    groups = find_duplicate_groups([
        c(1, "Alice", "Martin", tels=["+33612345678"]),
        c(2, "Paul", "Durand", tels=["+33612345678"]),
    ])
    assert (groups[0].score, groups[0].raisons) == (90, ("téléphone identique",))


def test_cle_partagee_par_trop_de_contacts_est_ignoree():
    gens = [("Alice", "Martin"), ("Bruno", "Durand"), ("Carole", "Lefort"), ("David", "Moreau")]
    contacts = [c(i, p, n, emails=["contact@asso.fr"]) for i, (p, n) in enumerate(gens, 1)]
    assert find_duplicate_groups(contacts) == []
    assert [g.contact_ids for g in find_duplicate_groups(contacts[:3])] == [(1, 2, 3)]


def test_homonymes_sans_coordonnees_sont_a_examiner():
    groups = find_duplicate_groups([c(1, "Jean", "Dupont"), c(2, "jean", "DUPONT")])
    assert (groups[0].score, groups[0].raisons) == (70, ("nom identique",))


def test_nom_identique_malgre_accents():
    groups = find_duplicate_groups([c(1, "Hélène", "Müller"), c(2, "Helene", "Muller")])
    assert len(groups) == 1


def test_nom_proche():
    groups = find_duplicate_groups([c(1, "Jean", "Dupont"), c(2, "Jean", "Dupond")])
    assert (groups[0].score, groups[0].raisons) == (60, ("nom proche",))


def test_prenoms_voisins_ne_sont_pas_rapproches():
    assert find_duplicate_groups([c(1, "Marc", "Dupont"), c(2, "Marie", "Dupont")]) == []


def test_nom_d_un_seul_mot_jamais_rapproche():
    assert find_duplicate_groups([c(1, nom="Maman"), c(2, nom="Maman")]) == []


def test_preuve_forte_l_emporte_sur_la_faible_pour_une_meme_paire():
    groups = find_duplicate_groups([
        c(1, "Anne", "Lefèvre", emails=["a@x.fr"]),
        c(2, "anne", "lefevre", emails=["a@x.fr"]),
    ])
    assert groups[0].score == 100
    assert groups[0].raisons == ("email identique", "nom identique")


def test_chaine_prend_le_maillon_le_plus_faible():
    groups = find_duplicate_groups([
        c(1, "Anne", "Lefèvre", emails=["a@x.fr"]),
        c(2, "Paul", "Durand", emails=["a@x.fr"]),
        c(3, "paul", "durand"),
    ])
    assert len(groups) == 1
    assert groups[0].contact_ids == (1, 2, 3)
    assert groups[0].score == 70
    assert groups[0].raisons == ("email identique", "nom identique")


def test_contacts_sans_id_ignores():
    contacts = [c(1, "Alice", "Martin", emails=["a@x.fr"]),
                Contact(id=None, nom="Autre", emails=("a@x.fr",))]
    assert find_duplicate_groups(contacts) == []


def test_groupes_tries_du_plus_sur_au_moins_sur():
    groups = find_duplicate_groups([
        c(1, "Jean", "Dupont"), c(2, "Jean", "Dupont"),
        c(3, "Alice", "Martin", emails=["a@x.fr"]), c(4, "Paul", "Durand", emails=["a@x.fr"]),
    ])
    assert [g.score for g in groups] == [100, 70]