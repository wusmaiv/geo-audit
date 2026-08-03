import httpx
import pytest

from geo_audit.fetch import FetchError, fetch_page

PAGE_HTML = "<html><body><h1>Titre</h1></body></html>"
ROBOTS = "User-agent: GPTBot\nAllow: /\n"
LLMS = "# Exemple\n\n> Description\n\n## Docs\n\n- [Guide](/guide) : le guide\n"


def test_recupere_page_robots_et_llms(make_client):
    client = make_client(
        {
            "https://exemple.fr/": (200, PAGE_HTML),
            "https://exemple.fr/robots.txt": (200, ROBOTS),
            "https://exemple.fr/llms.txt": (200, LLMS),
            "https://exemple.fr/llms-full.txt": (200, "# Complet"),
            "https://exemple.fr/guide": (200, ""),
        }
    )
    page = fetch_page("https://exemple.fr/", client=client)

    assert page.status_code == 200
    assert page.html == PAGE_HTML
    assert page.robots_txt == ROBOTS
    assert page.llms_txt == LLMS
    assert page.llms_full_txt_found is True
    assert page.llms_txt_link_status == {"https://exemple.fr/guide": 200}


def test_ressources_absentes_ne_font_pas_echouer(make_client):
    client = make_client({"https://exemple.fr/": (200, PAGE_HTML)})
    page = fetch_page("https://exemple.fr/", client=client)

    assert page.robots_txt is None
    assert page.llms_txt is None
    assert page.llms_full_txt_found is False
    assert page.llms_txt_link_status == {}


def test_page_en_erreur_leve_fetch_error(make_client):
    client = make_client({"https://exemple.fr/": (500, "")})
    with pytest.raises(FetchError, match="500"):
        fetch_page("https://exemple.fr/", client=client)


def test_erreur_reseau_leve_fetch_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("nom de domaine introuvable")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(FetchError, match="injoignable"):
        fetch_page("https://inexistant.invalid/", client=client)


def test_un_lien_llms_casse_est_signale(make_client):
    client = make_client(
        {
            "https://exemple.fr/": (200, PAGE_HTML),
            "https://exemple.fr/llms.txt": (200, LLMS),
        }
    )
    page = fetch_page("https://exemple.fr/", client=client)
    assert page.llms_txt_link_status == {"https://exemple.fr/guide": 404}


def test_au_plus_cinq_liens_verifies(make_client):
    liens = "".join(f"- [P{i}](/p{i}) : page\n" for i in range(8))
    routes = {
        "https://exemple.fr/": (200, PAGE_HTML),
        "https://exemple.fr/llms.txt": (200, f"# T\n\n> D\n\n## S\n\n{liens}"),
    }
    routes.update({f"https://exemple.fr/p{i}": (200, "") for i in range(8)})
    page = fetch_page("https://exemple.fr/", client=make_client(routes))
    assert len(page.llms_txt_link_status) == 5
