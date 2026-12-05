# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Création idempotente du document et du schéma Grist pour le « Registre des procédures ».

Tables créées dans le document cible (DOC_ID) :
1. Referentiel_Agents : annuaire des agents du service et rôle métier ;
2. Referentiel_NATINF : nomenclature des infractions (code, nature, qualification) ;
3. Referentiel_Themes : thématiques du plan de contrôle ;
4. Referentiel_Communes : communes et coordonnées de référence ;
5. Procedures : registre principal des procédures judiciaires ;
6. Evenements_Suivi : journal chronologique des retours parquet et étapes ;
7. Acces_Gestionnaires : table témoin réservée aux gestionnaires.
"""

import requests

from config import (
    DOC_ID,
    DOC_ID_PLACEHOLDER,
    DOC_NAME,
    ORG_ID,
    REQUEST_TIMEOUT,
    WORKSPACE_NAME,
    get_grist_credentials,
    verifier_reponse_grist,
)

TABLES_METIER = (
    "Referentiel_Agents",
    "Referentiel_NATINF",
    "Referentiel_Themes",
    "Referentiel_Communes",
    "Procedures",
    "Evenements_Suivi",
    "Acces_Gestionnaires",
)

SCHEMA_TABLES = [
    {
        "id": "Referentiel_Agents",
        "columns": [
            {"id": "Nom", "fields": {"label": "Nom et prénom", "type": "Text"}},
            {"id": "Nom_Excel", "fields": {"label": "Nom Excel / OSCEAN", "type": "Text"}},
            {"id": "Email", "fields": {"label": "Adresse électronique", "type": "Text"}},
            {"id": "Trigramme", "fields": {"label": "Trigramme", "type": "Text"}},
            {"id": "Role", "fields": {"label": "Rôle", "type": "Choice"}},
            {"id": "Actif", "fields": {"label": "Agent actif", "type": "Bool"}},
            {"id": "Est_Connecte", "fields": {"label": "Est connecté", "type": "Bool"}},
        ],
    },
    {
        "id": "Referentiel_NATINF",
        "columns": [
            {"id": "Code_NATINF", "fields": {"label": "Code NATINF", "type": "Text"}},
            {"id": "Nature", "fields": {"label": "Nature", "type": "Text"}},
            {"id": "Qualification", "fields": {"label": "Qualification simplifiée", "type": "Text"}},
            {"id": "Texte_Infraction", "fields": {"label": "Texte d'infraction", "type": "Text"}},
            {"id": "Texte_Reprimant", "fields": {"label": "Texte réprimant", "type": "Text"}},
            {"id": "Code_NATAFF", "fields": {"label": "Code NATAFF", "type": "Text"}},
            {"id": "Libelle_NATAFF", "fields": {"label": "Libellé NATAFF", "type": "Text"}},
            {"id": "Version", "fields": {"label": "Version NATINF", "type": "Int"}},
        ],
    },
    {
        "id": "Referentiel_Themes",
        "columns": [
            {"id": "Theme", "fields": {"label": "Thématique", "type": "Text"}},
            {"id": "Domaine", "fields": {"label": "Domaine", "type": "Text"}},
            {"id": "Plan_Controle", "fields": {"label": "Plan de contrôle", "type": "Text"}},
            {"id": "Actif", "fields": {"label": "Thème actif", "type": "Bool"}},
        ],
    },
    {
        "id": "Referentiel_Communes",
        "columns": [
            {"id": "Commune", "fields": {"label": "Commune", "type": "Text"}},
            {"id": "Code_INSEE", "fields": {"label": "Code INSEE", "type": "Text"}},
            {"id": "Departement", "fields": {"label": "Département", "type": "Text"}},
            {"id": "Longitude", "fields": {"label": "Longitude", "type": "Numeric"}},
            {"id": "Latitude", "fields": {"label": "Latitude", "type": "Numeric"}},
        ],
    },
    {
        "id": "Procedures",
        "columns": [
            {"id": "Id_Source_Excel", "fields": {"label": "ID source Excel", "type": "Int"}},
            {"id": "Num_Dossier_OSCEAN", "fields": {"label": "N° dossier OSCEAN", "type": "Text"}},
            {"id": "Num_Procedure", "fields": {"label": "N° procédure", "type": "Text"}},
            {"id": "Est_Complement", "fields": {"label": "Complément d'enquête", "type": "Bool"}},
            {"id": "Procedure_Parente", "fields": {"label": "Procédure parente", "type": "Ref:Procedures"}},
            {"id": "Procedures_Jointes", "fields": {"label": "Procédures jointes", "type": "RefList:Procedures"}},
            {"id": "Num_Parquet", "fields": {"label": "N° parquet", "type": "Text"}},
            {"id": "Num_Parquet_Complementaire", "fields": {"label": "N° parquet complémentaire", "type": "Text"}},
            {"id": "Tribunal", "fields": {"label": "Tribunal", "type": "Text"}},
            {"id": "Agent_Enqueteur", "fields": {"label": "Agent enquêteur", "type": "Ref:Referentiel_Agents"}},
            {"id": "Co_Enqueteurs", "fields": {"label": "Co-enquêteurs", "type": "Text"}},
            {"id": "Mis_En_Cause", "fields": {"label": "Mis en cause", "type": "Text"}},
            {"id": "Partie_Civile", "fields": {"label": "Partie civile", "type": "Text"}},
            {"id": "Commune", "fields": {"label": "Commune", "type": "Ref:Referentiel_Communes"}},
            {"id": "Localisation_Objet", "fields": {"label": "Localisation et objet", "type": "Text"}},
            {"id": "Codes_NATINF", "fields": {"label": "Codes NATINF", "type": "Text"}},
            {"id": "Nb_NATINF", "fields": {"label": "Nombre de NATINF", "type": "Int"}},
            {"id": "Libelles_NATINF", "fields": {"label": "Qualifications NATINF", "type": "Text"}},
            {"id": "Theme_PDC", "fields": {"label": "Thématique PDC", "type": "Ref:Referentiel_Themes"}},
            {"id": "Description", "fields": {"label": "Description de la procédure", "type": "Text"}},
            {"id": "Date_Ouverture", "fields": {"label": "Date d'ouverture", "type": "Date"}},
            {"id": "Annee_Ouverture", "fields": {"label": "Année d'ouverture", "type": "Int"}},
            {"id": "Date_Cloture", "fields": {"label": "Date de clôture", "type": "Date"}},
            {"id": "Date_Transmission_Parquet", "fields": {"label": "Date de transmission parquet", "type": "Date"}},
            {"id": "Delai_Investigation_Jours", "fields": {"label": "Délai d'investigation (jours)", "type": "Int"}},
            {"id": "Statut", "fields": {"label": "Statut", "type": "Choice"}},
            {"id": "Echeance_Note", "fields": {"label": "Échéance / Note d'avancement", "type": "Text"}},
            {"id": "Orientation_Parquet", "fields": {"label": "Orientation parquet", "type": "Choice"}},
            {"id": "Orientation_Details", "fields": {"label": "Détails de l'orientation", "type": "Text"}},
            {"id": "Date_Audience", "fields": {"label": "Date d'audience", "type": "Date"}},
            {"id": "Decision_Audience", "fields": {"label": "Décision d'audience", "type": "Text"}},
            {"id": "Source_Maj", "fields": {"label": "Origine et date de mise à jour", "type": "Text"}},
            {"id": "Anomalies_Detectees", "fields": {"label": "Anomalies détectées", "type": "Text"}},
            {"id": "Niveau_Alerte", "fields": {"label": "Niveau d'alerte", "type": "Choice"}},
        ],
    },
    {
        "id": "Evenements_Suivi",
        "columns": [
            {"id": "Procedure", "fields": {"label": "Procédure", "type": "Ref:Procedures"}},
            {"id": "Date_Evenement", "fields": {"label": "Date de l'événement", "type": "Date"}},
            {"id": "Type_Evenement", "fields": {"label": "Type d'événement", "type": "Choice"}},
            {"id": "Auteur", "fields": {"label": "Auteur", "type": "Ref:Referentiel_Agents"}},
            {"id": "Commentaire", "fields": {"label": "Commentaire", "type": "Text"}},
        ],
    },
    {
        "id": "Acces_Gestionnaires",
        "columns": [
            {"id": "Titre", "fields": {"label": "Titre", "type": "Text"}},
            {"id": "Description", "fields": {"label": "Description", "type": "Text"}},
        ],
    },
]


def _est_doc_id_configure(doc_id):
    return bool(doc_id and str(doc_id).strip() and str(doc_id).strip() != DOC_ID_PLACEHOLDER)


def obtenir_ou_creer_espace(api_url, headers, org_id=ORG_ID, workspace_name=WORKSPACE_NAME):
    """Recherche l'espace de travail configuré dans l'organisation ou le crée s'il n'existe pas."""
    r = requests.get(f"{api_url}/orgs/{org_id}/workspaces", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, "liste espaces")
    for ws in r.json():
        if ws.get("name") == workspace_name:
            print(f"Espace de travail existant trouvé : {ws['name']} (id {ws['id']})")
            return ws["id"]

    r_create = requests.post(
        f"{api_url}/orgs/{org_id}/workspaces",
        headers=headers,
        json={"name": workspace_name},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_create, "création espace")
    ws_id = r_create.json()
    print(f"Espace de travail créé : {workspace_name} (id {ws_id})")
    return ws_id


def assurer_document_grist(
    api_url,
    headers,
    doc_id=DOC_ID,
    org_id=ORG_ID,
    workspace_name=WORKSPACE_NAME,
    doc_name=DOC_NAME,
):
    """Retourne le doc_id configuré ou crée le document dans l'espace de travail cible."""
    if _est_doc_id_configure(doc_id):
        return str(doc_id).strip()

    ws_id = obtenir_ou_creer_espace(api_url, headers, org_id=org_id, workspace_name=workspace_name)
    r = requests.get(f"{api_url}/workspaces/{ws_id}", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, "lecture espace")
    for doc in r.json().get("docs", []):
        if doc.get("name") == doc_name:
            print(f"Document existant trouvé : {doc['name']} (id {doc['id']})")
            return doc["id"]

    r_doc = requests.post(
        f"{api_url}/workspaces/{ws_id}/docs",
        headers=headers,
        json={"name": doc_name},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_doc, "création document")
    nouveau_doc_id = r_doc.json()
    print(f"Document créé : {doc_name} (id {nouveau_doc_id})")
    return nouveau_doc_id


