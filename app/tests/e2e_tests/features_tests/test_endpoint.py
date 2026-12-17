import re

import pytest

min_total_results = 10
min_total_results_filters = 1000


def test_fetch_company(api_response_tester):
    """
    test if searching for `la poste` returns the right siren as the first search result.
    """
    path = "search?q=la poste"
    api_response_tester.test_field_value(path, 0, "siren", "356000000")
    api_response_tester.test_number_of_results(path, min_total_results)


def test_personne_filter(api_response_tester):
    """
    test if using `personne` filters returns the right siren (ganymede)
    """
    path = (
        "search?nom_personne=jouppe&prenoms_personne=xavier erwan"
        "&date_naissance_personne_min=1970-01-01"
        "&date_naissance_personne_max"
        "=2000-01-01"
    )
    api_response_tester.test_field_value(path, 0, "siren", "880878145")
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, 1)


def test_error_query(api_response_tester):
    """
    test if giving wrong query parameters returns an error.
    """
    path = "search?qs=ganymede"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer au moins un paramètre de recherche."
    )


def test_accept_three_characters(api_response_tester):
    """
    test if API returns results for a three character query.
    """
    path = "search?q=abc"
    api_response_tester.assert_api_response_code_200(path)


def test_format_date_naissance(api_response_tester):
    """
    test if using the wrong date of birth returns an error.
    """
    path = "search?date_naissance_personne_min=13/09/2001"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer une date sous le format : aaaa-mm. Exemple : '1990-01'"
    )


def test_query_too_short(api_response_tester):
    """
    test if API returns an error for a two character query
    """
    path = "search?q=ab"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "3 caractères minimum pour les termes de la requête "
        "(ou utilisez au moins un filtre)"
    )


def test_short_query_with_filter(api_response_tester):
    """
    test if using a filter with a two character query returns results.
    """
    path = "search?q=ab&code_postal=75015"
    api_response_tester.assert_api_response_code_200(path)


def test_terms_empty_only(api_response_tester):
    """
    test if searching using empty search parameters returns an error.
    """
    path = "search?q="
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "3 caractères minimum pour les termes de la requête "
        "(ou utilisez au moins un filtre)"
    )


def test_bool_filters(api_response_tester):
    """
    test if using "est_rge" and "convention_collective_renseignee" filters returns only
    établissements` with `rge` and `convention collective` ids.
    """
    path = "search?convention_collective_renseignee=true&est_rge=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, 1)
    api_response_tester.test_field_value(path, 0, "complements.est_rge", True)


def test_near_point(api_response_tester):
    """
    test near point endpoint
    """
    LATITUDE_LOWER_BOUND = -90
    LATITUDE_UPPER_BOUND = 90
    LONGITUDE_LOWER_BOUND = -180
    LONGITUDE_UPPER_BOUND = 180
    MIN_RADIUS = 0.001
    MAX_RADIUS = 50
    DEFAULT_RADIUS = 5

    # Test with a valid radius
    valid_path = f"near_point?lat=48&long=2&radius={DEFAULT_RADIUS}"
    api_response_tester.assert_api_response_code_200(valid_path)
    valid_response = api_response_tester.get_api_response(valid_path)
    response_json = valid_response.json()

    assert response_json["total_results"] > 1
    matching_etablissement = response_json["results"][0]["matching_etablissements"][0]
    assert (
        LATITUDE_LOWER_BOUND
        <= float(matching_etablissement["latitude"])
        <= LATITUDE_UPPER_BOUND
    )
    assert (
        LONGITUDE_LOWER_BOUND
        <= float(matching_etablissement["longitude"])
        <= LONGITUDE_UPPER_BOUND
    )

    # Test with an invalid radius
    invalid_path = "near_point?lat=48&long=2&radius=0"
    api_response_tester.assert_api_response_code_400(invalid_path)
    invalid_response = api_response_tester.get_api_response(invalid_path)
    error_message = invalid_response.json()["erreur"]

    expected_error_message = (
        f"Veuillez indiquer un paramètre `radius` entre `{MIN_RADIUS}` et "
        f"`{MAX_RADIUS}`, par défaut `{DEFAULT_RADIUS}`."
    )
    assert error_message == expected_error_message


def test_categorie_entreprise_list(api_response_tester):
    """
    test categorie_entreprise filter
    """
    path = "search?categorie_entreprise=GE,PME"
    api_response_tester.assert_api_response_code_200(path)


def test_banned_param(api_response_tester):
    """
    test if banned param returns a 400 status code.
    """
    path = "search?localisation=45000"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer au moins un paramètre de recherche."
    )


def test_siren_search(api_response_tester):
    """
    test if valid `siren` search returns results
    """
    path = "search?q=130025265"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "130025265")


def test_siret_search(api_response_tester):
    """
    test if valid `siret` search returns results
    """
    path = "search?q=88087814500015"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "880878145")
    assert response.json()["total_results"] == 1
    assert (
        response.json()["results"][0]["matching_etablissements"][0]["siret"]
        == "88087814500015"
    )


def test_page_number(api_response_tester):
    """
    test if giving a page number higher than 1000 returns a value error
    """
    path = "search?q=ganymede&page=10001"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"] == "Veuillez indiquer un paramètre `page` entre `1` "
        "et `1000`, par défaut `1`."
    )


def test_min_per_page(api_response_tester):
    """
    test if giving a per_page smaller than 0, return a value error
    """
    path = "search?q=ganymede&per_page=0"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"] == "Veuillez indiquer un paramètre `per_page` "
        "entre `1` et `25`, par défaut `10`."
    )


