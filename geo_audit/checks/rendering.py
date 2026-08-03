"""Accessibilité du contenu sans exécution de JavaScript.

La plupart des robots des moteurs génératifs ne rendent pas le JavaScript. Ce
module estime, à partir du seul HTML servi, si le contenu principal est déjà là.
Ce sont des indices, pas un verdict : les messages sont formulés en conséquence.
"""

from bs4 import BeautifulSoup

from geo_audit.models import CheckResult, Finding, PageData

NAME = "rendering"
MAX_SCORE = 20

MOTS_SUFFISANTS = 300
MOTS_MINIMUM = 100
RATIO_BON = 0.10
RATIO_FAIBLE = 0.03
TEXTE_CONTENEUR_MINIMUM = 50
TEXTE_NOSCRIPT_MINIMUM = 20

SELECTEURS_APPLICATIFS = ("#root", "#app", "#__next", "[data-reactroot]")


def visible_text(html: str) -> str:
    """Retourne le texte visible, scripts et styles retirés, espaces normalisés."""
    soup = BeautifulSoup(html, "html.parser")
    for balise in soup(["script", "style", "noscript", "template"]):
        balise.decompose()
    return " ".join(soup.get_text(" ").split())


def run(page: PageData) -> CheckResult:
    """Note la présence du contenu dans le HTML servi."""
    texte = visible_text(page.html)
    mots = len(texte.split())
    findings: list[Finding] = []
    score = 0

    score += _noter_volume(mots, findings)
    score += _noter_ratio(len(texte), len(page.html), findings)
    score += _noter_conteneur(page.html, findings)
    _signaler_noscript(page.html, findings)

    return CheckResult(NAME, score, MAX_SCORE, tuple(findings))


def _signaler_noscript(html: str, findings: list[Finding]) -> None:
    """Signale une solution de repli <noscript>, sans la noter.

    C'est un indice favorable, mais un <noscript> ne remplace pas un contenu
    servi en HTML : il ne rapporte donc aucun point.
    """
    soup = BeautifulSoup(html, "html.parser")
    for balise in soup.find_all("noscript"):
        contenu = " ".join(balise.get_text(" ").split())
        if len(contenu) >= TEXTE_NOSCRIPT_MINIMUM:
            findings.append(
                Finding("ok", "Une balise noscript fournit une solution de repli au contenu.")
            )
            return


def _noter_volume(mots: int, findings: list[Finding]) -> int:
    if mots >= MOTS_SUFFISANTS:
        findings.append(Finding("ok", f"{mots} mots présents dans le HTML servi."))
        return 8
    if mots >= MOTS_MINIMUM:
        findings.append(
            Finding(
                "warn",
                f"Seulement {mots} mots dans le HTML servi.",
                "Vérifier qu'aucune partie du contenu n'est chargée après coup en JavaScript.",
            )
        )
        return 4
    findings.append(
        Finding(
            "fail",
            f"{mots} mots seulement dans le HTML servi : le contenu semble absent avant "
            "exécution du JavaScript.",
            "Servir le contenu principal en HTML — rendu côté serveur ou pré-rendu.",
        )
    )
    return 0


def _noter_ratio(taille_texte: int, taille_html: int, findings: list[Finding]) -> int:
    if taille_html == 0:
        findings.append(Finding("fail", "Le document HTML est vide."))
        return 0

    ratio = taille_texte / taille_html
    pourcentage = f"{ratio:.1%}"
    if ratio >= RATIO_BON:
        findings.append(Finding("ok", f"Ratio texte/HTML de {pourcentage}."))
        return 6
    if ratio >= RATIO_FAIBLE:
        findings.append(
            Finding(
                "warn",
                f"Ratio texte/HTML de {pourcentage} : le balisage domine le contenu.",
                "Alléger le balisage ou étoffer le contenu rédactionnel.",
            )
        )
        return 3
    findings.append(
        Finding(
            "fail",
            f"Ratio texte/HTML de {pourcentage} : la page est presque uniquement du balisage.",
            "Vérifier que le contenu n'est pas injecté après chargement.",
        )
    )
    return 0


def _noter_conteneur(html: str, findings: list[Finding]) -> int:
    soup = BeautifulSoup(html, "html.parser")
    for selecteur in SELECTEURS_APPLICATIFS:
        element = soup.select_one(selecteur)
        if element is None:
            continue
        contenu = " ".join(element.get_text(" ").split())
        if len(contenu) < TEXTE_CONTENEUR_MINIMUM:
            findings.append(
                Finding(
                    "fail",
                    f"Conteneur applicatif « {selecteur} » vide dans le HTML servi : "
                    "l'application est rendue entièrement côté navigateur.",
                    "Activer le rendu côté serveur ou un pré-rendu pour les robots.",
                )
            )
            return 0
    findings.append(Finding("ok", "Aucun conteneur applicatif vide détecté."))
    return 6
