from geo_audit.markdown import markdown_links


def test_lien_simple():
    assert markdown_links("- [Docs](https://exemple.fr/docs)") == [
        ("Docs", "https://exemple.fr/docs")
    ]


def test_lien_avec_titre():
    texte = '[Accueil](https://exemple.fr/ "Page d\'accueil")'
    assert markdown_links(texte) == [("Accueil", "https://exemple.fr/")]


def test_les_images_sont_exclues():
    assert markdown_links("![Logo](/logo.png)") == []


def test_plusieurs_liens_dans_l_ordre():
    texte = "- [A](/a) : premier\n- [B](/b) : second\n"
    assert markdown_links(texte) == [("A", "/a"), ("B", "/b")]


def test_texte_sans_lien():
    assert markdown_links("Aucun lien ici.") == []
