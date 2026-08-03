from geo_audit.checks import crawlers
from geo_audit.models import PageData


def _page(robots: str | None) -> PageData:
    return PageData(url="https://exemple.fr/", status_code=200, html="", robots_txt=robots)


def test_parse_groups_regroupe_les_agents_consecutifs():
    robots = "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /prive\n"
    groups = crawlers.parse_groups(robots)
    assert groups["gptbot"] == [("disallow", "/prive")]
    assert groups["claudebot"] == [("disallow", "/prive")]


def test_parse_groups_ignore_les_commentaires():
    robots = "# commentaire\nUser-agent: GPTBot  # inline\nAllow: /\n"
    assert crawlers.parse_groups(robots)["gptbot"] == [("allow", "/")]


def test_parse_groups_separe_deux_groupes():
    robots = "User-agent: GPTBot\nDisallow: /a\n\nUser-agent: CCBot\nDisallow: /b\n"
    groups = crawlers.parse_groups(robots)
    assert groups["gptbot"] == [("disallow", "/a")]
    assert groups["ccbot"] == [("disallow", "/b")]


def test_agent_status_autorise_par_son_propre_groupe():
    groups = crawlers.parse_groups("User-agent: GPTBot\nAllow: /\n")
    status = crawlers.agent_status(groups, "GPTBot")
    assert (status.status, status.via) == ("allowed", "own")


def test_agent_status_bloque_par_son_propre_groupe():
    groups = crawlers.parse_groups("User-agent: GPTBot\nDisallow: /\n")
    assert crawlers.agent_status(groups, "GPTBot").status == "blocked"


def test_agent_status_bloque_par_le_joker():
    groups = crawlers.parse_groups("User-agent: *\nDisallow: /\n")
    status = crawlers.agent_status(groups, "GPTBot")
    assert (status.status, status.via) == ("blocked", "wildcard")


def test_agent_status_non_mentionne():
    groups = crawlers.parse_groups("User-agent: *\nDisallow: /admin\n")
    status = crawlers.agent_status(groups, "GPTBot")
    assert (status.status, status.via) == ("unlisted", None)


def test_allow_racine_prime_sur_disallow_racine():
    groups = crawlers.parse_groups("User-agent: GPTBot\nDisallow: /\nAllow: /\n")
    assert crawlers.agent_status(groups, "GPTBot").status == "allowed"


def test_sans_robots_txt_score_median_et_avertissement():
    result = crawlers.run(_page(None))
    assert result.score == 10
    assert [f.level for f in result.findings] == ["warn"]


def test_aucun_agent_mentionne_score_plancher():
    result = crawlers.run(_page("User-agent: *\nDisallow: /admin\n"))
    assert result.score == 10


def test_tous_les_agents_mentionnes_score_maximum():
    lignes = "".join(f"User-agent: {agent}\nAllow: /\n\n" for agent in crawlers.AI_AGENTS)
    result = crawlers.run(_page(lignes))
    assert result.score == crawlers.MAX_SCORE


def test_blocage_total_score_nul():
    result = crawlers.run(_page("User-agent: *\nDisallow: /\n"))
    assert result.score == 0
    assert any(f.level == "fail" for f in result.findings)


def test_le_nom_et_le_bareme_sont_exposes():
    assert crawlers.NAME == "crawlers"
    assert crawlers.MAX_SCORE == 20
