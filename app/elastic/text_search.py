from elasticsearch.dsl import Q

from app.elastic.filters.boolean import (
    filter_search_by_bool_fields_unite_legale,
)
from app.elastic.filters.id import filter_by_id
from app.elastic.filters.nested_etablissements_filters import (
    add_nested_etablissements_filters_to_text_query,
    build_nested_etablissements_filters_query,
)
from app.elastic.filters.protege import exclude_protege_legacy
from app.elastic.filters.siren import filter_by_siren
from app.elastic.filters.siret import filter_by_siret
from app.elastic.filters.term_filters import (
    filter_term_list_search_unite_legale,
    filter_term_search_unite_legale,
)
from app.elastic.helpers.bilan_filters_used import is_any_bilan_filter_used
from app.elastic.helpers.etablissements_filters_used import (
    is_any_etablissement_filter_used,
)
from app.elastic.helpers.exclude_etablissements import (
    exclude_etablissements_from_search,
)
from app.elastic.helpers.helpers import (
    get_doc_id_from_page,
    should_get_doc_by_id,
    sort_search_by_company_size,
)
from app.elastic.parsers.siren import clean_siren, is_siren
from app.elastic.parsers.siret import clean_siret, is_siret
from app.elastic.queries.bilan import search_bilan
from app.elastic.queries.person import search_person
from app.elastic.queries.text import build_text_query


