"""Unique couche d'entrée-sortie du programme.

Tout ce qui touche au réseau est ici. Le reste du code ne manipule que le
PageData produit par fetch_page, ce qui rend les modules de vérification purs
et testables hors ligne.
"""

from urllib.parse import urljoin, urlparse

import httpx

from geo_audit.markdown import markdown_links
from geo_audit.models import PageData

DEFAULT_TIMEOUT = 10.0
DEFAULT_USER_AGENT = "geo-audit/0.1.0 (+https://github.com/)"

# On se contente d'un échantillon : l'outil audite une page, il ne crawle pas.
MAX_LLMS_LINKS_CHECKED = 5


class FetchError(Exception):
    """L'URL principale est injoignable. Seule erreur fatale du programme."""


def fetch_page(
    url: str,
    *,
    client: httpx.Client,
    timeout: float = DEFAULT_TIMEOUT,
    user_agent: str = DEFAULT_USER_AGENT,
) -> PageData:
    """Récupère la page et les ressources annexes du même domaine.

    Une ressource annexe manquante n'interrompt jamais l'audit : elle vaut None.
    """
    headers = {"User-Agent": user_agent}
    try:
        response = client.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    except httpx.HTTPError as exc:
        raise FetchError(f"URL injoignable : {url} ({exc})") from exc

    if response.status_code >= 400:
        raise FetchError(f"URL injoignable : {url} (HTTP {response.status_code})")

    final_url = str(response.url)
    origin = _origin(final_url)

    robots_txt = _get_text(client, f"{origin}/robots.txt", headers, timeout)
    llms_txt = _get_text(client, f"{origin}/llms.txt", headers, timeout)
    llms_full_found = _get_text(client, f"{origin}/llms-full.txt", headers, timeout) is not None

    link_status: dict[str, int] = {}
    if llms_txt is not None:
        link_status = _check_links(client, llms_txt, origin, headers, timeout)

    return PageData(
        url=final_url,
        status_code=response.status_code,
        html=response.text,
        headers=dict(response.headers),
        robots_txt=robots_txt,
        llms_txt=llms_txt,
        llms_full_txt_found=llms_full_found,
        llms_txt_link_status=link_status,
    )


def _origin(url: str) -> str:
    """Retourne le schéma et le domaine, sans barre finale."""
    parts = urlparse(url)
    return f"{parts.scheme}://{parts.netloc}"


def _get_text(
    client: httpx.Client, url: str, headers: dict[str, str], timeout: float
) -> str | None:
    """Récupère une ressource annexe. Toute anomalie vaut absence."""
    try:
        response = client.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    return response.text


def _check_links(
    client: httpx.Client,
    llms_txt: str,
    origin: str,
    headers: dict[str, str],
    timeout: float,
) -> dict[str, int]:
    """Vérifie que les premiers liens déclarés dans llms.txt répondent.

    Le code 0 signale une erreur réseau, distincte d'un code HTTP d'erreur.
    """
    statuses: dict[str, int] = {}
    for _, target in markdown_links(llms_txt)[:MAX_LLMS_LINKS_CHECKED]:
        absolute = urljoin(f"{origin}/", target)
        try:
            response = client.head(
                absolute, headers=headers, timeout=timeout, follow_redirects=True
            )
            # Certains serveurs refusent HEAD ; on retente en GET.
            if response.status_code == 405:
                response = client.get(
                    absolute, headers=headers, timeout=timeout, follow_redirects=True
                )
            statuses[absolute] = response.status_code
        except httpx.HTTPError:
            statuses[absolute] = 0
    return statuses