def _lister_tables(api_url, headers, doc_id):
    r = requests.get(f"{api_url}/docs/{doc_id}/tables", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, "liste tables")
    tables = {t["id"] for t in r.json().get("tables", []) if t.get("id")}
    # Croise avec _grist_Tables pour détecter les tables masquées sur /tables par ACL.
    r_meta = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    if getattr(r_meta, "status_code", None) == 200:
        for rec in r_meta.json().get("records", []):
            tid = rec.get("fields", {}).get("tableId")
            if tid:
                tables.add(tid)
    return tables


def _masquer_page_table(api_url, headers, doc_id, table_id):
    """Retire du menu latéral la page brute auto-générée d'une table technique."""
    r_tbls = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_tbls, "lecture _grist_Tables")
    table_ref = next(
        (t["id"] for t in r_tbls.json().get("records", []) if t["fields"].get("tableId") == table_id),
        None,
    )
    if not table_ref:
        return
    r_secs = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_secs, "lecture _grist_Views_section")
    view_ids = {
        s["fields"].get("parentId")
        for s in r_secs.json().get("records", [])
        if s["fields"].get("tableRef") == table_ref and s["fields"].get("parentKey") == "record"
    }
    if not view_ids:
        return
    r_pages = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_pages, "lecture _grist_Pages")
    page_ids = [p["id"] for p in r_pages.json().get("records", []) if p["fields"].get("viewRef") in view_ids]
    if page_ids:
        r_del = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/data/delete",
            headers=headers,
            json=page_ids,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_del, "suppression page brute")