def build_es_search_text_query(es_search_builder):
    query_terms = es_search_builder.search_params.terms

    # Filter by doc id (if siren has more than 100 etabs),
    # and each document is needed seperatly
    if should_get_doc_by_id(es_search_builder):
        doc_id = get_doc_id_from_page(es_search_builder)
        es_search_builder.es_search_client = filter_by_id(
            es_search_builder.es_search_client, doc_id
        )

    # Filter by siren/siret first (if query is a `siren` or 'siret' number),
    # and return search results directly without text search.
    elif is_siren(query_terms) or is_siret(query_terms):
        if is_siren(query_terms):
            es_search_builder.es_search_client = filter_by_siren(
                es_search_builder.es_search_client, clean_siren(query_terms)
            )
        else:
            es_search_builder.es_search_client = filter_by_siret(
                es_search_builder.es_search_client, clean_siret(query_terms)
            )

    else:
        # Always apply this filter for text search to prevent displaying
        # non-diffusible data: allow when statut is "O" OR when the entity
        # is a legal person (est_personne_morale_insee == True) because for ND PM, nom raison social is not hidden
        es_search_builder.es_search_client = es_search_builder.es_search_client.filter(
            "bool",
            should=[
                Q("term", **{"unite_legale.statut_diffusion_unite_legale": "O"}),
                Q("term", **{"unite_legale.est_personne_morale_insee": True}),
            ],
            minimum_should_match=1,
        )
        # A protected legacy Siren that is not a PM has its denomination masked,
        # so it is only returned by siren or siret
        es_search_builder.es_search_client = es_search_builder.es_search_client.filter(
            "bool",
            should=[
                Q(
                    "bool",
                    must_not=[Q("term", **{"unite_legale.est_protege_legacy": True})],
                ),
                Q("term", **{"unite_legale.est_personne_morale_insee": True}),
            ],
            minimum_should_match=1,
        )
        # A protected legacy Siren must not be returned when filtering on postal code
        if es_search_builder.search_params.code_postal:
            es_search_builder.es_search_client = exclude_protege_legacy(
                es_search_builder.es_search_client
            )
        # Filter results by term using 'unité légale' related filters in the request
        es_search_builder.es_search_client = filter_term_search_unite_legale(
            es_search_builder.es_search_client,
            es_search_builder.search_params,
            filters_to_include=[
                "convention_collective_renseignee",
                "egapro_renseignee",
                "est_achats_responsables",
                "est_alim_confiance",
                "est_association",
                "est_bio",
                "est_entrepreneur_individuel",
                "est_entrepreneur_spectacle",
                "est_ess",
                "est_finess",
                "est_organisme_formation",
                "est_patrimoine_vivant",
                "est_qualiopi",
                "est_rge",
                "est_administration",
                "est_uai",
                "etat_administratif_unite_legale",
                "est_societe_mission",
                "est_siae",
            ],
        )

        # Filter results by list of terms, using 'unité légale' related list
        # of values
        es_search_builder.es_search_client = filter_term_list_search_unite_legale(
            es_search_builder.es_search_client,
            es_search_builder.search_params,
            filters_to_include=[
                "activite_principale_unite_legale",
                "nomenclature_activite_principale_unite_legale",
                "code_collectivite_territoriale",
                "nature_juridique_unite_legale",
                "section_activite_principale",
                "tranche_effectif_salarie_unite_legale",
                "categorie_entreprise",
            ],
        )

        # Boolean filters for unité légale
        es_search_builder.es_search_client = filter_search_by_bool_fields_unite_legale(
            es_search_builder.es_search_client,
            es_search_builder.search_params,
            filters_to_include=[
                "est_collectivite_territoriale",
            ],
        )

        # Check if any etablissements filters are used
        etablissement_filter_used = is_any_etablissement_filter_used(
            es_search_builder.search_params
        )

        # Check if results should be based on company size
        sort_by_size = sort_search_by_company_size(es_search_builder)

        if etablissement_filter_used:
            # Filters applied on établissements, 1st application of filters
            # before text search to make sure the text_query (on unite légale) is
            # applied only to filtered results.
            # Otherwise, the text_query (with filters injected) will return all
            # unite legale that match the filter without any regarde to the
            # text_query on unite_legale These filters are applied always,
            # even with a query search, since we do not include inner hits in
            # this particular search query
            filters_etablissements_query_without_inner_hits = (
                build_nested_etablissements_filters_query(
                    es_search_builder.search_params, with_inner_hits=False
                )
            )
            if filters_etablissements_query_without_inner_hits:
                es_search_builder.es_search_client = (
                    es_search_builder.es_search_client.query(
                        Q(filters_etablissements_query_without_inner_hits)
                    )
                )

            # Filters applied on établissement with text search
            if query_terms:
                text_query = build_text_query(
                    terms=query_terms,
                    matching_size=es_search_builder.search_params.matching_size,
                    sort_by_size=sort_by_size,
                )
                text_query_with_filters = (
                    add_nested_etablissements_filters_to_text_query(
                        text_query, es_search_builder.search_params
                    )
                )
                es_search_builder.es_search_client = (
                    es_search_builder.es_search_client.query(Q(text_query_with_filters))
                )

            # Filters applied on établissements without text search
            else:
                filters_etablissements_query_with_inner_hits = (
                    build_nested_etablissements_filters_query(
                        es_search_builder.search_params, with_inner_hits=True
                    )
                )
                if filters_etablissements_query_with_inner_hits:
                    es_search_builder.es_search_client = (
                        es_search_builder.es_search_client.query(
                            Q(filters_etablissements_query_with_inner_hits)
                        )
                    )
        elif query_terms:
            # Text search only without etablissements filters
            text_query = build_text_query(
                terms=query_terms,
                matching_size=es_search_builder.search_params.matching_size,
                sort_by_size=sort_by_size,
            )
            es_search_builder.es_search_client = (
                es_search_builder.es_search_client.query(Q(text_query))
            )

        # Search by chiffre d'affaire or resultat net in bilan_financier
        is_bilan_bilan_used = is_any_bilan_filter_used(es_search_builder.search_params)
        if is_bilan_bilan_used:
            es_search_builder.es_search_client = search_bilan(
                es_search_builder.es_search_client,
                es_search_builder.search_params,
                bilan_filters_to_include=[
                    "ca_min",
                    "ca_max",
                    "resultat_net_min",
                    "resultat_net_max",
                ],
            )

        # Search 'élus' only
        type_personne = es_search_builder.search_params.type_personne
        if type_personne == "ELU":
            es_search_builder.es_search_client = search_person(
                es_search_builder.es_search_client,
                es_search_builder.search_params,
                "nom_personne",
                "prenoms_personne",
                "min_date_naiss_personne",
                "max_date_naiss_personne",
                [
                    {
                        "type_person": "colter_elus",
                        "match_nom": "nom",
                        "match_prenom": "prenom",
                        "match_date": "date_naissance",
                    },
                ],
            )
        # Search 'dirigeants' only
        elif type_personne == "DIRIGEANT":
            es_search_builder.es_search_client = search_person(
                es_search_builder.es_search_client,
                es_search_builder.search_params,
                "nom_personne",
                "prenoms_personne",
                "min_date_naiss_personne",
                "max_date_naiss_personne",
                [
                    {
                        "type_person": "dirigeants_pp",
                        "match_nom": "nom",
                        "match_prenom": "prenoms",
                        "match_date": "date_de_naissance",
                    },
                ],
            )
        else:
            # Search both 'élus' and 'dirigeants'
            es_search_builder.es_search_client = search_person(
                es_search_builder.es_search_client,
                es_search_builder.search_params,
                "nom_personne",
                "prenoms_personne",
                "min_date_naiss_personne",
                "max_date_naiss_personne",
                [
                    {
                        "type_person": "dirigeants_pp",
                        "match_nom": "nom",
                        "match_prenom": "prenoms",
                        "match_date": "date_de_naissance",
                    },
                    {
                        "type_person": "colter_elus",
                        "match_nom": "nom",
                        "match_prenom": "prenom",
                        "match_date": "date_naissance",
                    },
                ],
            )

        # Sorting is only applied for text queries and not filters
        for item in [
            "terms",
            "nom_personne",
            "prenoms_personne",
        ]:
            if es_search_builder.search_params.dict().get(item, None):
                es_search_builder.has_full_text_query = True

        exclude_etablissements_from_search(es_search_builder)
