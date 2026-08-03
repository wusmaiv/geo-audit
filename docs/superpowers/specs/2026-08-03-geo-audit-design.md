# geo-audit — spécification de conception

Date : 2026-08-03
Statut : validé

## Intention

Outil en ligne de commande qui évalue la visibilité d'une page web auprès des
moteurs de recherche génératifs (AI Overviews, ChatGPT Search, Perplexity,
Claude). Une URL en entrée, un rapport noté en sortie.

Le projet a deux fonctions : être réellement utile en audit client, et servir de
vitrine publique sur GitHub pour une recherche de poste orientée SEO technique et
IA. Cette seconde fonction impose deux contraintes de conception :

- **aucune donnée confidentielle** — l'outil ne lit que des ressources déjà
  publiques (page HTML, `robots.txt`, `llms.txt`) et ne stocke rien ;
- **exécutable immédiatement par un tiers** — aucune clé d'API, aucun compte,
  aucun service tiers. `pip install` puis une commande.

## Périmètre

### Inclus

Une URL unique analysée, cinq modules de vérification, un score global sur 100,
un rapport Markdown ou JSON.

### Explicitement exclu

- Crawl multi-pages ou site entier
- Appel à un LLM pour commenter le rapport
- Interface web ou rapport HTML
- Base de données, historique, suivi dans le temps
- Rendu JavaScript (headless browser)

Ces exclusions sont délibérées. Le rapport HTML et un mode `--ai` optionnel sont
des évolutions envisageables une fois la version 1 publiée et stable.

## Modules de vérification

Chaque module produit une note sur 20. Le total forme un score sur 100.

### 1. `crawlers` — accès des robots IA

Récupère et analyse `robots.txt`. Pour chaque agent connu, détermine si l'accès
est **autorisé**, **bloqué** ou **non mentionné** :

GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, Claude-SearchBot,
PerplexityBot, Perplexity-User, Google-Extended, CCBot, Applebot-Extended,
meta-externalagent, Bytespider.

Un agent non mentionné est autorisé par défaut, mais signalé comme non
explicitement traité — c'est une décision que le site devrait prendre
consciemment. Un blocage n'est pas systématiquement une faute : le module le
signale sans le pénaliser lourdement, en rappelant l'arbitrage entre visibilité
et protection du contenu.

L'absence totale de `robots.txt`, une réponse en erreur, ou un fichier illisible
sont des cas à traiter explicitement.

### 2. `llms_txt` — fichier de contexte pour LLM

Vérifie la présence de `/llms.txt` et sa conformité à la convention :

- un titre `H1`
- une description en citation (`>`) juste après le titre
- des sections `H2` contenant des listes de liens Markdown
- chaque lien accompagné d'une description après un tiret

Signale également la présence de `/llms-full.txt`. Vérifie que les URL citées
répondent en 200 — sur un échantillon de cinq liens au maximum, pour ne pas
transformer l'outil en crawler.

L'absence de `llms.txt` est signalée comme une opportunité, pas comme une faute
grave : la convention n'est pas universellement adoptée.

### 3. `structured_data` — données structurées

Extrait tous les blocs `<script type="application/ld+json">` de la page. Pour
chaque bloc :

- valide que le JSON est syntaxiquement correct
- identifie le `@type`
- pour les types courants (Organization, WebSite, Article, BlogPosting,
  FAQPage, Product, LocalBusiness, BreadcrumbList), vérifie la présence des
  propriétés recommandées par Schema.org

Ne valide pas contre le vocabulaire Schema.org complet — une table de propriétés
attendues par type, maintenue dans le code, suffit et reste lisible.

### 4. `citability` — citabilité des passages

Un moteur génératif cite des extraits, pas des pages. Ce module évalue si la
page fournit des passages extractibles :

- hiérarchie `H1`/`H2`/`H3` cohérente, sans niveau sauté, un seul `H1`
- présence d'un paragraphe de réponse directe (40 mots ou moins) immédiatement
  après chaque `H2` interrogatif
- présence de listes et de tableaux
- date de publication ou de mise à jour détectable (balise `time`, JSON-LD
  `datePublished`/`dateModified`, `meta` article)
- auteur identifiable (JSON-LD `author`, `meta name="author"`, `rel="author"`)

### 5. `rendering` — contenu accessible sans JavaScript

La plupart des robots IA n'exécutent pas JavaScript. Ce module estime, à partir
du HTML servi seul, si le contenu principal est présent :

- ratio texte visible / poids HTML
- nombre de mots dans le corps de page
- présence d'un conteneur applicatif vide (`<div id="root">`, `id="app"`,
  `__next` sans contenu)
- présence et contenu d'éventuelles balises `<noscript>`

Ces signaux sont des heuristiques : le rapport les formule comme des indices, pas
comme un verdict.

## Architecture