def initialiser_classeur(
    api_url=None,
    headers=None,
    doc_id=DOC_ID,
    org_id=ORG_ID,
    workspace_name=WORKSPACE_NAME,
    doc_name=DOC_NAME,
):
    """Crée le document si nécessaire, ajoute les 7 tables métier et initialise Acces_Gestionnaires."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    doc_cible = assurer_document_grist(
        api_url,
        headers,
        doc_id=doc_id,
        org_id=org_id,
        workspace_name=workspace_name,
        doc_name=doc_name,
    )

    existantes = _lister_tables(api_url, headers, doc_cible)
    for table_def in SCHEMA_TABLES:
        tid = table_def["id"]
        if tid in existantes:
            print(f"Table existante conservée : {tid}")
            continue
        print(f"Création de la table : {tid}...")
        r = requests.post(
            f"{api_url}/docs/{doc_cible}/tables",
            headers=headers,
            json={"tables": [table_def]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, f"création table {tid}")
        if tid == "Acces_Gestionnaires":
            _masquer_page_table(api_url, headers, doc_cible, tid)

    r_ag = requests.get(
        f"{api_url}/docs/{doc_cible}/tables/Acces_Gestionnaires/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_ag, "lecture Acces_Gestionnaires")
    if not r_ag.json().get("records"):
        r_post_ag = requests.post(
            f"{api_url}/docs/{doc_cible}/tables/Acces_Gestionnaires/records",
            headers=headers,
            json={"records": [{"fields": {
                "Titre": "Verrou Espace gestionnaires",
                "Description": "Table technique d'accès réservé aux gestionnaires",
            }}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_post_ag, "initialisation Acces_Gestionnaires")
        print("Ligne témoin Acces_Gestionnaires initialisée.")

    existantes = _lister_tables(api_url, headers, doc_cible)
    if "Table1" in existantes and all(t in existantes for t in TABLES_METIER):
        r_t1 = requests.get(
            f"{api_url}/docs/{doc_cible}/tables/Table1/records",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_t1, "lecture Table1")
        if len(r_t1.json().get("records", [])) == 0:
            r_rm = requests.post(
                f"{api_url}/docs/{doc_cible}/apply",
                headers=headers,
                json=[["RemoveTable", "Table1"]],
                timeout=REQUEST_TIMEOUT,
            )
            if getattr(r_rm, "status_code", None) == 404:
                print(
                    "Avertissement : endpoint /apply indisponible (HTTP 404) ; "
                    "Table1 vide conservée et masquée du menu latéral."
                )
            else:
                verifier_reponse_grist(r_rm, "suppression Table1")
                print("Table initiale vide 'Table1' supprimée.")
        else:
            raise RuntimeError("Table1 n'est pas vide : suppression annulée par sécurité.")

    print(f"Schéma Grist vérifié avec succès sur le document {doc_cible}.")
    return doc_cible


if __name__ == "__main__":
    initialiser_classeur()
