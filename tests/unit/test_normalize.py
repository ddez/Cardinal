import pytest

from cardinal.domain.normalize import name_key, normalize_email, normalize_phone, unique


@pytest.mark.parametrize("raw, expected", [
    ("Jean.Dupont@Example.FR", "jean.dupont@example.fr"),
    ("  mailto:a@b.fr ", "a@b.fr"),
    ("pas-un-email", ""),
    ("@b.fr", ""),
    ("a@b", ""),
    ("", ""),
])
def test_normalize_email(raw, expected):
    assert normalize_email(raw) == expected


@pytest.mark.parametrize("raw", [
    "06 12 34 56 78",
    "06.12.34.56.78",
    "+33 6 12 34 56 78",
    "0033 6 12 34 56 78",
    "tel:+33612345678",
    "+33612345678;ext=12",
])
def test_phone_fr_mobile_variants_converge(raw):
    assert normalize_phone(raw) == "+33612345678"


def test_phone_fixe_fr():
    assert normalize_phone("01 23 45 67 89") == "+33123456789"


def test_phone_etranger_conserve_son_indicatif():
    assert normalize_phone("+44 20 7946 0958") == "+442079460958"


@pytest.mark.parametrize("raw", ["", "abc", "12"])
def test_phone_inexploitable(raw):
    assert normalize_phone(raw) == ""


def test_name_key_ignore_accents_casse_ordre_ponctuation():
    assert name_key("Jean-Pierre", "DUPONT") == name_key("Dupont,", "jean pierre")
    assert name_key("Hélène", "Müller") == name_key("helene", "muller")


def test_name_key_distingue_les_personnes():
    assert name_key("Jean", "Dupont") != name_key("Jeanne", "Dupont")


def test_name_key_vide():
    assert name_key("", "") == ""


def test_unique_garde_l_ordre():
    assert unique(["b", "a", "b", "c", "a"]) == ("b", "a", "c")