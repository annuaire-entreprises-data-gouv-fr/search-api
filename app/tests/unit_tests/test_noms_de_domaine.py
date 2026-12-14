from app.models.unite_legale import UniteLegaleResponse
from app.service.format_search_results import apply_visibility_rules
from app.service.formatters.non_diffusible import NON_DIFFUSIBLE_MASK
from app.service.formatters.protege import PROTEGE_MASK

NOMS_DE_DOMAINE = ["example.com", "example.org"]

DIFFUSIBLE = {"statut_diffusion_unite_legale": "O"}
NON_DIFFUSIBLE = {"statut_diffusion_unite_legale": "P"}
PM = {"est_personne_morale_insee": True}
PP = {"est_personne_morale_insee": False}
PROTEGE = {"est_protege": True}
PROTEGE_LEGACY = {"est_protege_legacy": True}


def noms_de_domaine_after_masking(raw_ul, noms_de_domaine=NOMS_DE_DOMAINE):
    formatted_ul = UniteLegaleResponse(
        siren="000000000", noms_de_domaine=noms_de_domaine
    )
    return apply_visibility_rules(formatted_ul, raw_ul)["noms_de_domaine"]


def test_noms_de_domaine_of_diffusible_pp_are_unchanged():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PP) == NOMS_DE_DOMAINE


def test_noms_de_domaine_of_diffusible_pm_are_unchanged():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PM) == NOMS_DE_DOMAINE


def test_noms_de_domaine_of_non_diffusible_pp_are_masked():
    assert noms_de_domaine_after_masking(NON_DIFFUSIBLE | PP) == [NON_DIFFUSIBLE_MASK]


def test_empty_noms_de_domaine_of_non_diffusible_pp_are_masked():
    assert noms_de_domaine_after_masking(NON_DIFFUSIBLE | PP, []) == [
        NON_DIFFUSIBLE_MASK
    ]


def test_null_noms_de_domaine_of_non_diffusible_pp_are_masked():
    assert noms_de_domaine_after_masking(NON_DIFFUSIBLE | PP, None) == [
        NON_DIFFUSIBLE_MASK
    ]


def test_noms_de_domaine_of_non_diffusible_pm_stay_visible():
    assert noms_de_domaine_after_masking(NON_DIFFUSIBLE | PM) == NOMS_DE_DOMAINE


def test_noms_de_domaine_of_protege_pp_are_masked():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PP | PROTEGE) == [PROTEGE_MASK]


def test_empty_noms_de_domaine_of_protege_pp_are_masked():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PP | PROTEGE, []) == [
        PROTEGE_MASK
    ]


def test_noms_de_domaine_of_protege_pm_stay_visible():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PM | PROTEGE) == NOMS_DE_DOMAINE


def test_noms_de_domaine_of_protege_legacy_pp_are_masked():
    assert noms_de_domaine_after_masking(DIFFUSIBLE | PP | PROTEGE_LEGACY) == [
        PROTEGE_MASK
    ]


def test_noms_de_domaine_of_protege_legacy_pm_stay_visible():
    assert (
        noms_de_domaine_after_masking(DIFFUSIBLE | PM | PROTEGE_LEGACY)
        == NOMS_DE_DOMAINE
    )


def test_noms_de_domaine_of_non_diffusible_protege_pm_stay_visible():
    assert (
        noms_de_domaine_after_masking(NON_DIFFUSIBLE | PM | PROTEGE) == NOMS_DE_DOMAINE
    )


def test_noms_de_domaine_of_non_diffusible_protege_pp_show_non_diffusible_mask():
    assert noms_de_domaine_after_masking(NON_DIFFUSIBLE | PP | PROTEGE) == [
        NON_DIFFUSIBLE_MASK
    ]
