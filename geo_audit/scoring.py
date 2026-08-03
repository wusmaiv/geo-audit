"""Agrégation des résultats en un score sur 100.

Ce module ne connaît aucun module de vérification en particulier : il ne
manipule que des CheckResult. Le score est ramené sur 100 même lorsqu'une
partie seulement des modules a été exécutée.
"""

from collections.abc import Sequence

from geo_audit.models import CheckResult

PASS_THRESHOLD = 70


def total_score(results: Sequence[CheckResult]) -> int:
    """Retourne le score global sur 100, arrondi à l'entier inférieur."""
    total_max = sum(result.max_score for result in results)
    if total_max == 0:
        return 0
    obtenu = sum(result.score for result in results)
    return (100 * obtenu) // total_max


def grade(score: int) -> str:
    """Traduit un score en appréciation lisible."""
    if score >= 85:
        return "excellent"
    if score >= PASS_THRESHOLD:
        return "bon"
    if score >= 50:
        return "à améliorer"
    return "critique"
