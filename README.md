# geo-audit

[![CI](https://github.com/wusmaiv/geo-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/wusmaiv/geo-audit/actions/workflows/ci.yml)

Audit how visible a web page is to generative search engines — Google AI
Overviews, ChatGPT Search, Perplexity, Claude.

Classic SEO tools measure how a page ranks. They say nothing about whether an
AI answer engine can reach the page, parse it, and quote a passage from it.
`geo-audit` answers that second question. One URL in, a scored report out.

No API key. No account. No third-party service.

## Install

    pip install geo-audit-cli

## Use

    geo-audit https://example.com/
    geo-audit https://example.com/ --format markdown --output report.md
    geo-audit https://example.com/ --only crawlers,llms_txt --format json

Exit code is 0 when the score reaches 70, 1 below, 2 on a technical error —
so it drops into CI as-is.

## What it checks

| Module | Question it answers |
| --- | --- |
| `crawlers` | Does `robots.txt` allow GPTBot, ClaudeBot, PerplexityBot, Google-Extended and the rest — and is the decision explicit? |
| `llms_txt` | Is there an `/llms.txt`, does it follow the convention, do its links resolve? |
| `structured_data` | Is there valid JSON-LD, and are the expected properties filled in? |
| `citability` | Can a passage be quoted on its own — heading hierarchy, short direct answers, lists, a date, an author? |
| `rendering` | Is the content in the served HTML, or does it only appear after JavaScript runs? |

Each module scores out of 20, for a total out of 100.

Blocking an AI crawler is not treated as a mistake — it is a tradeoff between
reach and control. The `crawlers` module rewards an explicit decision either
way, and only penalises blocking every engine at once.

## Example output

```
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

- ⚠️ Robots non mentionnés dans robots.txt : GPTBot, OAI-SearchBot, ClaudeBot, …
  - *Les nommer explicitement pour rendre la décision lisible et durable.*

## llms_txt — 0/20

- ⚠️ Aucun fichier /llms.txt.
  - *Publier un llms.txt : un titre, une description en citation, puis des
    sections listant les pages de référence.*
```

See `examples/` for two full reports — one site at 70/100, one at 30/100.

Report text is in French; the tool and its documentation are in English.

## Development

    python3 -m venv .venv
    .venv/bin/pip install -e ".[dev]"
    .venv/bin/pytest
    .venv/bin/ruff check .

The test suite makes no network calls: the HTTP layer is exercised through
`httpx.MockTransport`, everything else runs on frozen fixtures.

## Design

One I/O function builds an inert `PageData`. Every check is a pure function
`run(page) -> CheckResult`. Scoring aggregates without knowing the checks,
rendering formats without computing anything. Adding a check means writing one
file and one line in the registry.

Three dependencies: `httpx`, `beautifulsoup4`, `rich`.

## Limitations

`rendering` does not execute JavaScript — that is the point, since most AI
crawlers do not either, but it means a page served behind an aggressive CDN or
a bot wall may be misread. `structured_data` validates against a table of
common Schema.org types rather than the full vocabulary. Both modules report
signals, not verdicts.

## License

MIT.

---

## En français

`geo-audit` mesure la visibilité d'une page auprès des moteurs de recherche
génératifs. Les outils SEO classiques évaluent le positionnement ; ils ne
disent rien de la capacité d'un moteur de réponse à atteindre la page, à la
comprendre et à en citer un extrait. C'est ce que cet outil évalue, en cinq
modules notés sur 20 : accès des robots IA, fichier `llms.txt`, données
structurées, citabilité des passages, et présence du contenu sans JavaScript.

Aucune clé d'API, aucun compte, aucune donnée transmise à un tiers.
