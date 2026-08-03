"""Extraction des blocs JSON-LD d'une page HTML.

Partagé par le module structured_data, qui les note, et par le module
citability, qui y cherche l'auteur et les dates.
"""

import json

from bs4 import BeautifulSoup


def extract_jsonld(html: str) -> tuple[list[dict], list[str]]:
    """Retourne les nœuds JSON-LD aplatis et les erreurs de parsage rencontrées.

    Les listes à la racine et les @graph sont aplatis : l'appelant manipule
    toujours une liste plate de dictionnaires.
    """
    soup = BeautifulSoup(html, "html.parser")
    noeuds: list[dict] = []
    erreurs: list[str] = []

    for index, script in enumerate(soup.find_all("script", type="application/ld+json"), start=1):
        contenu = script.string or script.get_text()
        try:
            donnees = json.loads(contenu)
        except (json.JSONDecodeError, TypeError) as exc:
            erreurs.append(f"Bloc JSON-LD n°{index} illisible : {exc}")
            continue
        noeuds.extend(_aplatir(donnees))

    return noeuds, erreurs


def _aplatir(donnees: object) -> list[dict]:
    """Développe listes et @graph en une liste plate de dictionnaires."""
    if isinstance(donnees, list):
        resultat: list[dict] = []
        for element in donnees:
            resultat.extend(_aplatir(element))
        return resultat
    if isinstance(donnees, dict):
        if "@graph" in donnees:
            return _aplatir(donnees["@graph"])
        return [donnees]
    return []
