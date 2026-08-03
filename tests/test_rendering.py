from geo_audit.checks import rendering
from geo_audit.models import PageData


def _page(html: str) -> PageData:
    return PageData(url="https://exemple.fr/", status_code=200, html=html)


def _html_avec_mots(nombre: int, enveloppe: str = "<p>{}</p>") -> str:
    corps = enveloppe.format(" ".join(["contenu"] * nombre))
    return f"<html><body>{corps}</body></html>"


def test_visible_text_ignore_scripts_et_styles():
    html = (
        "<html><body><script>var a=1;</script>"
        "<style>p{color:red}</style><p>Bonjour</p></body></html>"
    )
    assert rendering.visible_text(html) == "Bonjour"


def test_page_riche_score_maximum():
    assert rendering.run(_page(_html_avec_mots(400))).score == rendering.MAX_SCORE


def test_page_moyenne_perd_des_points_de_volume():
    result = rendering.run(_page(_html_avec_mots(150)))
    assert result.score == rendering.MAX_SCORE - 4


def test_page_quasi_vide_perd_tout_le_volume():
    result = rendering.run(_page(_html_avec_mots(10)))
    assert any(f.level == "fail" for f in result.findings)
    # 0 point de volume, ratio et conteneur intacts.
    assert result.score == 12


def test_noscript_avec_contenu_est_signale_sans_etre_note():
    contenu = " ".join(["contenu"] * 400)
    nu = f"<html><body><p>{contenu}</p></body></html>"
    avec = (
        f"<html><body><p>{contenu}</p>"
        "<noscript>Version sans JavaScript disponible.</noscript></body></html>"
    )
    resultat_avec = rendering.run(_page(avec))
    assert resultat_avec.score == rendering.run(_page(nu)).score
    assert any("noscript" in f.message for f in resultat_avec.findings)


def test_conteneur_applicatif_vide_est_signale():
    html = '<html><body><div id="root"></div></body></html>'
    result = rendering.run(_page(html))
    assert any("conteneur" in f.message.lower() for f in result.findings)
    assert any(f.level == "fail" for f in result.findings)


def test_conteneur_applicatif_rempli_n_est_pas_penalise():
    html = f'<html><body><div id="root">{" ".join(["contenu"] * 400)}</div></body></html>'
    assert rendering.run(_page(html)).score == rendering.MAX_SCORE


def test_ratio_texte_html_faible_perd_des_points():
    bruit = "<div class='wrapper-tres-long-avec-beaucoup-de-classes-utilitaires'>" * 400
    html = f"<html><body>{bruit}<p>{' '.join(['mot'] * 350)}</p></body></html>"
    result = rendering.run(_page(html))
    assert result.score < rendering.MAX_SCORE


def test_page_vide_ne_leve_pas_d_exception():
    assert rendering.run(_page("")).score >= 0


def test_le_nom_et_le_bareme_sont_exposes():
    assert rendering.NAME == "rendering"
    assert rendering.MAX_SCORE == 20
