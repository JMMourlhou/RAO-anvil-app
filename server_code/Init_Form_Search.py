import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables

from . import Variables_globales, CPV_API, CatalogueRecetteV3


@anvil.server.callable
def initialiser_form_search(inclure_offres=False) -> dict:
    """
    Renvoie au client les données nécessaires à l'ouverture de la Form Search :
    - l'utilisateur connecté ;
    - le code de l'application ;
    - la liste des plateformes ;
    - la dernière recherche de l'utilisateur.

    Les offres de la dernière recherche ne sont renvoyées que lorsque
    ``inclure_offres`` vaut True.
    """

    user = anvil.users.get_user()

    if not user:
        return {
            "user": None,
            "base_app": "",
            "plateformes": [],
            "histo": None,
            "catalogue_v4_active": False
        }

    plateformes = [
        {
            "id": row["id"],
            "drop_down_display": row["drop_down_display"]
        }
        for row in app_tables.platformes.search(
            tables.order_by("id", ascending=True)
        )
    ]

    row = app_tables.histo.get(email=user["email"])
    histo = None

    if row is not None:
        histo = {
            "histo_id": row.get_id(),
            "mots_cles": row["mots_cles"] or "",
            "mots_ou": row["mots_ou"] or "",
            "mots_exclus": row["mots_exclus"] or "",
            "nb_jours": row["nb_jours"],
            "departements": row["departements"] or "",
            "sources": list(row["sources"] or []),
            "mode_recherche": row["mode_recherche"],
            "cpv_selectionnes": list(row["cpv_selectionnes"]),
            "revision_recherche": row["revision_recherche"],
            "statut_collecte": row["statut_collecte"] or "",
            "message_collecte": row["message_collecte"] or "",
            "prestations_cpv": []
        }

        # Résolution depuis la référence, sans stocker les libellés dans histo.
        if histo["mode_recherche"] == "cpv" and histo["cpv_selectionnes"]:
            resolution = CPV_API.obtenir_libelles_cpv(
                histo["cpv_selectionnes"]
            )
            if not resolution["ok"]:
                raise ValueError(resolution["message"])
            histo["prestations_cpv"] = resolution["resultats"]

        if inclure_offres:
            histo["offres"] = list(row["offres"] or [])

    return {
        "user": user,
        "base_app": Variables_globales.get_variable_value("code_app1"),
        "plateformes": plateformes,
        "histo": histo,
        "catalogue_v4_active": CatalogueRecetteV3.CATALOGUE_V4_ACTIVE is True and user["enabled"] is True
    }


@anvil.server.callable(require_user=True)
def existe_derniere_recherche():
    """Retourne un booléen d'existence pour l'utilisateur connecté, sans écriture."""
    user = anvil.users.get_user()
    return app_tables.histo.get(email=user["email"]) is not None


@anvil.server.callable(require_user=True)
def obtenir_nb_offres_derniere_recherche():
    """Retourne le nombre d'offres de la dernière recherche de l'utilisateur.

    Retourne zéro si aucune ligne n'existe.
    Ne charge pas la liste des offres.
    """
    user = anvil.users.get_user()
    row = app_tables.histo.get(email=user["email"])

    if row is None:
        return 0

    return row["nb_offres"] or 0