def test_est_administration(api_response_tester):
    """
    test if `est_administration`  filter returns results with and without text search.
    """
    path = "search?est_administration=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )
    path = "search?est_administration=true&q=ministere"
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )


def test_est_societe_a_mission(api_response_tester):
    """
    test est_societe_mission
    """
    path = "search?est_societe_mission=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, 500)
    api_response_tester.test_field_value(
        path, 0, "complements.est_societe_mission", True
    )


def test_commune_filter(api_response_tester):
    path = "search?code_commune=35235"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "matching_etablissements.0.commune", "35235"
    )


def test_activite_principale_filter(api_response_tester):
    path = "search?activite_principale=01.12Z"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "activite_principale", "01.12Z")
    api_response_tester.test_field_value(path, 0, "activite_principale_naf25", "01.12Y")


def test_categorie_entreprise(api_response_tester):
    path = "search?categorie_entreprise=PME"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "categorie_entreprise", "PME")


def test_code_collectivite_territoriale(api_response_tester):
    path = "search?code_collectivite_territoriale=75C"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.collectivite_territoriale.code", "75C"
    )


def test_convention_collective_renseignee(api_response_tester):
    path = "search?convention_collective_renseignee=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.convention_collective_renseignee", True
    )
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?convention_collective_renseignee=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_departement(api_response_tester):
    path = "search?departement=10"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    commune = response.json()["results"][0]["matching_etablissements"][0]["commune"]
    assert re.match(r"^10\w{3}$", commune) is not None


def test_egapro_renseignee(api_response_tester):
    path = "search?egapro_renseignee=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.egapro_renseignee", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?egapro_renseignee=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_achats_responsables(api_response_tester):
    path = "search?est_achats_responsables=true"
    api_response_tester.test_field_value(
        path, 0, "complements.est_achats_responsables", True
    )
    api_response_tester.test_number_of_results(path, 100)

    path = "search?est_achats_responsables=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)

    # Michelin
    path = "search?q=855200507"
    api_response_tester.test_field_value(
        path, 0, "complements.est_achats_responsables", True
    )


def test_alim_confiance(api_response_tester):
    path = "search?est_alim_confiance=true"
    api_response_tester.test_field_value(
        path, 0, "complements.est_alim_confiance", True
    )
    api_response_tester.test_number_of_results(path, min_total_results_filters)

    path = "search?est_alim_confiance=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)

    path = "search?q=343262622"  # LIDL
    api_response_tester.test_field_value(
        path, 0, "complements.est_alim_confiance", True
    )


def test_est_association(api_response_tester):
    path = "search?est_association=True"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    id_asso = response.json()["results"][0]["complements"]["identifiant_association"]
    assert id_asso is not None


def test_est_collectivite_territoriale(api_response_tester):
    path = "search?est_collectivite_territoriale=true"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    coll_terr = response.json()["results"][0]["complements"][
        "collectivite_territoriale"
    ]
    assert coll_terr is not None


def test_est_bio(api_response_tester):
    path = "search?est_bio=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_bio", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_bio=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_est_entrepreneur_individuel(api_response_tester):
    path = "search?est_entrepreneur_individuel=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.est_entrepreneur_individuel", True
    )
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_entrepreneur_individuel=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_est_entrepreneur_spectacle(api_response_tester):
    path = "search?est_entrepreneur_spectacle=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.est_entrepreneur_spectacle", True
    )
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_entrepreneur_spectacle=false"
    api_response_tester.test_field_value(
        path, 0, "complements.est_entrepreneur_spectacle", False
    )
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_est_rge(api_response_tester):
    path = "search?est_rge=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_rge", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_rge=false"
    api_response_tester.test_field_value(path, 0, "complements.est_rge", False)
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_est_ess(api_response_tester):
    path = "search?est_ess=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_ess", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_ess=false"
    api_response_tester.test_field_value(path, 0, "complements.est_ess", False)
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_est_organisme_formation(api_response_tester):
    path = "search?est_organisme_formation=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.est_organisme_formation", True
    )
    path = "search?est_organisme_formation=true&est_qualiopi=true"
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_organisme_formation=true&est_qualiopi=false"
    api_response_tester.test_number_of_results(path, 100)
    path = "search?est_organisme_formation=false&est_qualiopi=true"
    api_response_tester.test_max_number_of_results(path, 0)
    path = "search?q=196716856"
    api_response_tester.test_field_value(path, 0, "complements.est_qualiopi", True)
    path = "search?q=775701477"
    api_response_tester.test_field_value(path, 0, "complements.est_qualiopi", False)
    api_response_tester.test_field_value(
        path, 0, "complements.est_organisme_formation", True
    )


def test_est_qualiopi(api_response_tester):
    path = "search?est_qualiopi=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_qualiopi", True)


def test_est_uai(api_response_tester):
    path = "search?est_uai=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_uai", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)
    path = "search?est_uai=false"
    api_response_tester.test_field_value(path, 0, "complements.est_uai", False)
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_etat_administratif(api_response_tester):
    path = "search?etat_administratif=C"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "etat_administratif", "C")


def test_id_convention_collective(api_response_tester):
    path = "search?id_convention_collective=1090"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    liste_idcc = response.json()["results"][0]["matching_etablissements"][0][
        "liste_idcc"
    ]
    assert "1090" in liste_idcc