```
geo_audit/
  __init__.py
  cli.py                    # analyse des arguments, orchestration, code de sortie
  fetch.py                  # unique couche réseau
  models.py                 # PageData, CheckResult, Finding
  scoring.py                # agrégation et pondération
  report.py                 # rendus Markdown, JSON, terminal
  checks/
    __init__.py             # registre des modules
    crawlers.py
    llms_txt.py
    structured_data.py
    citability.py
    rendering.py
tests/
  fixtures/                 # HTML, robots.txt, llms.txt figés
  test_crawlers.py
  test_llms_txt.py
  test_structured_data.py
  test_citability.py
  test_rendering.py
  test_scoring.py
  test_report.py
examples/
  <deux rapports d'audit réels commités>
```

### Contrat entre les couches

`fetch.py` est la seule fonction du programme qui touche au réseau. Elle
retourne un `PageData` — un objet inerte contenant l'URL finale après
redirections, le HTML brut, le contenu de `robots.txt`, celui de `llms.txt`, les
en-têtes HTTP et les codes de statut.

Chaque module de vérification expose une unique fonction :

```python
def run(page: PageData) -> CheckResult
```

Elle est pure : mêmes entrées, mêmes sorties, aucun effet de bord, aucun accès
réseau. Toute la suite de tests s'exécute donc hors ligne, sur des fixtures.

```python
@dataclass
class Finding:
    level: Literal["ok", "warn", "fail"]
    message: str          # ce qui a été constaté
    hint: str | None      # ce qu'il faut faire, le cas échéant

@dataclass
class CheckResult:
    name: str
    score: int
    max_score: int
    findings: list[Finding]
```

`scoring.py` agrège les `CheckResult` sans les connaître individuellement.
`report.py` transforme la liste de résultats en texte et n'effectue aucun calcul.

Cette séparation permet d'ajouter un module de vérification en écrivant un seul
fichier et une seule ligne dans le registre.

### Exception au découpage : `llms_txt`

Le module `llms_txt` a besoin de vérifier que les liens du fichier répondent, ce
qui suppose un accès réseau et contredit la pureté exigée ci-dessus. La
résolution : `fetch.py` effectue ces requêtes en amont et place les résultats
dans `PageData.llms_txt_link_status`, un dictionnaire URL → code HTTP. Le module
reste pur.

## Interface en ligne de commande

```
geo-audit URL [options]

  --format {markdown,json,terminal}   défaut : terminal
  --output CHEMIN                     écrit dans un fichier plutôt que stdout
  --only MODULE[,MODULE...]           n'exécute que les modules nommés
  --timeout SECONDES                  défaut : 10
  --user-agent CHAÎNE                 défaut : geo-audit/<version>
```

Code de sortie : `0` si le score atteint 70, `1` en dessous, `2` en cas d'erreur
technique (URL injoignable, DNS, timeout). Ce comportement rend l'outil
utilisable dans une intégration continue.

## Gestion des erreurs

Le principe : une ressource manquante n'interrompt jamais l'audit.

- **URL principale injoignable** — seul cas fatal. Message clair, sortie `2`.
- **`robots.txt` absent ou en erreur** — le module `crawlers` le signale comme
  constat et note en conséquence.
- **`llms.txt` absent** — cas nominal, largement majoritaire.
- **JSON-LD malformé** — signalé comme `fail` par le module `structured_data`,
  qui poursuit avec les autres blocs.
- **HTML illisible** — BeautifulSoup est tolérant ; en cas d'échec total, les
  modules dépendants retournent un score nul assorti d'un `Finding` explicatif.
- **Timeout réseau** — traité comme une absence, jamais comme une exception
  remontée à l'utilisateur.

Aucune trace d'exception Python ne doit apparaître à l'écran. Toute erreur
attendue est convertie en message lisible.

## Tests

`pytest`, sans aucun accès réseau. Les fixtures sont des fichiers figés dans
`tests/fixtures/`, capturés sur des sites publics et anonymisés si nécessaire.

Couverture visée, module par module :

- le cas nominal
- l'absence de la ressource
- la ressource malformée
- au moins un cas limite propre au module (par exemple : `robots.txt` avec un
  `User-agent: *` suivi de `Disallow: /`, `llms.txt` sans description, page à
  `H1` multiples)

`scoring.py` et `report.py` sont testés sur des `CheckResult` construits à la
main, sans passer par les modules.

## Dépendances

`httpx`, `beautifulsoup4`, `rich`. Rien d'autre. Développement : `pytest`,
`ruff`.

## Le dépôt comme vitrine

- **README en anglais**, avec une section en français en fin de document.
  Structure : le problème, ce que fait l'outil, installation, exemple de sortie
  réelle, ce que chaque module vérifie, licence.
- **Licence MIT.**
- **`pyproject.toml`** avec point d'entrée `geo-audit`.
- **GitHub Actions** : `ruff check` puis `pytest`, sur Python 3.11, 3.12 et 3.13.
  Badge dans le README.
- **`examples/`** : deux rapports d'audit commités, produits sur des sites
  publics — un site bien optimisé et un site qui l'est peu, pour montrer que le
  score discrimine.
- **Commits en anglais**, format conventionnel (`feat:`, `fix:`, `docs:`,
  `test:`), cohérent avec la norme du dépôt public.

## Nom du projet

`geo-audit` est provisoire. Vérifier la disponibilité sur PyPI et sur GitHub
avant la publication. Solutions de repli : `geo-audit-cli`, `llm-visibility`,
`aivis`.
