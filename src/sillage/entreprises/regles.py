"""Ce qu'un nom d'entreprise doit respecter."""

CARACTERES_AU_PLUS = 200


def nettoyer_nom(saisie: str) -> str:
    """ENT-01 : un nom se garde sans espace au début, à la fin, ni en double."""
    return " ".join(saisie.split())


def refus_du_nom(nom: str) -> str | None:
    """ENT-01 : une entreprise a un nom, de 200 caractères au plus. Rend ce qui ne va pas."""
    if not nom:
        return "Il manque le nom."
    if len(nom) > CARACTERES_AU_PLUS:
        return f"Ce nom est trop long : {CARACTERES_AU_PLUS} caractères au plus."
    return None