def test_est_finess(api_response_tester):
    path = "search?est_finess=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_finess", True)
    api_response_tester.test_number_of_results(path, min_total_results_filters)

    # Verify all matching_etablissements have liste_finess populated (not null)
    response = api_response_tester.get_api_response(path)
    results = response.json()["results"]
    is_matching_etablissements_populated = False
    for result in results:
        if result["matching_etablissements"] != []:
            is_matching_etablissements_populated = True
        for etab in result["matching_etablissements"]:
            assert len(etab["liste_finess"]) > 0, (
                "liste_finess should not be empty when filtering by est_finess=true"
            )
    assert is_matching_etablissements_populated is True, (
        "matching_etablissements should be populated "
        "when est_finess=True and an établissement has a liste_finess populated"
    )

    path = "search?est_finess=false"
    api_response_tester.test_field_value(path, 0, "complements.est_finess", False)
    api_response_tester.test_number_of_results(path, min_total_results_filters)


def test_id_finess(api_response_tester):
    # Finess Géographique
    path = "search?id_finess=010003853"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert (
        "010003853"
        in response.json()["results"][0]["matching_etablissements"][0]["liste_finess"]
    )


def test_est_finess_matching_id_finess(api_response_tester):
    # Siren with a Finess Géographique
    path = "search?id_finess=940008048&est_finess=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "490414091")


def test_id_rge(api_response_tester):
    path = "search?id_rge=8611M10D109"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    liste_rge = response.json()["results"][0]["matching_etablissements"][0]["liste_rge"]
    assert "8611M10D109" in liste_rge


def test_id_uai(api_response_tester):
    path = "search?id_uai=0022004T"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    liste_uai = response.json()["results"][0]["matching_etablissements"][0]["liste_uai"]
    assert "0022004T" in liste_uai


def test_nature_juridique(api_response_tester):
    path = "search?nature_juridique=7344"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "nature_juridique", "7344")


def test_section_activite_principale(api_response_tester):
    path = "search?section_activite_principale=A"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "section_activite_principale", "A")


def test_tranche_effectif_salarie(api_response_tester):
    path = "search?tranche_effectif_salarie=01"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "tranche_effectif_salarie", "01")


def test_date_naiss_interval(api_response_tester):
    path = (
        "search?date_naissance_personne_min="
        "1990-01-01&date_naissance_personne_max=1989-01-01"
    )
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer une date minimale inférieure à la date maximale."
    )


def test_type_personne(api_response_tester):
    path = "search?type_personne=elu&nom_personne=xavier"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    elus = response.json()["results"][0]["complements"]["collectivite_territoriale"][
        "elus"
    ]
    assert elus is not None


def test_selected_fields(api_response_tester):
    path = (
        "search?q=ganymede&minimal=True&include=siege,dirigeants,score"
        "&include_admin=etablissements"
    )
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    etablissements = response.json()["results"][0]["etablissements"]
    assert etablissements
    assert "siege" in response.json()["results"][0]
    assert "dirigeants" in response.json()["results"][0]
    assert "score" in response.json()["results"][0]
    assert "complements" not in response.json()["results"][0]


def test_minimal_response(api_response_tester):
    path = "search?q=ganymede&minimal=True"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert "siege" not in response.json()["results"][0]
    assert "dirigeants" not in response.json()["results"][0]
    assert "score" not in response.json()["results"][0]
    assert "complements" not in response.json()["results"][0]
    assert "matching_etablissements" not in response.json()["results"][0]


def test_minimal_fail(api_response_tester):
    path = "search?q=ganymede&include=siege"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer si vous souhaitez une réponse minimale avec le filtre "
        "`minimal=True`` avant de préciser les champs à inclure."
    )


def test_region_filter(api_response_tester):
    path = "search?region=76"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    region_etablissement = response.json()["results"][0]["matching_etablissements"][0][
        "region"
    ]
    assert region_etablissement == "76"


def test_non_diffusibilite(api_response_tester):
    path = "search?q=300210820&include_admin=etablissements"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["results"][0]["nom_complet"] == "[NON-DIFFUSIBLE]"
    assert response.json()["results"][0]["siege"]["code_postal"] == "[NON-DIFFUSIBLE]"
    for etablissement in response.json()["results"][0]["etablissements"]:
        assert etablissement["code_postal"] == "[NON-DIFFUSIBLE]"
    for dirigeant in response.json()["results"][0]["dirigeants"]:
        assert dirigeant["prenoms"] == "[NON-DIFFUSIBLE]"
        assert dirigeant["nom"] == "[NON-DIFFUSIBLE]"


def test_near_point_nan_values(api_response_tester):
    """
    test near point endpoint with nan values
    """
    path = "near_point?lat=nan&long=nan"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == "Veuillez indiquer un paramètre `lat` flottant."


def test_near_point_without_lat(api_response_tester):
    """
    test near point endpoint without giving latitude
    """
    path = "near_point?long=67"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Les paramètres 'lat' et 'long' sont obligatoires pour une "
        "recherche géographique."
    )


def test_minimal_param_only(api_response_tester):
    """
    test if only minimal and include param are given
    """
    path = "search?minimal=true&include=siege"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer au moins un paramètre de recherche."
    )


def test_idcc_endpoint(api_response_tester):
    """
    test metadata conventions collectives endpoint
    """
    path = "idcc/metadata"
    api_response_tester.assert_api_response_code_200(path)
    path = "idcc/356000000"
    api_response_tester.assert_api_response_code_200(path)
    path = "idcc/12345678a"
    api_response_tester.assert_api_response_code_400(path)


def test_pagination_etablissements(api_response_tester):
    """
    test all_etablissements option
    """
    path = (
        "search?q=356000000&include_admin=etablissements"
        "&minimal=true&page_etablissements=1"
    )
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "356000000")
    path = (
        "search?q=356000000&include_admin=etablissements"
        "&minimal=true&page_etablissements=2"
    )
    api_response_tester.test_field_value(path, 0, "siren", "356000000")


