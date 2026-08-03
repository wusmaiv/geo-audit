import json

from geo_audit.cli import main

PAGE = """<html><head><meta name="author" content="Ana"></head><body>
<h1>Titre</h1><time datetime="2026-01-01">2026</time>
<h2>Pourquoi ?</h2><p>Une réponse courte.</p>
<ul><li>a</li><li>b</li><li>c</li></ul>
<script type="application/ld+json">
{"@type": "Article", "headline": "T", "author": "Ana", "datePublished": "2026-01-01"}
</script>
</body></html>"""


def _routes(page: str = PAGE) -> dict[str, tuple[int, str]]:
    return {
        "https://exemple.fr/": (200, page),
        "https://exemple.fr/robots.txt": (200, "User-agent: *\nAllow: /\n"),
    }


def test_sortie_json_et_code_de_retour(make_client, capsys):
    code = main(["https://exemple.fr/", "--format", "json"], client=make_client(_routes()))
    donnees = json.loads(capsys.readouterr().out)
    assert donnees["url"] == "https://exemple.fr/"
    assert len(donnees["checks"]) == 5
    assert code in (0, 1)


def test_url_injoignable_retourne_deux(make_client, capsys):
    code = main(["https://exemple.fr/"], client=make_client({}))
    assert code == 2
    assert "injoignable" in capsys.readouterr().err


def test_module_inconnu_retourne_deux(make_client, capsys):
    code = main(["https://exemple.fr/", "--only", "inexistant"], client=make_client(_routes()))
    assert code == 2
    assert "inconnu" in capsys.readouterr().err


def test_option_only_limite_les_modules(make_client, capsys):
    main(
        ["https://exemple.fr/", "--only", "crawlers", "--format", "json"],
        client=make_client(_routes()),
    )
    donnees = json.loads(capsys.readouterr().out)
    assert [c["name"] for c in donnees["checks"]] == ["crawlers"]


def test_option_output_ecrit_un_fichier(make_client, tmp_path):
    destination = tmp_path / "rapport.md"
    main(
        ["https://exemple.fr/", "--format", "markdown", "--output", str(destination)],
        client=make_client(_routes()),
    )
    assert "# Rapport geo-audit" in destination.read_text(encoding="utf-8")


def test_score_faible_retourne_un(make_client, capsys):
    vide = '<html><body><div id="root"></div></body></html>'
    routes = {
        "https://exemple.fr/": (200, vide),
        "https://exemple.fr/robots.txt": (200, "User-agent: *\nDisallow: /\n"),
    }
    assert main(["https://exemple.fr/", "--format", "json"], client=make_client(routes)) == 1
