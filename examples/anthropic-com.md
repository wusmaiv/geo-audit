# Rapport geo-audit

**URL analysée :** https://www.anthropic.com/
**Score global :** 30/100 — critique

| Module | Score |
| --- | --- |
| crawlers | 10/20 |
| llms_txt | 0/20 |
| structured_data | 0/20 |
| citability | 6/20 |
| rendering | 14/20 |

## crawlers — 10/20

- ⚠️ Robots non mentionnés dans robots.txt : GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, Claude-SearchBot, PerplexityBot, Perplexity-User, Google-Extended, CCBot, Applebot-Extended, meta-externalagent, Bytespider.
  - *Les nommer explicitement pour rendre la décision lisible et durable.*

## llms_txt — 0/20

- ⚠️ Aucun fichier /llms.txt.
  - *Publier un llms.txt : un titre, une description en citation, puis des sections listant les pages de référence.*

## structured_data — 0/20

- ❌ Aucune donnée structurée JSON-LD exploitable sur la page.
  - *Ajouter au minimum un bloc Organization ou Article.*

## citability — 6/20

- ⚠️ Hiérarchie des titres irrégulière : un niveau de titre sauté.
  - *Un seul H1, puis des niveaux consécutifs sans saut.*
- ⚠️ Aucun titre H2 formulé comme une question.
  - *Les intertitres interrogatifs suivis d'une réponse courte sont le format que les moteurs génératifs citent le plus volontiers.*
- ✅ La page contient des listes ou des tableaux.
- ⚠️ Aucune date détectable.
  - *Exposer la date via une balise <time datetime> ou datePublished en JSON-LD.*
- ⚠️ Aucun auteur identifiable.
  - *Renseigner author en JSON-LD ou une balise <meta name="author">.*

## rendering — 14/20

- ✅ 677 mots présents dans le HTML servi.
- ❌ Ratio texte/HTML de 2.6% : la page est presque uniquement du balisage.
  - *Vérifier que le contenu n'est pas injecté après chargement.*
- ✅ Aucun conteneur applicatif vide détecté.