def test_siren_rne_only(api_response_tester):
    path = "search?q=087120101"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "087120101")
    assert response.json()["total_results"] == 1
    assert response.json()["results"][0]["date_mise_a_jour_rne"] is not None
    assert response.json()["results"][0]["date_mise_a_jour_insee"] is None


def test_siren_insee_only(api_response_tester):
    path = "search?q=130025265"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    assert response.json()["results"][0]["date_mise_a_jour_insee"] is not None
    assert response.json()["results"][0]["date_mise_a_jour_rne"] is None


def test_siren_rne_and_insee(api_response_tester):
    path = "search?q=552081317"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    assert response.json()["results"][0]["date_mise_a_jour_rne"] is not None
    assert response.json()["results"][0]["date_mise_a_jour_insee"] is not None


@pytest.mark.parametrize(
    "siren, expected",
    [
        ("552032534", True),
        ("356000000", False),
        ("130025265", None),
    ],
)
def test_opposition_diffusion_commerciale(api_response_tester, siren, expected):
    path = f"search?q={siren}"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    result = response.json()["results"][0]
    assert result["siren"] == siren
    assert result["opposition_diffusion_commerciale"] is expected


def test_epci(api_response_tester):
    path = "search?epci=248100737"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    assert (
        response.json()["results"][0]["matching_etablissements"][0]["epci"]
        == "248100737"
    )


def test_siae_filter(api_response_tester):
    path = "search?est_siae=true"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, 1)
    api_response_tester.test_field_value(path, 0, "complements.est_siae", True)


def test_patrimoine_vivant(api_response_tester):
    path = "search?est_patrimoine_vivant=true"
    api_response_tester.test_field_value(
        path, 0, "complements.est_patrimoine_vivant", True
    )
    api_response_tester.test_number_of_results(path, 1000)

    path = "search?est_patrimoine_vivant=false"
    api_response_tester.test_number_of_results(path, min_total_results_filters)

    path = "search?q=397743634"
    api_response_tester.test_field_value(
        path, 0, "complements.est_patrimoine_vivant", True
    )


def test_immatriculation(api_response_tester):
    """
    Test immatriculation object.
    """
    # Test "EDF"
    path_edf = "search?q=electricite%20de%20france&include_admin=immatriculation"
    api_response_tester.assert_api_response_code_200(path_edf)

    immatriculation_data_edf = {
        "duree_personne_morale": 148,
        "date_immatriculation": "1955-06-17",
        "date_debut_activite": None,
        "capital_variable": False,
        "devise_capital": "EUR",
        "indicateur_associe_unique": False,
        "capital_social": 2084365041,
        # Sorted alphabetically
        "nature_entreprise": [
            "Agent commercial",
            "Commerciale",
            "Gestion de biens",
            "Libérale non réglementée",
            "Libérale réglementée",
        ],
        "date_cloture_exercice": "3112",
        "date_radiation": None,
        "date_fin_existence": "2103-11-19",
    }

    for field, expected_value in immatriculation_data_edf.items():
        api_response_tester.test_field_value(
            path_edf, 0, f"immatriculation.{field}", expected_value
        )

    # Test for "ganymede"
    path_gan = "search?q=880878145&include_admin=immatriculation"
    api_response_tester.assert_api_response_code_200(path_gan)

    immatriculation_data_gan = {
        "date_debut_activite": "2020-01-13",
        "date_immatriculation": "2020-01-23",
        "date_radiation": "2022-11-14",
        "duree_personne_morale": 99,
        # "date_fin_existence": "2119-01-22", # data not included in RNE API
        "nature_entreprise": ["Commerciale"],
        "date_cloture_exercice": "3112",
        "capital_social": 1000.0,
        "capital_variable": False,
        "devise_capital": "EUR",
        "indicateur_associe_unique": False,
    }

    for field, expected_value in immatriculation_data_gan.items():
        api_response_tester.test_field_value(
            path_gan, 0, f"immatriculation.{field}", expected_value
        )


def test_ul_sans_siege(api_response_tester):
    path = "search?q=006178073"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_number_of_results(path, 1)
    api_response_tester.test_field_value(path, 0, "siege", {})


def test_bilan_ges_renseigne(api_response_tester):
    path = "search?q=775618622"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "complements.bilan_ges_renseigne", True
    )


def test_search_type_validation(api_response_tester):
    """Test validation rules for different search types"""
    # Test GEO search requires lat/lon
    path = "near_point?radius=5"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Les paramètres 'lat' et 'long' sont obligatoires pour une "
        "recherche géographique."
    )

    # Test GEO search doesn't allow terms
    path = "near_point?lat=48.86&long=2.35&q=test"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Le paramètre 'terms' n'est pas autorisé pour une recherche géographique."
    )

    # Test TEXT search doesn't allow geo params
    path = "search?q=test&lat=48.86&long=2.35"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Les paramètres 'lat', 'long' ne sont autorisés "
        "que pour une recherche géographique."
    )


def test_invalid_ca_min_returns_400(api_response_tester):
    """Test that providing a non-integer ca_min returns a 400 error"""
    path = "search?ca_min=1234 GH"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Veuillez indiquer un paramètre `ca_min` entier."
    )


def test_favicon(api_response_tester):
    """
    Test that favicon.ico endpoint returns 204 No Content
    """
    path = "favicon.ico"
    api_response_tester.assert_api_response_code_204(path)


