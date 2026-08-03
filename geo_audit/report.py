"""Mise en forme du rapport.

Ce module ne calcule rien : il reçoit des CheckResult et un score déjà établis
et se contente de les présenter.
"""

import json
from collections.abc import Sequence

from rich.console import Console
from rich.table import Table

from geo_audit.models import CheckResult
from geo_audit.scoring import grade

SYMBOLS = {"ok": "✅", "warn": "⚠️", "fail": "❌"}
COLORS = {"ok": "green", "warn": "yellow", "fail": "red"}


def render_markdown(url: str, results: Sequence[CheckResult], score: int) -> str:
    """Construit le rapport complet en Markdown."""
    lignes = [
        "# Rapport geo-audit",
        "",
        f"**URL analysée :** {url}",
        f"**Score global :** {score}/100 — {grade(score)}",
        "",
        "| Module | Score |",
        "| --- | --- |",
    ]
    lignes += [f"| {result.name} | {result.score}/{result.max_score} |" for result in results]
    lignes.append("")

    for result in results:
        lignes.append(f"## {result.name} — {result.score}/{result.max_score}")
        lignes.append("")
        for finding in result.findings:
            lignes.append(f"- {SYMBOLS[finding.level]} {finding.message}")
            if finding.hint:
                lignes.append(f"  - *{finding.hint}*")
        lignes.append("")

    return "\n".join(lignes).rstrip() + "\n"


def render_json(url: str, results: Sequence[CheckResult], score: int) -> str:
    """Construit le rapport en JSON, pour intégration dans une chaîne d'outils."""
    donnees = {
        "url": url,
        "score": score,
        "grade": grade(score),
        "checks": [
            {
                "name": result.name,
                "score": result.score,
                "max_score": result.max_score,
                "findings": [
                    {"level": f.level, "message": f.message, "hint": f.hint}
                    for f in result.findings
                ],
            }
            for result in results
        ],
    }
    return json.dumps(donnees, ensure_ascii=False, indent=2) + "\n"


def render_terminal(
    url: str, results: Sequence[CheckResult], score: int, console: Console | None = None
) -> None:
    """Affiche le rapport dans le terminal."""
    console = console or Console()
    console.print(f"\n[bold]geo-audit[/bold] — {url}")
    console.print(f"Score global : [bold]{score}/100[/bold] — {grade(score)}\n")

    table = Table(show_header=True, header_style="bold")
    table.add_column("Module")
    table.add_column("Score", justify="right")
    for result in results:
        table.add_row(result.name, f"{result.score}/{result.max_score}")
    console.print(table)

    for result in results:
        console.print(f"\n[bold]{result.name}[/bold]")
        for finding in result.findings:
            couleur = COLORS[finding.level]
            console.print(f"  [{couleur}]{SYMBOLS[finding.level]}[/{couleur}] {finding.message}")
            if finding.hint:
                console.print(f"     [dim]{finding.hint}[/dim]")
