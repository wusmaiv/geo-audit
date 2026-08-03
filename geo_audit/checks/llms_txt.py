"""Présence et conformité du fichier /llms.txt.

La convention n'est pas universellement adoptée : son absence est signalée
comme une occasion manquée, jamais comme une faute grave.
"""

from geo_audit.markdown import markdown_links
from geo_audit.models import CheckResult, Finding, PageData

NAME = "llms_txt"
MAX_SCORE = 20

POINTS_TITRE = 5
POINTS_DESCRIPTION = 4
POINTS_SECTIONS = 4
POINTS_LIENS = 4
POINTS_LIENS_VALIDES = 3


def run(page: PageData) -> CheckResult:
    """Note la présence et la conformité de llms.txt."""
    if not page.llms_txt:
        return CheckResult(
            name=NAME,
            score=0,
            max_score=MAX_SCORE,
            findings=(
                Finding(
                    level="warn",
                    message="Aucun fichier /llms.txt.",
                    hint="Publier un llms.txt : un titre, une description en citation, "
                    "puis des sections listant les pages de référence.",
                ),
            ),
        )

    lignes = page.llms_txt.splitlines()
    findings: list[Finding] = []
    score = 0

    # Titre H1 : première ligne non vide du fichier.
    non_vides = [ligne.strip() for ligne in lignes if ligne.strip()]
    a_un_titre = bool(non_vides) and non_vides[0].startswith("# ")
    if a_un_titre:
        score += POINTS_TITRE
        findings.append(Finding("ok", f"Titre H1 présent : « {non_vides[0][2:]} »."))
    else:
        findings.append(
            Finding("fail", "Pas de titre H1 en tête de fichier.", "Commencer par `# Nom du site`.")
        )

    # Description : première ligne non vide après la première, en citation.
    # On saute toujours la ligne d'ouverture, titre conforme ou non : sans quoi
    # un fichier sans H1 perdrait deux fois les mêmes points.
    suite = non_vides[1:]
    if suite and suite[0].startswith(">"):
        score += POINTS_DESCRIPTION
        findings.append(Finding("ok", "Description en citation présente."))
    else:
        findings.append(
            Finding(
                "warn",
                "Pas de description en citation après le titre.",
                "Ajouter une ligne `> Résumé du site en une phrase.`",
            )
        )

    sections = [ligne for ligne in non_vides if ligne.startswith("## ")]
    if sections:
        score += POINTS_SECTIONS
        findings.append(Finding("ok", f"{len(sections)} section(s) H2 déclarée(s)."))
    else:
        findings.append(
            Finding("warn", "Aucune section H2.", "Regrouper les liens sous des titres `## `.")
        )

    liens = markdown_links(page.llms_txt)
    if liens:
        score += POINTS_LIENS
        findings.append(Finding("ok", f"{len(liens)} lien(s) déclaré(s)."))
    else:
        findings.append(
            Finding("warn", "Aucun lien déclaré.", "Lister les pages de référence du site.")
        )

    casses = {url: code for url, code in page.llms_txt_link_status.items() if code != 200}
    if page.llms_txt_link_status and not casses:
        score += POINTS_LIENS_VALIDES
        findings.append(
            Finding("ok", f"{len(page.llms_txt_link_status)} lien(s) vérifié(s), tous valides.")
        )
    elif casses:
        detail = ", ".join(f"{url} ({code})" for url, code in sorted(casses.items()))
        findings.append(Finding("fail", f"Lien(s) en erreur : {detail}.", "Corriger ces URL."))

    if page.llms_full_txt_found:
        findings.append(Finding("ok", "Un fichier /llms-full.txt est également publié."))

    return CheckResult(NAME, score, MAX_SCORE, tuple(findings))
