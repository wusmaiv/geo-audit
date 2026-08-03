from geo_audit.models import CheckResult
from geo_audit.scoring import PASS_THRESHOLD, grade, total_score


def test_score_total_sur_cent():
    results = [CheckResult(f"c{i}", 20, 20) for i in range(5)]
    assert total_score(results) == 100


def test_score_partiel_est_ramene_sur_cent():
    # Deux modules seulement, 30 sur 40 possibles.
    results = [CheckResult("a", 20, 20), CheckResult("b", 10, 20)]
    assert total_score(results) == 75


def test_score_sans_resultat():
    assert total_score([]) == 0


def test_grades():
    assert grade(90) == "excellent"
    assert grade(75) == "bon"
    assert grade(55) == "à améliorer"
    assert grade(20) == "critique"


def test_seuil_de_reussite():
    assert PASS_THRESHOLD == 70
