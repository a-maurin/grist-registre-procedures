# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Configuration REST idempotente des colonnes, choix visuels, liaisons et formules Grist
pour le « Registre des procédures », et synchronisation de Referentiel_Agents.
"""

from collections import defaultdict
import json
import requests

from config import (
    AGENTS_INITIAUX,
    DELAI_GRACE_PARQUET_JOURS,
    DOC_ID,
    EMAILS_GESTIONNAIRES,
    REQUEST_TIMEOUT,
    SERVICE_CODE,
    TRIBUNAL_DEFAUT,
    get_grist_credentials,
    verifier_reponse_grist,
)

CHOIX_STATUT = [
    "En cours d'enquête",
    "À présenter / À transmettre",
    "Clôturée",
    "Transmise parquet",
    "Suite connue",
    "Dessaisie / Transférée",
]

OPTIONS_STATUT = {
    "choiceOptions": {
        "En cours d'enquête": {"fillColor": "#FFF3BF", "textColor": "#8F4F00", "fontBold": True},
        "À présenter / À transmettre": {"fillColor": "#FFE8CC", "textColor": "#B93800", "fontBold": True},
        "Clôturée": {"fillColor": "#E3FAFC", "textColor": "#0B7285", "fontBold": True},
        "Transmise parquet": {"fillColor": "#D0EBFF", "textColor": "#1864AB", "fontBold": True},
        "Suite connue": {"fillColor": "#D3F9D8", "textColor": "#2B8A3E", "fontBold": True},
        "Dessaisie / Transférée": {"fillColor": "#E9ECEF", "textColor": "#495057", "fontBold": False},
    }
}

CHOIX_ORIENTATION = [
    "Transaction pénale",
    "Composition pénale",
    "Ordonnance pénale",
    "CRPC",
    "Poursuite judiciaire",
    "Convocation au tribunal",
    "Rappel à la loi",
    "Classement sans suite",
    "Dessaisissement",
    "Autre",
]

OPTIONS_ORIENTATION = {
    "choiceOptions": {
        "Transaction pénale": {"fillColor": "#D3F9D8", "textColor": "#2B8A3E", "fontBold": True},
        "Composition pénale": {"fillColor": "#D0EBFF", "textColor": "#1864AB", "fontBold": True},
        "Ordonnance pénale": {"fillColor": "#E8EAF6", "textColor": "#283593", "fontBold": True},
        "CRPC": {"fillColor": "#F3D9FA", "textColor": "#862E9C", "fontBold": True},
        "Poursuite judiciaire": {"fillColor": "#FFE3E3", "textColor": "#C92A2A", "fontBold": True},
        "Convocation au tribunal": {"fillColor": "#FFE3E3", "textColor": "#C92A2A", "fontBold": True},
        "Rappel à la loi": {"fillColor": "#FFF3BF", "textColor": "#8F4F00", "fontBold": False},
        "Classement sans suite": {"fillColor": "#E9ECEF", "textColor": "#495057", "fontBold": False},
        "Dessaisissement": {"fillColor": "#F1F5F9", "textColor": "#334155", "fontBold": False},
        "Autre": {"fillColor": "#F1F5F9", "textColor": "#334155", "fontBold": False},
    }
}

CHOIX_TYPE_EVENEMENT = [
    "Retour parquet",
    "Demande de complément",
    "Réunion de traitement",
    "Transmission / Envoi",
    "Audience / Décision",
    "Note de suivi",
]

CHOIX_ROLE = ["Agent", "Gestionnaire"]

OPTIONS_ROLE = {
    "choiceOptions": {
        "Agent": {"fillColor": "#CFD8DC", "textColor": "#000000", "fontBold": False},
        "Gestionnaire": {"fillColor": "#4FC3F7", "textColor": "#000000", "fontBold": True},
    }
}

CHOIX_NIVEAU_ALERTE = ["Critique", "À compléter", "Informatif", "OK"]

OPTIONS_NIVEAU_ALERTE = {
    "choiceOptions": {
        "Critique": {"fillColor": "#FFE3E3", "textColor": "#C92A2A", "fontBold": True},
        "À compléter": {"fillColor": "#FFF3BF", "textColor": "#8F4F00", "fontBold": True},
        "Informatif": {"fillColor": "#E9ECEF", "textColor": "#495057", "fontBold": False},
        "OK": {"fillColor": "#D3F9D8", "textColor": "#2B8A3E", "fontBold": False},
    }
}

FORMULE_EST_CONNECTE = "return True"

FORMULE_AGENT_CONNECTE = """agent = Referentiel_Agents.lookupOne(Email=user.Email)
return agent.id if agent else None"""

FORMULE_NB_NATINF = """codes = [c.strip() for c in str(rec.Codes_NATINF or "").split("_") if c.strip()]
return len(codes)"""

FORMULE_LIBELLES_NATINF = """codes = [c.strip() for c in str(rec.Codes_NATINF or "").split("_") if c.strip()]
lignes = []
for code in codes:
  ref = Referentiel_NATINF.lookupOne(Code_NATINF=code)
  if ref and ref.Qualification:
    lignes.append(f"{code} — {ref.Qualification}")
  else:
    lignes.append(f"{code} (non référencé)")
