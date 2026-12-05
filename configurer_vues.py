# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Déploiement idempotent des quatre vues HTML interactives dans Grist :
1. « 📋 Registre des procédures » (sur Procedures, accès complet)
2. « 📊 Synthèse et pilotage » (sur Acces_Gestionnaires, accès complet)
3. « 👥 Gestion des agents » (sur Acces_Gestionnaires, accès complet)
4. « ❓ Aide et légende » (sur Procedures, lecture seule)

Masque les pages de grilles brutes dans _grist_Pages.
"""

import json
import requests

from config import DOC_ID, REQUEST_TIMEOUT, get_grist_credentials, verifier_reponse_grist
from widgets.aide_legende_html import generer_widget_aide_legende
from widgets.commun import construire_options_custom_widget
from widgets.gestion_agents_html import generer_widget_gestion_agents
from widgets.registre_html import generer_widget_registre
from widgets.synthese_html import generer_widget_synthese

VUES_CIBLES = [
    ("📋 Registre des procédures", "Procedures", "Registre des procédures", generer_widget_registre, "full", 1.0, 0),
    ("📊 Synthèse et pilotage", "Acces_Gestionnaires", "Synthèse et pilotage", generer_widget_synthese, "full", 2.0, 0),
    ("👥 Gestion des agents", "Acces_Gestionnaires", "Gestion des agents", generer_widget_gestion_agents, "full", 3.0, 0),
    ("❓ Aide et légende", "Procedures", "Aide et légende", generer_widget_aide_legende, "read table", 4.0, 0),
]


def _lire_table(api_url, headers, doc_id, table):
    r = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{table}/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, f"GET {table}")
    return r.json().get("records", [])


def _supprimer_sections(api_url, headers, doc_id, section_ids):
    """Supprime proprement des sections et leurs filtres/champs associés."""
    if not section_ids:
        return
    filters = _lire_table(api_url, headers, doc_id, "_grist_Filters")
    filter_ids = [f["id"] for f in filters if f["fields"].get("viewSectionRef") in section_ids]
    if filter_ids:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Filters/data/delete",
            headers=headers,
            json=filter_ids,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "DELETE _grist_Filters")

    fields = _lire_table(api_url, headers, doc_id, "_grist_Views_section_field")
    field_ids = [f["id"] for f in fields if f["fields"].get("parentId") in section_ids]
    if field_ids:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/data/delete",
            headers=headers,
            json=field_ids,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "DELETE _grist_Views_section_field")

    r = requests.post(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/data/delete",
        headers=headers,
        json=section_ids,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, "DELETE _grist_Views_section")


def _deployer_vue_widget(api_url, headers, doc_id, view_name, table_ref, sec_title, widget_spec, access):
    """Crée ou met à jour une vue pleine page contenant le Custom Widget Builder."""
    views = _lire_table(api_url, headers, doc_id, "_grist_Views")
    existing_view = next((v for v in views if v["fields"].get("name") == view_name), None)

    if existing_view:
        view_id = existing_view["id"]
    else:
        r_new = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
            headers=headers,
            json={"records": [{"fields": {"name": view_name, "type": "empty", "layoutSpec": ""}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_new, f"POST _grist_Views {view_name}")
        view_id = r_new.json()["records"][0]["id"]

    sections = _lire_table(api_url, headers, doc_id, "_grist_Views_section")
    secs_view = [s for s in sections if s["fields"].get("parentId") == view_id]
    sec_custom = next(
        (
            s
            for s in secs_view
            if s["fields"].get("parentKey") == "custom"
            and s["fields"].get("tableRef") == table_ref
        ),
        None,
    )

    opts = construire_options_custom_widget(widget_spec, access=access)
    champs_custom = {
        "tableRef": table_ref,
        "title": sec_title,
        "options": opts,
        "linkSrcSectionRef": 0,
        "linkSrcColRef": 0,
        "linkTargetColRef": 0,
        "sortColRefs": "[]",
        "filterSpec": "",
    }

    if sec_custom:
        sec_id = sec_custom["id"]
        r_p = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{"id": sec_id, "fields": champs_custom}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_p, f"PATCH _grist_Views_section {sec_title}")
    else:
        r_sec = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{"fields": {
                **champs_custom,
                "parentId": view_id,
                "parentKey": "custom",
                "defaultWidth": 100,
                "borderWidth": 1,
            }}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_sec, f"POST _grist_Views_section {sec_title}")
        sec_id = r_sec.json()["records"][0]["id"]

    secs_a_supprimer = [s["id"] for s in secs_view if s["id"] != sec_id]

    layout = json.dumps({"children": [{"size": 100, "leaf": sec_id}], "collapsed": []})
    r_v = requests.patch(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
        headers=headers,
        json={"records": [{"id": view_id, "fields": {"name": view_name, "layoutSpec": layout}}]},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_v, f"PATCH _grist_Views {view_name}")

    _supprimer_sections(api_url, headers, doc_id, secs_a_supprimer)
    print(f"Vue {view_id} (« {view_name} ») déployée (section {sec_id}).")
    return view_id


def _ordonner_et_masquer_pages(api_url, headers, doc_id, cibles_pages):
    """Enregistre uniquement les 4 vues interactives dans le menu latéral _grist_Pages."""
    pages = _lire_table(api_url, headers, doc_id, "_grist_Pages")
    page_by_view = {p["fields"].get("viewRef"): p["id"] for p in pages}

    a_creer = [
        {"fields": {"viewRef": vref, "pagePos": pos, "indentation": indent}}
        for vref, pos, indent in cibles_pages
        if vref not in page_by_view
    ]
    if a_creer:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "POST _grist_Pages")

    pages = _lire_table(api_url, headers, doc_id, "_grist_Pages")
    page_by_view = {p["fields"].get("viewRef"): p["id"] for p in pages}

    patches = [
        {"id": page_by_view[vref], "fields": {"pagePos": pos, "indentation": indent}}
        for vref, pos, indent in cibles_pages
        if vref in page_by_view
    ]
    if patches:
        r = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": patches},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "PATCH _grist_Pages")

    pages_gardees = {
        page_by_view[vref]
        for vref, _, _ in cibles_pages
        if vref in page_by_view
    }
    pages_a_supprimer = [
        p["id"] for p in pages if p["id"] not in pages_gardees
    ]
    if pages_a_supprimer:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/data/delete",
            headers=headers,
            json=pages_a_supprimer,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "DELETE _grist_Pages")
        print(f"{len(pages_a_supprimer)} page(s) brute(s) masquée(s) du menu latéral.")


def deployer_vues(api_url=None, headers=None, doc_id=DOC_ID):
    """Déploie les 4 vues HTML et masque les tables brutes."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    tables = _lire_table(api_url, headers, doc_id, "_grist_Tables")
    tables_map = {t["fields"].get("tableId"): t["id"] for t in tables}

    cibles_pages = []
    for view_name, table_id, sec_title, gen_fn, access, pos, indent in VUES_CIBLES:
        view_id = _deployer_vue_widget(
            api_url,
            headers,
            doc_id,
            view_name,
            tables_map[table_id],
            sec_title,
            gen_fn(),
            access,
        )
        cibles_pages.append((view_id, pos, indent))

    _ordonner_et_masquer_pages(api_url, headers, doc_id, cibles_pages)
    print("Déploiement des 4 vues HTML terminé avec succès.")
    return [vref for vref, _, _ in cibles_pages]


if __name__ == "__main__":
    deployer_vues()
