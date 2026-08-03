"""Types de données partagés par tout le programme.

Ces objets sont inertes : ils ne font aucun appel réseau et ne contiennent
aucune logique métier. Ils constituent le contrat entre la couche
d'entrée-sortie, les modules de vérification et le rendu du rapport.
"""

from dataclasses import dataclass, field
from typing import Literal

Level = Literal["ok", "warn", "fail"]


@dataclass(frozen=True)
class Finding:
    """Un constat unitaire produit par un module de vérification."""

    level: Level
    message: str
    hint: str | None = None


@dataclass(frozen=True)
class CheckResult:
    """Le résultat complet d'un module de vérification."""

    name: str
    score: int
    max_score: int
    findings: tuple[Finding, ...] = ()


@dataclass(frozen=True)
class PageData:
    """Tout ce qui a été récupéré sur le réseau, figé.

    Les modules de vérification ne reçoivent que cet objet : c'est ce qui leur
    permet d'être des fonctions pures et testables hors ligne.
    """

    url: str
    status_code: int
    html: str
    headers: dict[str, str] = field(default_factory=dict)
    robots_txt: str | None = None
    llms_txt: str | None = None
    llms_full_txt_found: bool = False
    llms_txt_link_status: dict[str, int] = field(default_factory=dict)
