# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Peuplement idempotent des tables référentielles (NATINF, Thèmes PDC, Communes)
et insertion optionnelle d'un jeu de démonstration neutre.
"""

import datetime
import json
import os
import unicodedata

import requests

from config import (
    DEPARTEMENTS,
    DOC_ID,
    REQUEST_TIMEOUT,
    SERVICE_CODE,
    TRIBUNAL_DEFAUT,
    get_grist_credentials,
    normaliser_departements,
    verifier_reponse_grist,
)

BATCH_SIZE = 500
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_GEO_BASE_URL = "https://geo.api.gouv.fr"


class ErreurApiGeo(RuntimeError):
    """Erreur explicite lors de l'interrogation de geo.api.gouv.fr."""


def _plier_texte(texte):
    """Retourne une forme normalisée minuscule sans accents pour dédoublonnage."""
    norm = unicodedata.normalize("NFKD", str(texte or ""))
    sans_accents = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return " ".join(sans_accents.lower().split())


def charger_referentiel_json(nom_fichier):
    """Charge un référentiel JSON embarqué dans referentiels/."""
    chemin = os.path.join(_BASE_DIR, "referentiels", nom_fichier)
    with open(chemin, "r", encoding="utf-8") as f:
        return json.load(f)


def recuperer_communes_api_geo(departements, timeout=REQUEST_TIMEOUT):
    """
    Récupère les communes des départements demandés via geo.api.gouv.fr.
    Supporte les codes métropolitains et ultramarins en chaînes ('01', '2A', '2B', '971'...).
    """
    codes = normaliser_departements(departements)
    if not codes:
        return []

    par_cle = {}
    for code_dept in codes:
        url = f"{API_GEO_BASE_URL}/departements/{code_dept}/communes?fields=nom,code,centre"
        try:
            resp = requests.get(url, timeout=timeout)
        except requests.RequestException as exc:
            raise ErreurApiGeo(
                f"Impossible de joindre geo.api.gouv.fr pour le département '{code_dept}' "
                f"({url}) : {exc}"
            ) from exc

        if getattr(resp, "status_code", 200) >= 400:
            corps = (getattr(resp, "text", "") or "").strip()[:300]
            raise ErreurApiGeo(
                f"Erreur HTTP {resp.status_code} depuis {url} : {corps}"
            )

        try:
            donnees = resp.json()
        except ValueError as exc:
            raise ErreurApiGeo(f"Réponse JSON invalide depuis {url} : {exc}") from exc

        if not isinstance(donnees, list):
            raise ErreurApiGeo(f"Format inattendu depuis {url} (liste attendue).")

        for item in donnees:
            if not isinstance(item, dict):
                continue
            nom = str(item.get("nom") or "").strip()
            code_insee = str(item.get("code") or "").strip()
            if not nom:
                continue
            centre = item.get("centre") or {}
            coords = centre.get("coordinates") if isinstance(centre, dict) else None
            lon = None
            lat = None
            if isinstance(coords, (list, tuple)) and len(coords) >= 2:
                try:
                    lon = round(float(coords[0]), 6)
                    lat = round(float(coords[1]), 6)
                except (TypeError, ValueError):
                    lon, lat = None, None
            cle = (code_insee or _plier_texte(nom), _plier_texte(nom))
            if cle not in par_cle:
                par_cle[cle] = {
                    "Commune": nom,
                    "Code_INSEE": code_insee,
                    "Departement": code_dept,
                    "Longitude": lon,
                    "Latitude": lat,
                }

    return sorted(par_cle.values(), key=lambda c: _plier_texte(c["Commune"]))


def _lire_table(api_url, headers, doc_id, table_id, contexte=""):
    r = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{table_id}/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, contexte or f"GET {table_id}")
    return r.json().get("records", [])


def _inserer_par_lots(api_url, headers, doc_id, table_id, items):
    if not items:
        return 0
    total = 0
    for i in range(0, len(items), BATCH_SIZE):
        lot = items[i:i + BATCH_SIZE]
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/records",
            headers=headers,
            json={"records": [{"fields": obj} for obj in lot]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, f"POST {table_id}")
        total += len(lot)
    return total