return "\\n".join(lignes)"""

FORMULE_ANNEE_OUVERTURE = """import re
if rec.Date_Ouverture:
  return rec.Date_Ouverture.year
num = str(rec.Num_Procedure or "").strip()
m = re.search(r"^(?:[A-Z0-9]+-(\\d{4})-|(?:OF|AF|ON)(\\d{4})\\d{4}-)", num)
if m:
  return int(m.group(1) or m.group(2))
return 0"""

FORMULE_DELAI_JOURS = """if not rec.Date_Ouverture or not rec.Date_Cloture:
  return None
return (rec.Date_Cloture - rec.Date_Ouverture).days"""

FORMULE_NIVEAU_ALERTE = """anom = str(rec.Anomalies_Detectees or "")
if "[Critique]" in anom:
  return "Critique"
if "[À compléter]" in anom:
  return "À compléter"
if "[Informatif]" in anom:
  return "Informatif"
return "OK\""""


def construire_formule_anomalies(service_code=SERVICE_CODE, delai_grace=DELAI_GRACE_PARQUET_JOURS):
    """Construit la formule Grist d'anomalies graduées paramétrée par le code service."""
    code_json = json.dumps(str(service_code or "SD00").strip())
    prefixe_json = json.dumps(f"{str(service_code or 'SD00').strip()}-")
    return f"""import datetime
alertes = []
num = (rec.Num_Procedure or "").strip()
if num and len(Procedures.lookupRecords(Num_Procedure=num)) > 1:
  alertes.append("[Critique] Doublon n° procédure")
if num.startswith("SD") and not num.startswith({prefixe_json}):
  alertes.append("[Critique] Préfixe hors " + {code_json})
if rec.Date_Ouverture and rec.Date_Cloture and rec.Date_Cloture < rec.Date_Ouverture:
  alertes.append("[Critique] Date clôture antérieure à ouverture")

codes = [c.strip() for c in str(rec.Codes_NATINF or "").split("_") if c.strip()]
codes_reels = [c for c in codes if c != "99999"]
if codes_reels and any(not Referentiel_NATINF.lookupOne(Code_NATINF=c) for c in codes_reels):
  alertes.append("[Critique] Code NATINF non référencé")

parent = rec.Procedure_Parente if rec.Procedure_Parente else None
oscean = (rec.Num_Dossier_OSCEAN or "").strip()
parent_oscean = (parent.Num_Dossier_OSCEAN or "").strip() if parent else ""
if not oscean and not parent_oscean:
  if rec.Statut == "En cours d'enquête":
    alertes.append("[Informatif] N° dossier OSCEAN à renseigner")
  else:
    alertes.append("[À compléter] N° dossier OSCEAN manquant")

pqt = (rec.Num_Parquet or "").strip()
parent_pqt = (parent.Num_Parquet or "").strip() if parent else ""
pqt_effectif = pqt if pqt else parent_pqt
pqt_manquant = (not pqt_effectif) or (pqt_effectif.lower() == "inconnu")
est_dessaisie = (rec.Statut == "Dessaisie / Transférée" or rec.Orientation_Parquet == "Dessaisissement")
if (rec.Statut == "Transmise parquet" or bool(rec.Date_Transmission_Parquet)) and not est_dessaisie and pqt_manquant:
  d_trans = rec.Date_Transmission_Parquet
  if d_trans:
    d_trans_date = d_trans.date() if isinstance(d_trans, datetime.datetime) else d_trans
    depasse_grace = (datetime.date.today() - d_trans_date).days > {int(delai_grace)}
  else:
    depasse_grace = True
  if depasse_grace:
    alertes.append("[À compléter] N° parquet manquant ou inconnu")

if "99999" in codes:
  alertes.append("[Informatif] Code NATINF non codifié (99999)")

return " | ".join(alertes)"""


