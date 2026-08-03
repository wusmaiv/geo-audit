"""Registre des modules de vérification.

Ajouter un module se fait en l'important puis en l'ajoutant à CHECKS. L'ordre
de ce tuple est celui du rapport.
"""

from types import ModuleType

from geo_audit.checks import citability, crawlers, llms_txt, rendering, structured_data

CHECKS: tuple[ModuleType, ...] = (
    crawlers,
    llms_txt,
    structured_data,
    citability,
    rendering,
)

NAMES: tuple[str, ...] = tuple(module.NAME for module in CHECKS)


class UnknownCheckError(ValueError):
    """Un nom de module inconnu a été demandé en ligne de commande."""


def select(names: str | None) -> tuple[ModuleType, ...]:
    """Filtre les modules par nom, séparés par des virgules.

    Retourne tous les modules si names vaut None. L'ordre du registre est
    conservé, quel que soit l'ordre de la demande.
    """
    if names is None:
        return CHECKS

    demandes = [nom.strip() for nom in names.split(",") if nom.strip()]
    inconnus = [nom for nom in demandes if nom not in NAMES]
    if inconnus:
        raise UnknownCheckError(
            f"Module(s) inconnu(s) : {', '.join(inconnus)}. "
            f"Modules disponibles : {', '.join(NAMES)}."
        )
    return tuple(module for module in CHECKS if module.NAME in demandes)
