"""Ce que l'utilisateur peut demander aux candidatures."""


def nom_du_type(spontanee: bool) -> str:
    """Le nom affiché pour le type d'une candidature."""
    return "Spontanée" if spontanee else "Réponse à une offre"