FORMULE_ANOMALIES = construire_formule_anomalies()


def _normaliser_recalc_deps(valeur):
    """Encode recalcDeps au format liste Grist ["L", col_ref, ...]."""
    if valeur is None:
        return None
    if isinstance(valeur, (list, tuple)):
        if valeur and valeur[0] == "L":
            return list(valeur)
        return ["L", *valeur]
    return ["L", valeur]


def _construire_definitions_colonnes(
    tables_ref,
    cols_map,
    service_code=SERVICE_CODE,
    tribunal_defaut=TRIBUNAL_DEFAUT,
    delai_grace=DELAI_GRACE_PARQUET_JOURS,
):
    """Construit la liste ordonnée des configurations de colonnes par table."""
    col_nom_agent_id = cols_map[(tables_ref["Referentiel_Agents"], "Nom")]
    col_theme_id = cols_map[(tables_ref["Referentiel_Themes"], "Theme")]
    col_commune_id = cols_map[(tables_ref["Referentiel_Communes"], "Commune")]
    col_num_proc_id = cols_map[(tables_ref["Procedures"], "Num_Procedure")]
    formule_anomalies = construire_formule_anomalies(service_code=service_code, delai_grace=delai_grace)
    formule_tribunal = f"return {json.dumps(str(tribunal_defaut or 'TJ Chef-lieu').strip())}"

    return [
        ("Referentiel_Agents", "Est_Connecte", {
            "untieColIdFromLabel": True,
            "label": "Est connecté",
            "type": "Bool",
            "isFormula": True,
            "formula": FORMULE_EST_CONNECTE,
        }),
        ("Referentiel_Agents", "Actif", {
            "untieColIdFromLabel": True,
            "label": "Agent actif",
            "type": "Bool",
            "isFormula": False,
            "formula": "return True",
            "recalcWhen": 0,
        }),
        ("Referentiel_Agents", "Role", {
            "untieColIdFromLabel": True,
            "label": "Rôle",
            "type": "Choice",
            "isFormula": False,
            "formula": 'return "Agent"',
            "recalcWhen": 0,
            "widgetOptions": json.dumps({
                "widget": "Choice",
                "choices": CHOIX_ROLE,
                "choiceOptions": OPTIONS_ROLE["choiceOptions"],
            }),
        }),
        ("Referentiel_Themes", "Actif", {
            "untieColIdFromLabel": True,
            "label": "Thème actif",
            "type": "Bool",
            "isFormula": False,
            "formula": "return True",
            "recalcWhen": 0,
        }),
        ("Procedures", "Procedure_Parente", {
            "untieColIdFromLabel": True,
            "label": "Procédure parente",
            "visibleCol": col_num_proc_id,
        }),
        ("Procedures", "Procedures_Jointes", {
            "untieColIdFromLabel": True,
            "label": "Procédures jointes",
            "visibleCol": col_num_proc_id,
        }),
        ("Procedures", "Tribunal", {
            "untieColIdFromLabel": True,
            "label": "Tribunal",
            "isFormula": False,
            "formula": formule_tribunal,
            "recalcWhen": 0,
        }),
        ("Procedures", "Agent_Enqueteur", {
            "untieColIdFromLabel": True,
            "label": "Agent enquêteur",
            "visibleCol": col_nom_agent_id,
        }),
        ("Procedures", "Commune", {
            "untieColIdFromLabel": True,
            "label": "Commune",
            "visibleCol": col_commune_id,
        }),
        ("Procedures", "Theme_PDC", {
            "untieColIdFromLabel": True,
            "label": "Thématique PDC",
            "visibleCol": col_theme_id,
        }),
        ("Procedures", "Nb_NATINF", {
            "untieColIdFromLabel": True,
            "label": "Nombre de NATINF",
            "type": "Int",
            "isFormula": True,
            "formula": FORMULE_NB_NATINF,
        }),
        ("Procedures", "Libelles_NATINF", {
            "untieColIdFromLabel": True,
            "label": "Qualifications NATINF",
            "type": "Text",
            "isFormula": True,
            "formula": FORMULE_LIBELLES_NATINF,
        }),
        ("Procedures", "Date_Ouverture", {
            "untieColIdFromLabel": True,
            "label": "Date d'ouverture",
            "widgetOptions": json.dumps({"widget": "Date", "dateFormat": "DD/MM/YYYY"}),
        }),
        ("Procedures", "Annee_Ouverture", {
            "untieColIdFromLabel": True,
            "label": "Année d'ouverture",
            "type": "Int",
            "isFormula": True,
            "formula": FORMULE_ANNEE_OUVERTURE,
        }),
        ("Procedures", "Date_Cloture", {
            "untieColIdFromLabel": True,
            "label": "Date de clôture",
            "widgetOptions": json.dumps({"widget": "Date", "dateFormat": "DD/MM/YYYY"}),
        }),
        ("Procedures", "Date_Transmission_Parquet", {
            "untieColIdFromLabel": True,
            "label": "Date de transmission parquet",
            "widgetOptions": json.dumps({"widget": "Date", "dateFormat": "DD/MM/YYYY"}),
        }),
        ("Procedures", "Delai_Investigation_Jours", {
            "untieColIdFromLabel": True,
            "label": "Délai d'investigation (jours)",
            "type": "Int",
            "isFormula": True,
            "formula": FORMULE_DELAI_JOURS,
        }),
        ("Procedures", "Statut", {
            "untieColIdFromLabel": True,
            "label": "Statut",
            "type": "Choice",
            "widgetOptions": json.dumps({
                "widget": "Choice",
                "choices": CHOIX_STATUT,
                "choiceOptions": OPTIONS_STATUT["choiceOptions"],
            }),
        }),
        ("Procedures", "Orientation_Parquet", {
            "untieColIdFromLabel": True,
            "label": "Orientation parquet",
            "type": "Choice",
            "widgetOptions": json.dumps({
                "widget": "Choice",
                "choices": CHOIX_ORIENTATION,
                "choiceOptions": OPTIONS_ORIENTATION["choiceOptions"],
            }),
        }),
        ("Procedures", "Date_Audience", {
            "untieColIdFromLabel": True,
            "label": "Date d'audience",
            "widgetOptions": json.dumps({"widget": "Date", "dateFormat": "DD/MM/YYYY"}),
        }),
        ("Procedures", "Anomalies_Detectees", {
            "untieColIdFromLabel": True,
            "label": "Anomalies détectées",
            "type": "Text",
            "isFormula": True,
            "formula": formule_anomalies,
        }),
        ("Procedures", "Niveau_Alerte", {
            "untieColIdFromLabel": True,
            "label": "Niveau d'alerte",
            "type": "Choice",
            "isFormula": True,
            "formula": FORMULE_NIVEAU_ALERTE,
            "widgetOptions": json.dumps({
                "widget": "Choice",
                "choices": CHOIX_NIVEAU_ALERTE,
                "choiceOptions": OPTIONS_NIVEAU_ALERTE["choiceOptions"],
            }),
        }),
        ("Evenements_Suivi", "Procedure", {
            "untieColIdFromLabel": True,
            "label": "Procédure",
            "visibleCol": col_num_proc_id,
        }),
        ("Evenements_Suivi", "Date_Evenement", {
            "untieColIdFromLabel": True,
            "label": "Date de l'événement",
            "widgetOptions": json.dumps({"widget": "Date", "dateFormat": "DD/MM/YYYY"}),
        }),
        ("Evenements_Suivi", "Type_Evenement", {
            "untieColIdFromLabel": True,
            "label": "Type d'événement",
            "type": "Choice",
            "widgetOptions": json.dumps({"widget": "Choice", "choices": CHOIX_TYPE_EVENEMENT}),
        }),
        ("Evenements_Suivi", "Auteur", {
            "untieColIdFromLabel": True,
            "label": "Auteur",
            "visibleCol": col_nom_agent_id,
            "isFormula": False,
            "formula": FORMULE_AGENT_CONNECTE,
            "recalcWhen": 0,
        }),
    ]


