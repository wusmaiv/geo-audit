"""Extraction minimale de liens Markdown.

Partagé par la couche réseau, qui vérifie que les liens de llms.txt répondent,
et par le module de vérification llms_txt, qui compte les liens déclarés.
"""

import re

# Le préfixe négatif (?<!!) écarte les images ![alt](src), qui ne sont pas
# des liens à suivre. Le groupe optionnel absorbe un titre entre guillemets.
_LINK_RE = re.compile(r'(?<!!)\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')


def markdown_links(text: str) -> list[tuple[str, str]]:
    """Retourne les couples (libellé, cible) de tous les liens Markdown, dans l'ordre."""
    return [(match.group(1), match.group(2)) for match in _LINK_RE.finditer(text)]
