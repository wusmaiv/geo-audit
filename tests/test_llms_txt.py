from geo_audit.checks import llms_txt
from geo_audit.models import PageData

CONFORME = """# Exemple

> Une agence web qui documente ses services.

## Services

- [Création de site](/services/creation) : sites vitrines
- [SEO](/services/seo) : référencement naturel
"""


def _page(contenu: str | None, statuts: dict[str, int] | None = None, full: bool = False):
    return PageData(
        url="https://exemple.fr/",
        status_code=200,
        html="",
        llms_txt=contenu,
        llms_full_txt_found=full,
        llms_txt_link_status=statuts or {},
    )


def test_fichier_absent_score_nul_et_avertissement():
    result = llms_txt.run(_page(None))
    assert result.score == 0
    assert [f.level for f in result.findings] == ["warn"]


def test_fichier_conforme_score_maximum():
    statuts = {"https://exemple.fr/services/creation": 200, "https://exemple.fr/services/seo": 200}
    result = llms_txt.run(_page(CONFORME, statuts))
    assert result.score == llms_txt.MAX_SCORE


def test_titre_manquant_retire_cinq_points():
    sans_titre = CONFORME.replace("# Exemple\n", "Exemple\n")
    statuts = {"https://exemple.fr/services/creation": 200}
    result = llms_txt.run(_page(sans_titre, statuts))
    assert result.score == llms_txt.MAX_SCORE - 5
    assert any(f.level == "fail" for f in result.findings)


def test_description_manquante_retire_quatre_points():
    sans_description = CONFORME.replace("> Une agence web qui documente ses services.\n\n", "")
    statuts = {"https://exemple.fr/services/creation": 200}
    result = llms_txt.run(_page(sans_description, statuts))
    assert result.score == llms_txt.MAX_SCORE - 4


def test_lien_casse_retire_trois_points():
    statuts = {"https://exemple.fr/services/creation": 404}
    result = llms_txt.run(_page(CONFORME, statuts))
    assert result.score == llms_txt.MAX_SCORE - 3
    assert any("404" in f.message for f in result.findings)


def test_llms_full_est_signale_sans_etre_note():
    statuts = {"https://exemple.fr/services/creation": 200}
    avec = llms_txt.run(_page(CONFORME, statuts, full=True))
    sans = llms_txt.run(_page(CONFORME, statuts, full=False))
    assert avec.score == sans.score
    assert any("llms-full.txt" in f.message for f in avec.findings)


def test_fichier_vide_ne_leve_pas_d_exception():
    result = llms_txt.run(_page(""))
    assert result.score == 0


def test_le_nom_et_le_bareme_sont_exposes():
    assert llms_txt.NAME == "llms_txt"
    assert llms_txt.MAX_SCORE == 20
