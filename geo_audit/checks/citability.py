"""Citabilité des passages de la page.

Un moteur génératif ne cite pas une page, il cite un extrait. Ce module
mesure si la page fournit des passages autonomes, datés et attribuables.
"""

from bs4 import BeautifulSoup

from geo_audit.jsonld import extract_jsonld
from geo_audit.models import CheckResult, Finding, PageData

NAME = "citability"
MAX_SCORE = 20

POINTS_PAR_SIGNAL = 4
MAX_ANSWER_WORDS = 40

INTERROGATIFS = (
    "comment",
    "pourquoi",
    "quel",
    "quelle",
    "quels",
    "quelles",
    "qu'est-ce",
    "combien",
    "quand",
    "où",
    "qui",
    "est-ce",
    "what",
    "why",
    "how",
    "when",
    "where",
    "who",
    "which",
)


def _est_une_question(texte: str) -> bool:
    """Le titre est-il formulé comme une question ?"""
    normalise = texte.strip().lower()
    return normalise.endswith("?") or normalise.startswith(INTERROGATIFS)


def _compter_mots(texte: str) -> int:
    return len(texte.split())


def run(page: PageData) -> CheckResult:
    """Note la citabilité de la page."""
    soup = BeautifulSoup(page.html, "html.parser")
    noeuds, _ = extract_jsonld(page.html)
    findings: list[Finding] = []
    score = 0

    score += _noter_hierarchie(soup, findings)
    score += _noter_reponses(soup, findings)
    score += _noter_listes(soup, findings)
    score += _noter_date(soup, noeuds, findings)
    score += _noter_auteur(soup, noeuds, findings)

    return CheckResult(NAME, score, MAX_SCORE, tuple(findings))


def _noter_hierarchie(soup: BeautifulSoup, findings: list[Finding]) -> int:
    titres = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    niveaux = [int(titre.name[1]) for titre in titres]
    nb_h1 = niveaux.count(1)
    # Les deux séquences sont volontairement décalées d'un cran : on compare
    # chaque niveau de titre à celui qui le suit.
    paires = zip(niveaux, niveaux[1:], strict=False)
    saut = any(suivant - courant > 1 for courant, suivant in paires)

    if nb_h1 == 1 and not saut:
        findings.append(Finding("ok", "Hiérarchie des titres cohérente, un seul H1."))
        return POINTS_PAR_SIGNAL

    detail = []
    if nb_h1 != 1:
        detail.append(f"{nb_h1} balise(s) H1")
    if saut:
        detail.append("un niveau de titre sauté")
    findings.append(
        Finding(
            "warn",
            f"Hiérarchie des titres irrégulière : {', '.join(detail)}.",
            "Un seul H1, puis des niveaux consécutifs sans saut.",
        )
    )
    return 0


def _noter_reponses(soup: BeautifulSoup, findings: list[Finding]) -> int:
    questions = [h2 for h2 in soup.find_all("h2") if _est_une_question(h2.get_text())]
    if not questions:
        findings.append(
            Finding(
                "warn",
                "Aucun titre H2 formulé comme une question.",
                "Les intertitres interrogatifs suivis d'une réponse courte sont le "
                "format que les moteurs génératifs citent le plus volontiers.",
            )
        )
        return POINTS_PAR_SIGNAL // 2

    repondues = 0
    for question in questions:
        paragraphe = question.find_next("p")
        if paragraphe and _compter_mots(paragraphe.get_text()) <= MAX_ANSWER_WORDS:
            repondues += 1

    if repondues == len(questions):
        findings.append(
            Finding("ok", f"{repondues} question(s) suivie(s) d'une réponse directe et courte.")
        )
    else:
        findings.append(
            Finding(
                "warn",
                f"{len(questions) - repondues} question(s) sur {len(questions)} sans réponse "
                f"courte immédiate.",
                f"Placer sous chaque H2 interrogatif un paragraphe de {MAX_ANSWER_WORDS} mots "
                "ou moins qui répond directement.",
            )
        )
    return (POINTS_PAR_SIGNAL * repondues) // len(questions)


def _noter_listes(soup: BeautifulSoup, findings: list[Finding]) -> int:
    # Trois éléments de liste au minimum : une navigation à deux entrées ne compte pas.
    if len(soup.find_all("li")) >= 3 or soup.find("table"):
        findings.append(Finding("ok", "La page contient des listes ou des tableaux."))
        return POINTS_PAR_SIGNAL
    findings.append(
        Finding(
            "warn",
            "Aucune liste ni tableau exploitable.",
            "Structurer les énumérations : les moteurs les reprennent telles quelles.",
        )
    )
    return 0


def _noter_date(soup: BeautifulSoup, noeuds: list[dict], findings: list[Finding]) -> int:
    depuis_html = soup.find("time", attrs={"datetime": True}) is not None
    depuis_meta = soup.find("meta", attrs={"property": "article:published_time"}) is not None
    depuis_jsonld = any(n.get("datePublished") or n.get("dateModified") for n in noeuds)

    if depuis_html or depuis_meta or depuis_jsonld:
        findings.append(Finding("ok", "Une date de publication ou de mise à jour est détectable."))
        return POINTS_PAR_SIGNAL
    findings.append(
        Finding(
            "warn",
            "Aucune date détectable.",
            "Exposer la date via une balise <time datetime> ou datePublished en JSON-LD.",
        )
    )
    return 0


def _noter_auteur(soup: BeautifulSoup, noeuds: list[dict], findings: list[Finding]) -> int:
    depuis_meta = soup.find("meta", attrs={"name": "author"}) is not None
    depuis_rel = soup.find(attrs={"rel": "author"}) is not None
    depuis_jsonld = any(n.get("author") for n in noeuds)

    if depuis_meta or depuis_rel or depuis_jsonld:
        findings.append(Finding("ok", "Un auteur est identifiable."))
        return POINTS_PAR_SIGNAL
    findings.append(
        Finding(
            "warn",
            "Aucun auteur identifiable.",
            'Renseigner author en JSON-LD ou une balise <meta name="author">.',
        )
    )
    return 0