def test_nd_personne_physique(api_response_tester):
    path = "search?q=929693232&include_admin=etablissements"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL fields masked for PP
    assert ul["nom_complet"] == "[NON-DIFFUSIBLE]"
    assert ul.get("nom_raison_sociale") in (None, "[NON-DIFFUSIBLE]")
    assert ul.get("sigle") in (None, "[NON-DIFFUSIBLE]")

    # Siege denomination masked for PP
    siege = ul.get("siege", {})
    if "nom_commercial" in siege:
        assert siege["nom_commercial"] == "[NON-DIFFUSIBLE]"
    if siege.get("liste_enseignes"):
        assert all(v == "[NON-DIFFUSIBLE]" for v in siege["liste_enseignes"])


def test_nd_non_dote_pm(api_response_tester):
    path = "search?q=924852577&include_admin=etablissements"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL fields masked for non doté de personnalité morale (same as PP)
    assert ul["nom_complet"] == "[NON-DIFFUSIBLE]"
    assert ul.get("nom_raison_sociale") in (None, "[NON-DIFFUSIBLE]")
    assert ul.get("sigle") in (None, "[NON-DIFFUSIBLE]")

    # Siege denomination masked
    siege = ul.get("siege", {})
    if "nom_commercial" in siege:
        assert siege["nom_commercial"] == "[NON-DIFFUSIBLE]"
    if siege.get("liste_enseignes"):
        assert all(v == "[NON-DIFFUSIBLE]" for v in siege["liste_enseignes"])


def test_nd_pm_sans_nom_commercial(api_response_tester):
    path = "search?q=101327518&include_admin=etablissements"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL: only sigle masked for PM
    assert ul.get("sigle") in (None, "[NON-DIFFUSIBLE]")
    assert ul["nom_complet"] != "[NON-DIFFUSIBLE]"

    # Siege: if nom_commercial exists, it should NOT be masked
    siege = ul.get("siege", {})
    if "nom_commercial" in siege and siege["nom_commercial"] is not None:
        assert siege["nom_commercial"] != "[NON-DIFFUSIBLE]"

    # Other etablissements: denomination masked if present
    for etab_list_key in ("matching_etablissements", "etablissements"):
        for etab in ul.get(etab_list_key, []):
            if "nom_commercial" in etab:
                assert etab["nom_commercial"] != "[NON-DIFFUSIBLE]"


def test_nd_pm_avec_nom_commercial(api_response_tester):
    path = "search?q=414405977&include_admin=etablissements"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL: only sigle masked for PM
    assert ul.get("sigle") in (None, "[NON-DIFFUSIBLE]")
    assert ul["nom_complet"] != "[NON-DIFFUSIBLE]"

    # Siege: nom_commercial should NOT be masked if present
    siege = ul.get("siege", {})
    if "nom_commercial" in siege and siege["nom_commercial"] is not None:
        assert siege["nom_commercial"] != "[NON-DIFFUSIBLE]"

    # Other etablissements: denomination masked if present
    for etab_list_key in ("matching_etablissements", "etablissements"):
        for etab in ul.get(etab_list_key, []):
            if "nom_commercial" in etab:
                assert etab["nom_commercial"] != "[NON-DIFFUSIBLE]"


def test_nd_pm_avec_sigle(api_response_tester):
    path = "search?q=312963804&include_admin=etablissements"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL: sigle must be masked; nom_complet should not be masked
    assert ul.get("sigle") == "[NON-DIFFUSIBLE]"
    assert ul["nom_complet"] != "[NON-DIFFUSIBLE]"

    # Siege: denomination should not be masked for PM if present
    siege = ul.get("siege", {})
    if "nom_commercial" in siege and siege["nom_commercial"] is not None:
        assert siege["nom_commercial"] != "[NON-DIFFUSIBLE]"

    # Other etablissements: denomination masked if present
    for etab_list_key in ("matching_etablissements", "etablissements"):
        for etab in ul.get(etab_list_key, []):
            if "nom_commercial" in etab:
                assert etab["nom_commercial"] != "[NON-DIFFUSIBLE]"


def test_secondary_etab_nd_pm_avec_nom_commercial(api_response_tester):
    path = "search?q=94793126700027"
    response = api_response_tester.get_api_response(path)
    api_response_tester.assert_api_response_code_200(path)
    ul = response.json()["results"][0]

    # UL: sigle must be masked; nom_complet should not be masked
    assert ul.get("sigle") == "[NON-DIFFUSIBLE]"
    assert ul["nom_complet"] != "[NON-DIFFUSIBLE]"

    # Siege: denomination should not be masked for PM if present
    siege = ul.get("siege", {})
    if "nom_commercial" in siege and siege["nom_commercial"] is not None:
        assert siege["nom_commercial"] != "[NON-DIFFUSIBLE]"

    # Other etablissements: denomination masked if present
    for etab_list_key in ("matching_etablissements", "etablissements"):
        for etab in ul.get(etab_list_key, []):
            if "nom_commercial" in etab:
                assert etab["nom_commercial"] != "[NON-DIFFUSIBLE]"


def test_ul_diffusible_with_nd_etablissement(api_response_tester):
    path = "search?q=84098192200015"
    res = api_response_tester.get_api_response(path).json()["results"][0]

    found_nd = False

    for etab in res.get("matching_etablissements", []):
        if etab.get("statut_diffusion_etablissement") == "P":
            found_nd = True
            assert etab["code_postal"] == "[NON-DIFFUSIBLE]"
            assert etab["adresse"] == "[NON-DIFFUSIBLE]"

    assert found_nd, "Expected at least one ND établissement"


