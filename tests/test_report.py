import json

from geo_audit.models import CheckResult, Finding
from geo_audit.report import render_json, render_markdown, render_terminal

RESULTS = [
    CheckResult(
        name="crawlers",
        score=18,
        max_score=20,
        findings=(
            Finding("ok", "Robots explicitement autorisés : GPTBot."),
            Finding("warn", "Robots non mentionnés : CCBot.", "Les nommer explicitement."),
        ),
    ),
    CheckResult(
        name="llms_txt",
        score=0,
        max_score=20,
        findings=(Finding("warn", "Aucun fichier /llms.txt."),),
    ),
]


def test_markdown_contient_l_essentiel():
    sortie = render_markdown("https://exemple.fr/", RESULTS, 45)
    assert "https://exemple.fr/" in sortie
    assert "45/100" in sortie
    assert "crawlers" in sortie
    assert "18/20" in sortie
    assert "Aucun fichier /llms.txt." in sortie
    assert "Les nommer explicitement." in sortie


def test_markdown_affiche_l_appreciation():
    assert "critique" in render_markdown("https://exemple.fr/", RESULTS, 45)


def test_json_est_valide_et_structure():
    donnees = json.loads(render_json("https://exemple.fr/", RESULTS, 45))
    assert donnees["url"] == "https://exemple.fr/"
    assert donnees["score"] == 45
    assert donnees["grade"] == "critique"
    assert len(donnees["checks"]) == 2
    assert donnees["checks"][0]["name"] == "crawlers"
    assert donnees["checks"][0]["findings"][1]["hint"] == "Les nommer explicitement."


def test_json_conserve_les_accents():
    sortie = render_json("https://exemple.fr/", RESULTS, 45)
    assert "autorisés" in sortie


def test_terminal_ecrit_sans_lever_d_exception(capsys):
    render_terminal("https://exemple.fr/", RESULTS, 45)
    capture = capsys.readouterr()
    assert "crawlers" in capture.out


def test_rapport_sans_resultat():
    sortie = render_markdown("https://exemple.fr/", [], 0)
    assert "https://exemple.fr/" in sortie
