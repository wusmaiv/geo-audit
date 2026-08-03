"""Accès des robots des moteurs génératifs, d'après robots.txt.

Bloquer un robot IA n'est pas une faute en soi : c'est un arbitrage entre
visibilité et protection du contenu. Ce module valorise donc la décision
explicite plutôt que l'ouverture, et ne sanctionne que le blocage total.
"""

from dataclasses import dataclass
from typing import Literal

from geo_audit.models import CheckResult, Finding, PageData

NAME = "crawlers"
MAX_SCORE = 20

AI_AGENTS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-User",
    "Claude-SearchBot",
    "PerplexityBot",
    "Perplexity-User",
    "Google-Extended",
    "CCBot",
    "Applebot-Extended",
    "meta-externalagent",
    "Bytespider",
)

Status = Literal["allowed", "blocked", "unlisted"]


@dataclass(frozen=True)
class AgentStatus:
    """Décision applicable à un robot, et groupe de robots.txt qui l'a produite."""

    agent: str
    status: Status
    via: Literal["own", "wildcard"] | None


def parse_groups(robots_txt: str) -> dict[str, list[tuple[str, str]]]:
    """Associe chaque agent, en minuscules, à ses directives allow/disallow.

    Des lignes User-agent consécutives partagent le même groupe de règles. Une
    ligne User-agent qui suit une règle ouvre un nouveau groupe.
    """
    groups: dict[str, list[tuple[str, str]]] = {}
    current: list[str] = []
    expecting_agents = True

    for raw_line in robots_txt.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field = field.strip().lower()
        value = value.strip()

        if field == "user-agent":
            if not expecting_agents:
                current = []
                expecting_agents = True
            current.append(value.lower())
            groups.setdefault(value.lower(), [])
        elif field in ("allow", "disallow") and current:
            expecting_agents = False
            for agent in current:
                groups[agent].append((field, value))

    return groups


def _blocks_root(rules: list[tuple[str, str]]) -> bool:
    """Le groupe interdit-il la racine du site ? Allow explicite prime."""
    if any(field == "allow" and value == "/" for field, value in rules):
        return False
    return any(field == "disallow" and value == "/" for field, value in rules)


def agent_status(groups: dict[str, list[tuple[str, str]]], agent: str) -> AgentStatus:
    """Détermine le sort réservé à un robot pour la racine du site."""
    key = agent.lower()
    if key in groups:
        blocked = _blocks_root(groups[key])
        return AgentStatus(agent, "blocked" if blocked else "allowed", "own")
    if "*" in groups and _blocks_root(groups["*"]):
        return AgentStatus(agent, "blocked", "wildcard")
    return AgentStatus(agent, "unlisted", None)


def run(page: PageData) -> CheckResult:
    """Note l'accessibilité du site aux robots des moteurs génératifs."""
    if page.robots_txt is None:
        return CheckResult(
            name=NAME,
            score=10,
            max_score=MAX_SCORE,
            findings=(
                Finding(
                    level="warn",
                    message="Aucun robots.txt accessible : tous les robots sont autorisés "
                    "par défaut, mais aucune décision n'est exprimée.",
                    hint="Publier un robots.txt qui nomme explicitement les robots IA.",
                ),
            ),
        )

    groups = parse_groups(page.robots_txt)
    statuses = [agent_status(groups, agent) for agent in AI_AGENTS]

    allowed = [s.agent for s in statuses if s.status == "allowed"]
    blocked = [s.agent for s in statuses if s.status == "blocked"]
    unlisted = [s.agent for s in statuses if s.status == "unlisted"]
    explicit = sum(1 for s in statuses if s.via == "own")

    findings: list[Finding] = []
    if allowed:
        findings.append(Finding("ok", f"Robots explicitement autorisés : {', '.join(allowed)}."))
    if blocked:
        findings.append(
            Finding(
                "warn",
                f"Robots bloqués : {', '.join(blocked)}.",
                "Vérifier que ce blocage est un choix assumé et non un héritage.",
            )
        )
    if unlisted:
        findings.append(
            Finding(
                "warn",
                f"Robots non mentionnés dans robots.txt : {', '.join(unlisted)}.",
                "Les nommer explicitement pour rendre la décision lisible et durable.",
            )
        )

    if len(blocked) == len(AI_AGENTS):
        findings.append(
            Finding(
                "fail",
                "Tous les robots des moteurs génératifs sont bloqués : le site ne peut "
                "être ni lu ni cité par ces moteurs.",
                "Autoriser au moins les robots d'indexation pour rester citable.",
            )
        )
        return CheckResult(NAME, 0, MAX_SCORE, tuple(findings))

    score = 10 + (10 * explicit) // len(AI_AGENTS)
    return CheckResult(NAME, score, MAX_SCORE, tuple(findings))