def _patcher_enregistrements_homogenes(api_url, headers, doc_id, table_id, enregistrements):
    """Regroupe les enregistrements PATCH par ensemble exact de clés fields pour respecter l'invariant Grist."""
    if not enregistrements:
        return 0
    groupes = defaultdict(list)
    for rec in enregistrements:
        cle_schema = tuple(sorted(rec["fields"].keys()))
        groupes[cle_schema].append(rec)

    total = 0
    for lot in groupes.values():
        r = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/records",
            headers=headers,
            json={"records": lot},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, f"PATCH {table_id}")
        total += len(lot)
    return total


def initialiser_agents(api_url, headers, doc_id=DOC_ID):
    """Synchronise de façon idempotente les agents de configuration dans Referentiel_Agents."""
    r = requests.get(
        f"{api_url}/docs/{doc_id}/tables/Referentiel_Agents/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, "lecture Referentiel_Agents")
    existants = r.json().get("records", [])

    par_email = {}
    par_nom_excel = {}
    par_nom = {}
    for rec in existants:
        f = rec["fields"]
        email = (f.get("Email") or "").strip().lower()
        if email:
            par_email[email] = rec
        nom_xl = (f.get("Nom_Excel") or "").strip()
        if nom_xl:
            par_nom_excel[nom_xl] = rec
        nom = (f.get("Nom") or "").strip()
        if nom:
            par_nom[nom] = rec

    emails_gest = {e.strip().lower() for e in EMAILS_GESTIONNAIRES}
    a_creer = []
    a_maj = []

    for agent in AGENTS_INITIAUX:
        email = (agent.get("Email") or "").strip()
        email_norm = email.lower()
        nom = agent["Nom"].strip()
        nom_xl = (agent.get("Nom_Excel") or "").strip()
        trigramme = (agent.get("Trigramme") or "").strip()
        actif = bool(agent.get("Actif", True))

        rec = (
            (par_email.get(email_norm) if email_norm else None)
            or (par_nom_excel.get(nom_xl) if nom_xl else None)
            or par_nom.get(nom)
        )
        if rec is None:
            role_init = "Gestionnaire" if (email_norm and email_norm in emails_gest) else "Agent"
            a_creer.append({
                "fields": {
                    "Nom": nom,
                    "Nom_Excel": nom_xl,
                    "Email": email,
                    "Trigramme": trigramme,
                    "Role": role_init,
                    "Actif": actif,
                }
            })
        else:
            f = rec["fields"]
            patch = {}
            for cle, val in (("Nom", nom), ("Nom_Excel", nom_xl), ("Email", email), ("Trigramme", trigramme), ("Actif", actif)):
                if f.get(cle) != val:
                    patch[cle] = val
            if f.get("Role") not in ("Agent", "Gestionnaire"):
                patch["Role"] = "Gestionnaire" if (email_norm and email_norm in emails_gest) else "Agent"
            if patch:
                a_maj.append({"id": rec["id"], "fields": patch})

    if a_creer:
        r_post = requests.post(
            f"{api_url}/docs/{doc_id}/tables/Referentiel_Agents/records",
            headers=headers,
            json={"records": a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_post, "création agents")
        print(f"{len(a_creer)} fiche(s) agent créée(s) dans Referentiel_Agents.")
    if a_maj:
        nb_maj = _patcher_enregistrements_homogenes(api_url, headers, doc_id, "Referentiel_Agents", a_maj)
        print(f"{nb_maj} fiche(s) agent mise(s) à jour dans Referentiel_Agents.")


def configurer_colonnes(
    api_url=None,
    headers=None,
    doc_id=DOC_ID,
    service_code=SERVICE_CODE,
    tribunal_defaut=TRIBUNAL_DEFAUT,
    delai_grace=DELAI_GRACE_PARQUET_JOURS,
):
    """Applique via REST les options de colonnes, formules et l'annuaire initial."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    r_tables = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_tables, "lecture _grist_Tables")
    tables_ref = {t["fields"]["tableId"]: t["id"] for t in r_tables.json().get("records", [])}

    r_cols = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables_column/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_cols, "lecture _grist_Tables_column")
    cols_map = {
        (c["fields"].get("parentId"), c["fields"].get("colId")): c["id"]
        for c in r_cols.json().get("records", [])
    }

    if (tables_ref["Procedures"], "Niveau_Alerte") not in cols_map:
        r_add = requests.post(
            f"{api_url}/docs/{doc_id}/tables/Procedures/columns",
            headers=headers,
            json={"columns": [{"id": "Niveau_Alerte", "fields": {"label": "Niveau d'alerte", "type": "Choice"}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_add, "ajout colonne Niveau_Alerte")
        r_cols = requests.get(
            f"{api_url}/docs/{doc_id}/tables/_grist_Tables_column/records",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_cols, "relecture _grist_Tables_column")
        cols_map = {
            (c["fields"].get("parentId"), c["fields"].get("colId")): c["id"]
            for c in r_cols.json().get("records", [])
        }

    definitions = _construire_definitions_colonnes(
        tables_ref,
        cols_map,
        service_code=service_code,
        tribunal_defaut=tribunal_defaut,
        delai_grace=delai_grace,
    )
    for table_id, col_id, fields in definitions:
        champs_col = dict(fields)
        recalc_when = champs_col.pop("recalcWhen", None)
        recalc_deps = champs_col.pop("recalcDeps", None)
        if "widgetOptions" in champs_col and not isinstance(champs_col["widgetOptions"], str):
            champs_col["widgetOptions"] = json.dumps(champs_col["widgetOptions"], ensure_ascii=False)

        r_patch = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/columns",
            headers=headers,
            json={"columns": [{"id": col_id, "fields": champs_col}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_patch, f"PATCH colonne {table_id}.{col_id}")
        # Note : Grist renvoie JSON null sur PATCH .../columns ; ne pas lire de corps structuré.

        champs_meta = {}
        if recalc_when is not None:
            champs_meta["recalcWhen"] = recalc_when
        if recalc_deps is not None:
            champs_meta["recalcDeps"] = _normaliser_recalc_deps(recalc_deps)

        if champs_meta:
            col_ref = cols_map[(tables_ref[table_id], col_id)]
            r_meta = requests.patch(
                f"{api_url}/docs/{doc_id}/tables/_grist_Tables_column/records",
                headers=headers,
                json={"records": [{"id": col_ref, "fields": champs_meta}]},
                timeout=REQUEST_TIMEOUT,
            )
            verifier_reponse_grist(r_meta, f"PATCH _grist_Tables_column {table_id}.{col_id}")

    initialiser_agents(api_url, headers, doc_id=doc_id)
    print(f"Toutes les colonnes et formules ont été configurées ({len(definitions)} colonnes).")
    return len(definitions)


if __name__ == "__main__":
    configurer_colonnes()
