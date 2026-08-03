from geo_audit.checks import citability
from geo_audit.models import PageData

IDEAL = """<html><head>
<meta name="author" content="Ana Costa">
</head><body>
<h1>Guide du référencement local</h1>
<time datetime="2026-01-15">15 janvier 2026</time>
<h2>Qu'est-ce que le référencement local ?</h2>
<p>Le référencement local regroupe les techniques qui font apparaître une
entreprise dans les résultats géolocalisés.</p>
<ul><li>Fiche établissement</li><li>Avis clients</li><li>Citations</li></ul>
<h3>Détail</h3>
<p>Un paragraphe de détail.</p>
</body></html>"""


def _page(html: str) -> PageData:
    return PageData(url="https://exemple.fr/", status_code=200, html=html)


def test_page_ideale_score_maximum():
    assert citability.run(_page(IDEAL)).score == citability.MAX_SCORE


def test_deux_h1_penalisent_la_hierarchie():
    html = IDEAL.replace("<h3>Détail</h3>", "<h1>Second titre</h1>")
    assert citability.run(_page(html)).score == citability.MAX_SCORE - 4


def test_niveau_saute_penalise_la_hierarchie():
    html = IDEAL.replace(
        "<h2>Qu'est-ce que le référencement local ?</h2>",
        "<h4>Qu'est-ce que le référencement local ?</h4>",
    )
    result = citability.run(_page(html))
    assert any("hiérarchie" in f.message.lower() for f in result.findings)


def test_reponse_trop_longue_perd_les_points():
    longue = " ".join(["mot"] * 60)
    html = IDEAL.replace(
        "<p>Le référencement local regroupe les techniques qui font apparaître une\n"
        "entreprise dans les résultats géolocalisés.</p>",
        f"<p>{longue}</p>",
    )
    assert citability.run(_page(html)).score == citability.MAX_SCORE - 4


def test_aucun_h2_interrogatif_vaut_deux_points_et_un_avertissement():
    html = IDEAL.replace("Qu'est-ce que le référencement local ?", "Définition")
    result = citability.run(_page(html))
    assert result.score == citability.MAX_SCORE - 2
    assert any(f.level == "warn" for f in result.findings)


def test_sans_liste_ni_tableau():
    html = IDEAL.replace(
        "<ul><li>Fiche établissement</li><li>Avis clients</li><li>Citations</li></ul>", ""
    )
    assert citability.run(_page(html)).score == citability.MAX_SCORE - 4


def test_sans_date():
    html = IDEAL.replace('<time datetime="2026-01-15">15 janvier 2026</time>', "")
    assert citability.run(_page(html)).score == citability.MAX_SCORE - 4


def test_sans_auteur():
    html = IDEAL.replace('<meta name="author" content="Ana Costa">', "")
    assert citability.run(_page(html)).score == citability.MAX_SCORE - 4


def test_auteur_et_date_lus_depuis_le_json_ld():
    html = (
        IDEAL.replace('<meta name="author" content="Ana Costa">', "")
        .replace('<time datetime="2026-01-15">15 janvier 2026</time>', "")
        .replace(
            "</head>",
            '<script type="application/ld+json">'
            '{"@type": "Article", "author": "Ana", "datePublished": "2026-01-15"}'
            "</script></head>",
        )
    )
    assert citability.run(_page(html)).score == citability.MAX_SCORE


def test_page_vide_ne_leve_pas_d_exception():
    result = citability.run(_page(""))
    assert 0 <= result.score <= citability.MAX_SCORE


def test_le_nom_et_le_bareme_sont_exposes():
    assert citability.NAME == "citability"
    assert citability.MAX_SCORE == 20