def test_dirigeant_pp_masking(api_response_tester):
    path = "search?q=300210820"
    res = api_response_tester.get_api_response(path).json()["results"][0]

    for dirigeant in res.get("dirigeants", []):
        if dirigeant.get("type_dirigeant") == "personne physique":
            assert dirigeant["nom"] == "[NON-DIFFUSIBLE]"
            assert dirigeant["prenoms"] == "[NON-DIFFUSIBLE]"


def test_dirigeants_pp_and_pm_expose_date_demission_as_null_or_iso_date(
    api_response_tester,
):
    path = "search?q=356000000"
    dirigeants = api_response_tester.get_api_response(path).json()["results"][0][
        "dirigeants"
    ]

    assert {d["type_dirigeant"] for d in dirigeants} == {
        "personne physique",
        "personne morale",
    }
    for dirigeant in dirigeants:
        date_demission = dirigeant["date_demission"]
        assert date_demission is None or re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", date_demission
        )


def test_a_aide_minimis(api_response_tester):
    path = "search?q=504879842"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.a_aide_minimis", True)


def test_a_aide_ademe(api_response_tester):
    path = "search?q=054392758"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.a_aide_ademe", True)


def test_est_avocat(api_response_tester):
    path = "search?q=488896952"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_avocat", True)
    path = "search?q=552032534"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "complements.est_avocat", False)


def test_bodacc(api_response_tester):
    # SIREN 552032534 : entreprise active sans radiation ni procédure collective
    path = "search?q=552032534&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation", None)
    api_response_tester.test_field_value(path, 0, "bodacc.procedure_collective", None)

    # SIREN 442750196 : entreprise PP EI, radiée au RCS le 1er juin 2024
    # Mais nouveau établissement avec date de début d'activité au 2016-09-15
    # Donc on considère la date de radiation comme obsolète et doit être masquée
    path = "search?q=442750196&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation", None)
    api_response_tester.test_field_value(path, 0, "bodacc.procedure_collective", None)

    # SIREN 448900399 : cas particulier dont les radiations sont masquées par précaution pour le moment
    path = "search?q=448900399&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation", None)
    api_response_tester.test_field_value(path, 0, "bodacc.procedure_collective", None)

    # SIREN 776326126 : entreprise PP non EI, nature juridique 2110, radiée RCS mais active SIRENE et RNE
    path = "search?q=776326126&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation.est_radie", True)
    api_response_tester.test_field_value(
        path, 0, "bodacc.radiation.id_annonce", "B200901761209"
    )
    api_response_tester.test_field_value(path, 0, "bodacc.radiation.date", "1993-03-19")
    api_response_tester.test_field_value(path, 0, "bodacc.procedure_collective", None)

    # SIREN : entreprise PM, donc sans date de radiation, radiée RCS mais active SIRENE et RNE
    path = "search?q=414787754&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation.est_radie", True)
    api_response_tester.test_field_value(
        path, 0, "bodacc.radiation.id_annonce", "B202000031704"
    )
    api_response_tester.test_field_value(path, 0, "bodacc.radiation.date", None)
    api_response_tester.test_field_value(path, 0, "bodacc.procedure_collective", None)

    # SIREN 909324055 : entreprise en procédure collective
    path = "search?q=480526862&include_admin=bodacc"
    api_response_tester.assert_api_response_code_200(path)

    api_response_tester.test_field_value(path, 0, "bodacc.radiation", None)
    api_response_tester.test_field_not_none(path, 0, "bodacc.procedure_collective.date")
    api_response_tester.test_field_not_none(
        path, 0, "bodacc.procedure_collective.id_annonce"
    )
    api_response_tester.test_field_not_none(
        path, 0, "bodacc.procedure_collective.statut"
    )


def test_tva(api_response_tester):
    path = "search?q=240800920&minimal=true&include=tva"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    results = response.json()["results"]
    for result in results:
        assert len(result["tva"]) > 1, "tva should not be empty."


def test_acces_espace_agent(api_response_tester):
    # Ademe exception pour les accès : pas SPA mais accès à l'espace agent
    path = "search?q=385290309&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", True)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )

    # SPA (Service public admnistratif)
    path = "search?q=197833601&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", True)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )

    # GIP : admnistration mais pas d'accès à l'espace agent
    path = "search?q=187609094&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", False)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )

    # Ni administration ni accès à l'espace agent
    path = "search?q=552032534&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", False)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", False
    )

    # Nature juridique Admnistration mais blacklistée
    path = "search?q=498569177&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", False)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", False
    )


def test_admin_object(api_response_tester):
    path = "search?q=110014016&include_admin=admin"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "admin.a_acces_espace_agent", True)
    api_response_tester.test_field_value(
        path, 0, "complements.est_administration", True
    )
    api_response_tester.test_field_value(
        path, 0, "admin.slug", "ministere-de-l-interieur-110014016"
    )


def test_ca_max_out_of_range_returns_400(api_response_tester):
    """
    Test that providing a ca_max value exceeding the long integer range returns a 400 error.
    """
    path = "search?ca_max=1000000000000000000000"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Veuillez indiquer un paramètre `ca_max` entre `-9223372036854775295` et "
        "`9223372036854775295`, par défaut `None`."
    )


def test_ca_min_out_of_range_returns_400(api_response_tester):
    """
    Test that providing a ca_min value exceeding the long integer range returns a 400 error.
    """
    path = "search?ca_min=1000000000000000000000"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "Veuillez indiquer un paramètre `ca_min` entre `-9223372036854775295` et "
        "`9223372036854775295`, par défaut `None`."
    )


