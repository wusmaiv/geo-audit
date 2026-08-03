from geo_audit.checks import structured_data
from geo_audit.models import PageData


def _page(html: str) -> PageData:
    return PageData(url="https://exemple.fr/", status_code=200, html=html)


COMPLET = """<html><head><script type="application/ld+json">
{"@type": "Article", "headline": "Titre", "author": {"@type": "Person", "name": "Ana"},
 "datePublished": "2026-01-01"}
</script></head><body></body></html>"""

INCOMPLET = """<html><head><script type="application/ld+json">
{"@type": "Article", "headline": "Titre"}
</script></head><body></body></html>"""


def test_aucun_json_ld_score_nul():
    result = structured_data.run(_page("<html><body>Rien</body></html>"))
    assert result.score == 0
    assert any(f.level == "fail" for f in result.findings)


def test_type_reconnu_et_complet_score_maximum():
    assert structured_data.run(_page(COMPLET)).score == structured_data.MAX_SCORE


def test_type_reconnu_mais_incomplet_perd_les_points_de_completude():
    result = structured_data.run(_page(INCOMPLET))
    assert result.score == 14
    assert any("author" in f.message for f in result.findings)


def test_type_non_reconnu_perd_les_points_de_type():
    html = '<script type="application/ld+json">{"@type": "Chose", "name": "x"}</script>'
    assert structured_data.run(_page(html)).score == 8


def test_bloc_illisible_est_penalise():
    html = COMPLET.replace("</head>", '<script type="application/ld+json">{oops}</script></head>')
    result = structured_data.run(_page(html))
    assert result.score == structured_data.MAX_SCORE - 4
    assert any("illisible" in f.message for f in result.findings)


def test_le_score_ne_descend_jamais_sous_zero():
    blocs = '<script type="application/ld+json">{oops}</script>' * 10
    assert structured_data.run(_page(blocs)).score == 0


def test_le_nom_et_le_bareme_sont_exposes():
    assert structured_data.NAME == "structured_data"
    assert structured_data.MAX_SCORE == 20
