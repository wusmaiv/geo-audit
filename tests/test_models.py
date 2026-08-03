from geo_audit.models import CheckResult, Finding, PageData


def test_finding_hint_est_optionnel():
    finding = Finding(level="ok", message="Tout va bien")
    assert finding.hint is None


def test_check_result_sans_findings():
    result = CheckResult(name="demo", score=12, max_score=20)
    assert result.findings == ()


def test_page_data_valeurs_par_defaut():
    page = PageData(url="https://exemple.fr/", status_code=200, html="<html></html>")
    assert page.headers == {}
    assert page.robots_txt is None
    assert page.llms_txt is None
    assert page.llms_full_txt_found is False
    assert page.llms_txt_link_status == {}