def peupler_referentiels(
    api_url=None,
    headers=None,
    doc_id=DOC_ID,
    departements=None,
    inclure_communes=True,
    tolerer_echec_geo=True,
):
    """Peuple de façon idempotente NATINF, Thèmes PDC et Communes (via API Géo)."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    natinf = charger_referentiel_json("natinf.json")
    themes = charger_referentiel_json("themes.json")

    depts_cibles = normaliser_departements(DEPARTEMENTS if departements is None else departements)
    communes = []
    erreur_geo = None
    if inclure_communes and depts_cibles:
        try:
            communes = recuperer_communes_api_geo(depts_cibles, timeout=REQUEST_TIMEOUT)
        except ErreurApiGeo as exc:
            erreur_geo = str(exc)
            if not tolerer_echec_geo:
                raise
            print(
                f"Avertissement : chargement des communes ignoré ({erreur_geo}). "
                "Vous pourrez relancer « python3 peupler_referentiels.py » ultérieurement."
            )

    codes_existants = {
        str(rec["fields"].get("Code_NATINF") or "").strip()
        for rec in _lire_table(api_url, headers, doc_id, "Referentiel_NATINF")
        if rec["fields"].get("Code_NATINF") is not None
    }
    natinf_a_inserer = [n for n in natinf if n["Code_NATINF"] not in codes_existants]
    nb_natinf = _inserer_par_lots(api_url, headers, doc_id, "Referentiel_NATINF", natinf_a_inserer)

    themes_existants = {
        str(rec["fields"].get("Theme") or "").strip()
        for rec in _lire_table(api_url, headers, doc_id, "Referentiel_Themes")
        if rec["fields"].get("Theme") is not None
    }
    themes_a_inserer = [t for t in themes if t["Theme"] not in themes_existants]
    nb_themes = _inserer_par_lots(api_url, headers, doc_id, "Referentiel_Themes", themes_a_inserer)

    nb_communes = 0
    if communes:
        exist_communes = _lire_table(api_url, headers, doc_id, "Referentiel_Communes")
        insee_existants = {
            str(rec["fields"].get("Code_INSEE") or "").strip()
            for rec in exist_communes
            if str(rec["fields"].get("Code_INSEE") or "").strip()
        }
        noms_existants = {
            _plier_texte(rec["fields"].get("Commune"))
            for rec in exist_communes
            if rec["fields"].get("Commune")
        }
        communes_a_inserer = [
            c for c in communes
            if (c["Code_INSEE"] and c["Code_INSEE"] not in insee_existants)
            or (not c["Code_INSEE"] and _plier_texte(c["Commune"]) not in noms_existants)
        ]
        nb_communes = _inserer_par_lots(api_url, headers, doc_id, "Referentiel_Communes", communes_a_inserer)

    print(
        f"Référentiels synchronisés : +{nb_natinf} NATINF, "
        f"+{nb_themes} thèmes PDC, +{nb_communes} communes."
    )
    return {
        "natinf": nb_natinf,
        "themes": nb_themes,
        "communes": nb_communes,
        "erreur_geo": erreur_geo,
    }


def _date_ts(annee, mois, jour):
    return int(datetime.datetime(annee, mois, jour, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp())


def inserer_donnees_demo(api_url, headers, doc_id):
    """Insère un jeu de démonstration fictif si la table Procedures est vide."""
    existantes = _lire_table(api_url, headers, doc_id, "Procedures")
    if existantes:
        print(f"Jeu de démonstration ignoré ({len(existantes)} procédure(s) déjà présente(s)).")
        return 0

    agents = _lire_table(api_url, headers, doc_id, "Referentiel_Agents")
    agent_ids = [a["id"] for a in agents if a["fields"].get("Actif") is not False]
    a1 = agent_ids[0] if agent_ids else 0
    a2 = agent_ids[1] if len(agent_ids) > 1 else a1

    themes = _lire_table(api_url, headers, doc_id, "Referentiel_Themes")
    t1 = themes[0]["id"] if themes else 0

    communes = _lire_table(api_url, headers, doc_id, "Referentiel_Communes")
    c1 = communes[0]["id"] if communes else 0

    annee = datetime.date.today().year
    fiches_meres = [
        {
            "Num_Procedure": f"{SERVICE_CODE}-{annee}-PJ-0001",
            "Num_Dossier_OSCEAN": f"OF{annee}0115-1",
            "Est_Complement": False,
            "Tribunal": TRIBUNAL_DEFAUT,
            "Agent_Enqueteur": a1,
            "Mis_En_Cause": "Usager exemple A",
            "Commune": c1,
            "Localisation_Objet": "Cours d'eau exemple",
            "Codes_NATINF": "10415",
            "Theme_PDC": t1,
            "Description": "Procédure de démonstration (en cours d'enquête).",
            "Date_Ouverture": _date_ts(annee, 2, 10),
            "Statut": "En cours d'enquête",
            "Source_Maj": "Initialisation démonstration",
        },
        {
            "Num_Procedure": f"{SERVICE_CODE}-{annee}-PJ-0002",
            "Num_Dossier_OSCEAN": f"OF{annee}0203-2",
            "Est_Complement": False,
            "Num_Parquet": f"{str(annee)[-2:]}04200012",
            "Tribunal": TRIBUNAL_DEFAUT,
            "Agent_Enqueteur": a2,
            "Mis_En_Cause": "Entreprise exemple B",
            "Commune": c1,
            "Localisation_Objet": "Zone humide exemple",
            "Codes_NATINF": "10415_26346",
            "Theme_PDC": t1,
            "Description": "Procédure de démonstration transmise au parquet.",
            "Date_Ouverture": _date_ts(annee, 1, 12),
            "Date_Cloture": _date_ts(annee, 2, 20),
            "Date_Transmission_Parquet": _date_ts(annee, 2, 22),
            "Statut": "Transmise parquet",
            "Source_Maj": "Initialisation démonstration",
        },
        {
            "Num_Procedure": f"{SERVICE_CODE}-{annee}-PJ-0003",
            "Num_Dossier_OSCEAN": f"OF{annee}0105-3",
            "Est_Complement": False,
            "Num_Parquet": f"{str(annee)[-2:]}01900004",
            "Tribunal": TRIBUNAL_DEFAUT,
            "Agent_Enqueteur": a1,
            "Mis_En_Cause": "Particulier exemple C",
            "Commune": c1,
            "Localisation_Objet": "Parcelle forestière exemple",
            "Codes_NATINF": "27739",
            "Theme_PDC": t1,
            "Description": "Procédure de démonstration avec suite connue.",
            "Date_Ouverture": _date_ts(annee, 1, 5),
            "Date_Cloture": _date_ts(annee, 1, 28),
            "Date_Transmission_Parquet": _date_ts(annee, 1, 30),
            "Statut": "Suite connue",
            "Orientation_Parquet": "Composition pénale",
            "Orientation_Details": "Amende de composition proposée",
            "Source_Maj": "Initialisation démonstration",
        },
    ]
    r_meres = requests.post(
        f"{api_url}/docs/{doc_id}/tables/Procedures/records",
        headers=headers,
        json={"records": [{"fields": f} for f in fiches_meres]},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_meres, "POST demo Procedures")
    ids_meres = [rec["id"] for rec in r_meres.json().get("records", [])]
    total = len(ids_meres)

    if ids_meres:
        mere_id = ids_meres[0]
        r_comp = requests.post(
            f"{api_url}/docs/{doc_id}/tables/Procedures/records",
            headers=headers,
            json={"records": [{"fields": {
                "Num_Procedure": f"{SERVICE_CODE}-{annee}-PJ-0001-Complément-1",
                "Est_Complement": True,
                "Procedure_Parente": mere_id,
                "Tribunal": TRIBUNAL_DEFAUT,
                "Agent_Enqueteur": a1,
                "Commune": c1,
                "Description": "Complément d'enquête de démonstration rattaché à la procédure mère.",
                "Date_Ouverture": _date_ts(annee, 3, 2),
                "Statut": "En cours d'enquête",
                "Source_Maj": "Initialisation démonstration",
            }}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_comp, "POST demo Complement")
        total += len(r_comp.json().get("records", []))

        ev_rows = [
            {
                "Procedure": ids_meres[1] if len(ids_meres) > 1 else mere_id,
                "Date_Evenement": _date_ts(annee, 2, 22),
                "Type_Evenement": "Transmission parquet",
                "Auteur": a2,
                "Commentaire": "Envoi dématérialisé du dossier complet au parquet.",
            },
            {
                "Procedure": ids_meres[2] if len(ids_meres) > 2 else mere_id,
                "Date_Evenement": _date_ts(annee, 2, 15),
                "Type_Evenement": "Réponse / Orientation parquet",
                "Auteur": a1,
                "Commentaire": "Retour parquet : proposition de composition pénale.",
            },
        ]
        r_ev = requests.post(
            f"{api_url}/docs/{doc_id}/tables/Evenements_Suivi/records",
            headers=headers,
            json={"records": [{"fields": ev} for ev in ev_rows]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_ev, "POST demo Evenements_Suivi")

    print(f"{total} fiche(s) de démonstration insérée(s) dans Procedures.")
    return total


if __name__ == "__main__":
    peupler_referentiels()