def test_ca_valid_values_return_200(api_response_tester):
    """
    Test that valid ca_min / ca_max values within long range return 200.
    """
    path = "search?ca_min=0&ca_max=1000000"
    api_response_tester.assert_api_response_code_200(path)


def test_successions(api_response_tester):
    """
    Test that successions predecesseurs and successeurs are only exposed on the
    établissements when `include_admin=etablissements` is requested.
    """
    path = "search?q=381194299&include_admin=etablissements"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    ul = response.json()["results"][0]

    etablissements = {etab["siret"]: etab for etab in ul.get("etablissements", [])}

    # Établissement with multiple successions
    successions = etablissements["38119429900016"]["successions"]
    assert len(successions["predecesseurs"]) > 1
    assert len(successions["successeurs"]) > 1
    for entry in successions["predecesseurs"] + successions["successeurs"]:
        assert entry["siret"] is not None
        assert entry["date_lien_succession"] is not None
        assert isinstance(entry["transfert_siege"], bool)
        assert isinstance(entry["continuite_economique"], bool)

    path = "search?q=NATHALIE PINAUD&include_admin=etablissements"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    ul = next(ul for ul in response.json()["results"] if ul["siren"] == "381194299")

    # Successions should not be exposed on the siege nor matching_etablissements fields
    assert "successions" not in ul.get("siege", {})
    assert "successions" not in ul.get("matching_etablissements", {})[0]
    assert "successions" in ul.get("etablissements", {})[0]


def test_health_elastic_ok(api_response_tester):
    path = "health/elastic"
    api_response_tester.assert_api_response_code_200(path)


def test_search_fondation(api_response_tester):
    """
    test if searching a fondation by its title returns it first.
    """
    path = "fondation?q=fonds de dotation pro bono lab"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "numero_rnf", "092-FDD-00061-08")
    api_response_tester.test_field_value(path, 0, "siren", "812333425")


def test_search_fondation_by_numero_rnf(api_response_tester):
    """
    test if a `numéro RNF` query returns the matching fondation directly.
    """
    path = "fondation?q=092-FDD-00061-08"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["total_results"] == 1
    fondation = response.json()["results"][0]
    assert fondation["numero_rnf"] == "092-FDD-00061-08"
    assert fondation["denomination"] == "FONDS DE DOTATION PRO BONO LAB"
    assert fondation["type_organisme"] == "FDD"
    assert fondation["date_creation"] == "2015-02-04"
    assert fondation["siret"] == "81233342500013"


def test_search_fondation_by_numero_rnf_is_case_insensitive(api_response_tester):
    """
    test if a lowercase `numéro RNF` query returns the matching fondation.
    """
    path = "fondation?q=092-fdd-00061-08"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "numero_rnf", "092-FDD-00061-08")


def test_search_fondation_by_siren(api_response_tester):
    """
    Make sure a SIREN query returns the matching fondation directly.
    """
    path = "fondation?q=812333425"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["total_results"] == 1
    fondation = response.json()["results"][0]
    assert fondation["numero_rnf"] == "092-FDD-00061-08"
    assert fondation["siren"] == "812333425"


def test_search_fondation_by_siren_with_spaces(api_response_tester):
    """
    Make sure if a spaced SIREN returns the matching fondation.
    """
    path = "fondation?q= 812 333  425 "
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "numero_rnf", "092-FDD-00061-08")


def test_search_siren_that_is_not_a_fondation(api_response_tester):
    """
    Make sure an existing SIREN that is not a fondation returns an empty payload.
    """
    path = "fondation?q=356000000"  # La Poste
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["total_results"] == 0
    assert response.json()["results"] == []


def test_search_fondation_without_siret(api_response_tester):
    """
    test if fondations the RNF does not link to an établissement are searchable.
    """
    path = "fondation?q=fonds de dotation savoie mont-blanc"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    fondation = response.json()["results"][0]
    assert fondation["numero_rnf"] == "073-FDD-00072-04"
    assert fondation["siren"] is None
    assert fondation["siret"] is None


def test_search_fondation_without_siret_by_numero_rnf(api_response_tester):
    """
    test if a fondation indexed without a siret is retrievable by `numéro RNF`.
    """
    path = "fondation?q=073-FDD-00072-04"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    fondation = response.json()["results"][0]
    assert fondation["numero_rnf"] == "073-FDD-00072-04"
    assert fondation["siret"] is None


def test_search_unknown_numero_rnf(api_response_tester):
    """
    test if a well-formed but unknown `numéro RNF` returns no result.
    """
    path = "fondation?q=999-FDD-99999-99"
    api_response_tester.assert_api_response_code_200(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["total_results"] == 0
    assert response.json()["results"] == []


def test_search_fondation_requires_query(api_response_tester):
    """
    test if searching fondations without `q` returns an error.
    """
    path = "fondation"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert (
        response.json()["erreur"]
        == "Veuillez indiquer au moins un paramètre de recherche."
    )


def test_search_fondation_refuses_short_terms(api_response_tester):
    """
    test if a query shorter than three characters returns an error.
    """
    path = "fondation?q=ab"
    api_response_tester.assert_api_response_code_400(path)
    response = api_response_tester.get_api_response(path)
    assert response.json()["erreur"] == (
        "3 caractères minimum pour les termes de la requête"
    )


def test_search_fondation_ignores_unknown_parameters(api_response_tester):
    """
    test that unknown parameters are silently ignored, as on `/search`.
    """
    path = "fondation?q=fonds de dotation pro bono lab"
    api_response_tester.assert_api_response_code_200(path)
    expected = api_response_tester.get_api_response(path).json()

    path_with_unknown_params = f"{path}&est_bio=true"
    api_response_tester.assert_api_response_code_200(path_with_unknown_params)
    response = api_response_tester.get_api_response(path_with_unknown_params).json()
    assert response["results"] == expected["results"]


def test_search_fondation_excluded_from_text_search(api_response_tester):
    """
    test that fondations indexed without a siret never leak into `/search`.
    """
    path = "search?q=fonds de dotation savoie mont-blanc"
    api_response_tester.assert_api_response_code_200(path)
    results = api_response_tester.get_api_response(path).json()["results"]
    assert all(result.get("siren") for result in results)


def test_siren_conserve_doublon(api_response_tester):
    """
    test if a SIREN doublon returns its SIREN conservé.
    """
    path = "search?q=106305808"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "106305808")
    api_response_tester.test_field_value(path, 0, "siren_conserve", "106106172")


