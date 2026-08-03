from geo_audit.jsonld import extract_jsonld


def test_bloc_simple():
    html = """<html><head>
    <script type="application/ld+json">{"@type": "Organization", "name": "Exemple"}</script>
    </head></html>"""
    noeuds, erreurs = extract_jsonld(html)
    assert erreurs == []
    assert noeuds == [{"@type": "Organization", "name": "Exemple"}]


def test_liste_a_la_racine_est_aplatie():
    html = """<script type="application/ld+json">
    [{"@type": "Organization"}, {"@type": "WebSite"}]</script>"""
    noeuds, _ = extract_jsonld(html)
    assert [n["@type"] for n in noeuds] == ["Organization", "WebSite"]


def test_graph_est_aplati():
    html = """<script type="application/ld+json">
    {"@graph": [{"@type": "Article"}, {"@type": "Person"}]}</script>"""
    noeuds, _ = extract_jsonld(html)
    assert [n["@type"] for n in noeuds] == ["Article", "Person"]


def test_json_invalide_est_signale_sans_exception():
    html = '<script type="application/ld+json">{ceci n\'est pas du json}</script>'
    noeuds, erreurs = extract_jsonld(html)
    assert noeuds == []
    assert len(erreurs) == 1


def test_page_sans_json_ld():
    assert extract_jsonld("<html><body>Rien</body></html>") == ([], [])
