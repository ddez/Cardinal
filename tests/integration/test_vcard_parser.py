from cardinal.infra.vcard.parser import parse_properties
from cardinal.infra.vcard.reader import parse_card


def card(*lines: str) -> str:
    return "\n".join(["BEGIN:VCARD", *lines, "END:VCARD"])


def test_quoted_printable_utf8_avec_saut_de_ligne_souple():
    c = parse_card(card(
        "VERSION:2.1",
        "N;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=43=C3=B4t=C3=A9;=C3=89lodie;;;",
        "FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=C3=89lodie =43=C3=B4t=C3=A9",
        "TEL;CELL:06 12 34 56 78",
        "NOTE;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Ligne un=0D=0ALigne =",
        "deux",
    ))
    assert (c.nom, c.prenom, c.fn) == ("Côté", "Élodie", "Élodie Côté")
    assert c.tels == ("+33612345678",)
    assert "Ligne un" in c.note
    assert "Ligne deux" in c.note


def test_quoted_printable_latin1_annonce():
    c = parse_card(card("FN;CHARSET=ISO-8859-1;ENCODING=QUOTED-PRINTABLE:=C9lodie"))
    assert c.fn == "Élodie"


def test_quoted_printable_sans_charset_replie_sur_cp1252():
    assert parse_card(card("FN;ENCODING=QUOTED-PRINTABLE:=E9t=E9")).fn == "été"


def test_point_virgule_encode_reste_dans_son_composant():
    c = parse_card(card("N;ENCODING=QUOTED-PRINTABLE:Dupont=3BFils;Jean;;;"))
    assert (c.nom, c.prenom) == ("Dupont;Fils", "Jean")


def test_parametres_sans_nom_vcard21():
    props = parse_properties(card("TEL;CELL;VOICE:06 12 34 56 78"))
    assert props[0].params == {"TYPE": ("CELL", "VOICE")}


def test_parametres_entre_guillemets():
    (prop,) = parse_properties(card('EMAIL;TYPE="INTERNET,HOME":a@x.fr'))
    assert prop.params["TYPE"] == ("INTERNET", "HOME")
    assert prop.text() == "a@x.fr"


def test_groupe_et_nom_de_propriete():
    (prop,) = parse_properties(card("item1.email;TYPE=INTERNET:A@x.fr"))
    assert (prop.group, prop.name) == ("item1", "EMAIL")


def test_echappements():
    c = parse_card(card(r"FN:Dupont\, Jean", r"NOTE:un\ndeux"))
    assert c.fn == "Dupont, Jean"
    assert c.note == "un\ndeux"


def test_ligne_sans_deux_points_ignoree():
    c = parse_card(card("FN:Alice", "n'importe quoi", "N:Martin;Alice;;;"))
    assert c.nom == "Martin"


def test_photo_base64_vcard21_ne_perturbe_pas_la_suite():
    c = parse_card(card("PHOTO;ENCODING=BASE64;JPEG:/9j/4AAQ", " SkZJRgABAQ", "", "FN:Alice"))
    assert c.fn == "Alice"