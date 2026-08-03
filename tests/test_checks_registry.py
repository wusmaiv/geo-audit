import pytest

from geo_audit import checks


def test_cinq_modules_enregistres():
    assert len(checks.CHECKS) == 5


def test_le_bareme_total_vaut_cent():
    assert sum(module.MAX_SCORE for module in checks.CHECKS) == 100


def test_chaque_module_expose_le_contrat():
    for module in checks.CHECKS:
        assert isinstance(module.NAME, str)
        assert isinstance(module.MAX_SCORE, int)
        assert callable(module.run)


def test_select_sans_argument_retourne_tout():
    assert checks.select(None) == checks.CHECKS


def test_select_filtre_et_conserve_l_ordre():
    selection = checks.select("rendering,crawlers")
    assert [module.NAME for module in selection] == ["crawlers", "rendering"]


def test_select_module_inconnu_leve_une_erreur():
    with pytest.raises(checks.UnknownCheckError, match="inexistant"):
        checks.select("inexistant")
