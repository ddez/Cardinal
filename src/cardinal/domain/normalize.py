"""Normalisation des valeurs de contact. Fonctions pures, sans I/O."""

import re
import unicodedata

import phonenumbers

DEFAULT_REGION = "FR"


def unique(items):
    """Dédoublonne en conservant l'ordre d'apparition."""
    return tuple(dict.fromkeys(items))


def normalize_email(raw: str) -> str:
    """Minuscules, sans espaces ni préfixe mailto:. Chaîne vide si invalide."""
    email = raw.strip().removeprefix("mailto:").strip().lower()
    local, sep, domain = email.partition("@")
    return email if sep and local and "." in domain else ""


def normalize_phone(raw: str, region: str = DEFAULT_REGION) -> str:
    """Numéro en E.164 (+33612345678) si possible, sinon chiffres nettoyés.

    Chaîne vide si rien d'exploitable.
    """
    text = raw.strip().removeprefix("tel:").split(";")[0].strip()
    try:
        number = phonenumbers.parse(text, region)
        if phonenumbers.is_possible_number(number):
            return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        pass
    # Repli : on garde les chiffres (et un + initial) pour ne pas perdre l'info
    digits = re.sub(r"\D", "", text)
    if len(digits) < 3:
        return ""
    return ("+" if text.startswith("+") else "") + digits


def name_key(*parts: str) -> str:
    """Clé de comparaison de noms : sans accents, sans casse, sans ponctuation,
    mots triés. "Jean-Pierre DUPONT" et "Dupont, Jean Pierre" donnent la même clé.
    """
    text = unicodedata.normalize("NFKD", " ".join(p for p in parts if p))
    text = "".join(c for c in text if not unicodedata.combining(c))
    tokens = re.findall(r"[^\W_]+", text.casefold())
    return " ".join(sorted(tokens))