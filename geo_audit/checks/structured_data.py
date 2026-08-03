"""Présence et complétude des données structurées JSON-LD.

La validation ne porte pas sur le vocabulaire Schema.org complet : une table
des propriétés attendues pour les types courants suffit et reste lisible.
"""

from geo_audit.jsonld import extract_jsonld
from geo_audit.models import CheckResult, Finding, PageData

NAME = "structured_data"
MAX_SCORE = 20

POINTS_PRESENCE = 8
POINTS_TYPE_RECONNU = 6
POINTS_COMPLETUDE = 6
PENALITE_BLOC_ILLISIBLE = 4

EXPECTED_PROPERTIES: dict[str, tuple[str, ...]] = {
    "Organization": ("name", "url"),
    "WebSite": ("name", "url"),
    "Article": ("headline", "author", "datePublished"),
    "BlogPosting": ("headline", "author", "datePublished"),
    "FAQPage": ("mainEntity",),
    "Product": ("name", "offers"),
    "LocalBusiness": ("name", "address", "telephone"),
    "BreadcrumbList": ("itemListElement",),
}


def _type_de(noeud: dict) -> str | None:
    """Retourne le @type d'un nœud, en prenant le premier si c'est une liste."""
    valeur = noeud.get("@type")
    if isinstance(valeur, list):
        return str(valeur[0]) if valeur else None
    return str(valeur) if valeur else None


def run(page: PageData) -> CheckResult:
    """Note les données structurées de la page."""
    noeuds, erreurs = extract_jsonld(page.html)
    findings: list[Finding] = []

    for erreur in erreurs:
        findings.append(
            Finding("fail", erreur, "Corriger la syntaxe JSON : un bloc illisible est ignoré.")
        )

    if not noeuds:
        findings.append(
            Finding(
                "fail",
                "Aucune donnée structurée JSON-LD exploitable sur la page.",
                "Ajouter au minimum un bloc Organization ou Article.",
            )
        )
        return CheckResult(NAME, 0, MAX_SCORE, tuple(findings))

    score = POINTS_PRESENCE
    types = [t for t in (_type_de(n) for n in noeuds) if t]
    findings.append(Finding("ok", f"Types JSON-LD détectés : {', '.join(types) or 'aucun'}."))

    reconnus = [n for n in noeuds if _type_de(n) in EXPECTED_PROPERTIES]
    if not reconnus:
        findings.append(
            Finding(
                "warn",
                "Aucun type courant reconnu parmi les blocs présents.",
                f"Types pris en compte : {', '.join(sorted(EXPECTED_PROPERTIES))}.",
            )
        )
        return CheckResult(
            NAME,
            max(0, score - PENALITE_BLOC_ILLISIBLE * len(erreurs)),
            MAX_SCORE,
            tuple(findings),
        )

    score += POINTS_TYPE_RECONNU

    complets = 0
    for noeud in reconnus:
        type_ = _type_de(noeud)
        manquantes = [p for p in EXPECTED_PROPERTIES[type_] if not noeud.get(p)]
        if manquantes:
            findings.append(
                Finding(
                    "warn",
                    f"{type_} : propriété(s) manquante(s) — {', '.join(manquantes)}.",
                    "Compléter ces propriétés pour que le nœud soit exploitable.",
                )
            )
        else:
            complets += 1

    score += (POINTS_COMPLETUDE * complets) // len(reconnus)
    if complets == len(reconnus):
        findings.append(Finding("ok", "Tous les nœuds reconnus sont complets."))

    score -= PENALITE_BLOC_ILLISIBLE * len(erreurs)
    return CheckResult(NAME, max(0, score), MAX_SCORE, tuple(findings))
