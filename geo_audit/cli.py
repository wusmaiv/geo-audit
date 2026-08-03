"""Point d'entrée en ligne de commande.

Aucune trace d'exception ne doit atteindre l'utilisateur : les erreurs
attendues deviennent un message sur la sortie d'erreur et le code 2.
"""

import argparse
import sys
from pathlib import Path

import httpx

from geo_audit import checks, report
from geo_audit.fetch import DEFAULT_TIMEOUT, DEFAULT_USER_AGENT, FetchError, fetch_page
from geo_audit.scoring import PASS_THRESHOLD, total_score

EXIT_OK = 0
EXIT_SCORE_INSUFFISANT = 1
EXIT_ERREUR = 2


def build_parser() -> argparse.ArgumentParser:
    """Construit l'analyseur d'arguments."""
    parser = argparse.ArgumentParser(
        prog="geo-audit",
        description="Audite la visibilité d'une page auprès des moteurs de recherche génératifs.",
    )
    parser.add_argument("url", help="URL de la page à analyser")
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "terminal"),
        default="terminal",
        help="format du rapport (défaut : terminal)",
    )
    parser.add_argument("--output", help="écrit le rapport dans un fichier plutôt que sur stdout")
    parser.add_argument(
        "--only",
        help=f"n'exécute que ces modules, séparés par des virgules : {', '.join(checks.NAMES)}",
    )
    parser.add_argument(
        "--timeout", type=float, default=DEFAULT_TIMEOUT, help="délai réseau en secondes"
    )
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT, help="User-Agent des requêtes")
    return parser


def main(argv: list[str] | None = None, *, client: httpx.Client | None = None) -> int:
    """Exécute l'audit et retourne le code de sortie du programme."""
    args = build_parser().parse_args(argv)

    try:
        modules = checks.select(args.only)
    except checks.UnknownCheckError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return EXIT_ERREUR

    client_fourni = client is not None
    client = client or httpx.Client(follow_redirects=True)
    try:
        page = fetch_page(args.url, client=client, timeout=args.timeout, user_agent=args.user_agent)
    except FetchError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return EXIT_ERREUR
    finally:
        if not client_fourni:
            client.close()

    results = [module.run(page) for module in modules]
    score = total_score(results)

    if args.format == "terminal" and not args.output:
        report.render_terminal(page.url, results, score)
    else:
        rendu = (
            report.render_json(page.url, results, score)
            if args.format == "json"
            else report.render_markdown(page.url, results, score)
        )
        if args.output:
            Path(args.output).write_text(rendu, encoding="utf-8")
        else:
            print(rendu, end="")

    return EXIT_OK if score >= PASS_THRESHOLD else EXIT_SCORE_INSUFFISANT


def run() -> None:
    """Point d'entrée déclaré dans pyproject.toml."""
    sys.exit(main())
