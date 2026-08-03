"""Outillage de test partagé.

Aucun test du projet ne fait d'appel réseau réel. Cette fixture fabrique un
client httpx dont le transport répond depuis un dictionnaire de routes.
"""

import httpx
import pytest


@pytest.fixture
def make_client():
    """Retourne une fabrique de clients httpx simulés.

    `routes` associe une URL absolue à un couple (code HTTP, corps de réponse).
    Toute URL absente répond 404.
    """

    def _make(routes: dict[str, tuple[int, str]]) -> httpx.Client:
        def handler(request: httpx.Request) -> httpx.Response:
            status, body = routes.get(str(request.url), (404, ""))
            return httpx.Response(status, text=body)

        return httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)

    return _make