def test_siren_conserve_null_when_not_doublon(api_response_tester):
    """
    test if siren_conserve is present and null when the SIREN is not a doublon.
    """
    path = "search?q=356000000"
    api_response_tester.assert_api_response_code_200(path)
    unite_legale = api_response_tester.get_api_response(path).json()["results"][0]
    assert "siren_conserve" in unite_legale
    assert unite_legale["siren_conserve"] is None


def test_siren_conserve_in_minimal_response(api_response_tester):
    """
    test if siren_conserve is returned in the minimal response.
    """
    path = "search?q=106305808&minimal=True"
    api_response_tester.assert_api_response_code_200(path)
    unite_legale = api_response_tester.get_api_response(path).json()["results"][0]
    assert unite_legale["siren_conserve"] == "106106172"


def test_siren_conserve_is_not_searchable(api_response_tester):
    """
    test if `siren_conserve` has no impact on the search. Searching for the conservé
    SIREN returns the conservé unité légale, not the doublon pointing to it.
    """
    path = "search?q=106106172"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "106106172")
    results = api_response_tester.get_api_response(path).json()["results"]
    assert "106305808" not in [result.get("siren") for result in results]


def test_denomination_dirigeant_search(api_response_tester):
    """
    test if a text containing a denomination and a dirigeant's name returns result.
    """
    path = "search?q=ganymede jouppe"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siren", "880878145")


def test_opco(api_response_tester):
    path = "search?q=979807245"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(path, 0, "siege.a_opco", True)


def test_dirigeant_pp_demissionnaire(api_response_tester):
    """
    test if a dirigeant PP who resigned from one role but holds the same role again
    is returned twice, with `date_demission` only on the resigned entry.
    """
    path = "search?q=888179017"
    api_response_tester.assert_api_response_code_200(path)
    dirigeants = api_response_tester.get_api_response(path).json()["results"][0][
        "dirigeants"
    ]
    entries = [
        (dirigeant.get("annee_de_naissance"), dirigeant.get("date_demission"))
        for dirigeant in dirigeants
        if dirigeant["type_dirigeant"] == "personne physique"
    ]
    assert ("1969", "2026-10-01") in entries
    assert ("1969", None) in entries


def test_dirigeant_pm_demissionnaire(api_response_tester):
    """Test if `date_demission` is exposed only on resigned dirigeants PM."""
    path = "search?q=957520901"
    api_response_tester.assert_api_response_code_200(path)
    dirigeants = api_response_tester.get_api_response(path).json()["results"][0][
        "dirigeants"
    ]
    date_demission_by_denomination = {
        dirigeant.get("denomination"): dirigeant.get("date_demission")
        for dirigeant in dirigeants
        if dirigeant["type_dirigeant"] == "personne morale"
    }
    assert (
        date_demission_by_denomination["DEPARTEMENT DES BOUCHES DU RHONE"]
        == "2026-06-26"
    )
    assert date_demission_by_denomination["REGION AUVERGNE RHONE ALPES"] == "2024-12-20"
    assert date_demission_by_denomination["CAISSE DES DEPOTS ET CONSIGNATIONS"] is None


def test_noms_de_domaine(api_response_tester):
    """Test if the RNE noms de domaine are exposed and in alphabetical order."""
    path = "search?q=808039259"
    api_response_tester.assert_api_response_code_200(path)
    complements = api_response_tester.get_api_response(path).json()["results"][0][
        "complements"
    ]
    noms_de_domaine = complements["noms_de_domaine"]
    assert noms_de_domaine[0] == "balneo-bien-etre.com"
    assert noms_de_domaine.count("portail-cloture.com") == 1


def test_dirigeant_pp_qualite_artisan(api_response_tester):
    """Test the qualité artisan of a PP dirigeant."""
    path = "search?q=829355155"
    api_response_tester.assert_api_response_code_200(path)
    dirigeants = api_response_tester.get_api_response(path).json()["results"][0][
        "dirigeants"
    ]
    qualites_artisan = [
        dirigeant.get("qualite_artisan")
        for dirigeant in dirigeants
        if dirigeant["type_dirigeant"] == "personne physique"
    ]
    assert "Maître artisan" in qualites_artisan


def test_activite_principale_registre_metier_rne(api_response_tester):
    """
    Test if the RNE code APRM of the siège is exposed in the INSEE format
    while INSEE has none for this etablissement.
    """
    path = "search?q=490193059"
    api_response_tester.assert_api_response_code_200(path)
    api_response_tester.test_field_value(
        path, 0, "siege.activite_principale_registre_metier_rne", "4120AZ"
    )
    api_response_tester.test_field_value(
        path, 0, "siege.activite_principale_registre_metier", None
    )
