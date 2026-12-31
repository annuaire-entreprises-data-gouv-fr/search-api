import pytest

from app.controller.search_params_model import SearchParams
from app.exceptions.exceptions import InvalidParamError
from app.service.format_search_results import build_unite_legale_base
from app.service.formatters.etablissements import format_siege
from app.service.search_type import SearchType


def _build_params(**kwargs):
    return SearchParams(search_type=SearchType.TEXT, **kwargs)


def test_accepts_one_code_of_each_nomenclature():
    # 28.2A only exists in the NAF 1993 and 28.2C in the NAF 2003
    codes = ["01.12Y", "01.12Z", "28.2C", "28.2A", "64.11"]
    params = _build_params(activite_principale_unite_legale=",".join(codes))
    assert params.activite_principale_unite_legale == codes


@pytest.mark.parametrize("code", ["01.12X", "00.00Z"])
def test_rejects_unknown_or_unassigned_code(code):
    with pytest.raises(InvalidParamError):
        _build_params(activite_principale_unite_legale=code)


def test_nomenclature_is_converted_to_index_case():
    params = _build_params(
        nomenclature_activite_principale_unite_legale="nafrev2,NAF2025"
    )
    assert params.nomenclature_activite_principale_unite_legale == [
        "NAFRev2",
        "NAF2025",
    ]


def test_rejects_unknown_nomenclature():
    with pytest.raises(InvalidParamError):
        _build_params(nomenclature_activite_principale_unite_legale="NAF2008")


def test_response_exposes_nomenclature():
    unite_legale = build_unite_legale_base(
        {
            "siren": "000000000",
            "nomenclature_activite_principale_unite_legale": "NAFRev2",
        }
    )
    siege = format_siege({"nomenclature_activite_principale": "NAFRev2"})
    assert unite_legale.nomenclature_activite_principale == "NAFRev2"
    assert siege.nomenclature_activite_principale == "NAFRev2"
