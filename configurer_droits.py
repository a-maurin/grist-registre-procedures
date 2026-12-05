# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Configuration des droits d'accès granulaires dans Grist (Registre des procédures).

Principes de sécurité appliqués (modèle strict fail-closed) :
1. Verrouillage de la structure (-S) pour tout utilisateur autre que le propriétaire (user.Access == OWNER).
2. Deux rôles métier pilotés dynamiquement par Referentiel_Agents :
   - Propriétaire (user.Access == OWNER) : pleins pouvoirs (+R+U+C+D) sur toutes les tables, y compris s'il ne figure pas dans Referentiel_Agents ;
   - Gestionnaire (user.Access == EDITOR et fiche active avec Role == "Gestionnaire") : pleins pouvoirs (+R+U+C+D) ;
   - Agent (user.Access == EDITOR et fiche active dans Referentiel_Agents) : lecture, création et modification (+R+U+C-D)
     sur Procedures et Evenements_Suivi, sans suppression définitive (-D).
3. Référentiels métier (NATINF, Thèmes, Communes, Agents) en lecture seule pour les agents actifs
   (+R-U-C-D) et modifiables par les gestionnaires et le propriétaire (+R+U+C+D).
4. Table technique Acces_Gestionnaires accessible uniquement au propriétaire et aux gestionnaires actifs.
5. Verrouillage complet (-R-U-C-D) pour tout utilisateur extérieur, anonyme, inactif ou absent de Referentiel_Agents.

Une sauvegarde JSON des règles ACL existantes est enregistrée dans sauvegardes_acl/ avant purge,
avec restauration automatique en cas d'erreur ou manuellement via :
  python3 configurer_droits.py --restaurer <fichier.json>
"""

import json
import os
import sys
from datetime import datetime

import requests

from config import DOC_ID, REQUEST_TIMEOUT, get_grist_credentials, verifier_reponse_grist

DOSSIER_SAUVEGARDES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sauvegardes_acl")

USER_ATTR_AGENT = json.dumps({
    "name": "Agent",
    "tableId": "Referentiel_Agents",
    "lookupColId": "Email",
    "charId": "Email",
})

EST_PROPRIETAIRE = "user.Access == OWNER"
EST_GESTIONNAIRE = '(user.Access == OWNER or (user.Access == EDITOR and user.Agent and user.Agent.Role == "Gestionnaire" and user.Agent.Actif))'
EST_AGENT = "(user.Access == OWNER or (user.Access == EDITOR and user.Agent and user.Agent.Actif))"
EST_LIGNE_UTILISATEUR = f"({EST_GESTIONNAIRE} or {EST_AGENT}) and rec.Email == user.Email"

RESSOURCES_ACL = [
    {"tableId": "*", "colIds": "*"},
    {"tableId": "Referentiel_Agents", "colIds": "Est_Connecte"},
    {"tableId": "Referentiel_Agents", "colIds": "*"},
    {"tableId": "Acces_Gestionnaires", "colIds": "*"},
    {"tableId": "Procedures", "colIds": "*"},
    {"tableId": "Evenements_Suivi", "colIds": "*"},
    {"tableId": "Referentiel_NATINF", "colIds": "*"},
    {"tableId": "Referentiel_Themes", "colIds": "*"},
    {"tableId": "Referentiel_Communes", "colIds": "*"},
]

CHAMPS_RESSOURCE = ("tableId", "colIds")
CHAMPS_REGLE = ("resource", "permissionsText", "aclFormula", "rulePos", "userAttributes", "memo")


def _lire_table(api_url, headers, doc_id, table):
    r = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{table}/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, f"GET {table}")
    return r.json().get("records", [])


def _supprimer_lignes(api_url, headers, doc_id, table, ids):
    if ids:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/{table}/data/delete",
            headers=headers,
            json=ids,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, f"DELETE {table}")


def sauvegarder_regles(api_url, headers, doc_id=DOC_ID, dossier_sauvegardes=DOSSIER_SAUVEGARDES):
    """Écrit les ressources et règles ACL actuelles dans un fichier JSON horodaté."""
    os.makedirs(dossier_sauvegardes, exist_ok=True)
    chemin = os.path.join(
        dossier_sauvegardes, f"acl_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    contenu = {
        table: _lire_table(api_url, headers, doc_id, table)
        for table in ("_grist_ACLResources", "_grist_ACLRules")
    }
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)
    print(f"Sauvegarde des règles ACL : {chemin}")
    return chemin


def purger_anciennes_regles(api_url, headers, doc_id=DOC_ID):
    """Supprime les ressources et règles personnalisées (id > 1)."""
    rule_ids = [rec["id"] for rec in _lire_table(api_url, headers, doc_id, "_grist_ACLRules") if rec["id"] > 1]
    print(f"Purge de {len(rule_ids)} ancienne(s) règle(s)...")
    _supprimer_lignes(api_url, headers, doc_id, "_grist_ACLRules", rule_ids)

    res_ids = [rec["id"] for rec in _lire_table(api_url, headers, doc_id, "_grist_ACLResources") if rec["id"] > 1]
    print(f"Purge de {len(res_ids)} ancienne(s) ressource(s)...")
    _supprimer_lignes(api_url, headers, doc_id, "_grist_ACLResources", res_ids)


def restaurer_regles(api_url, headers, chemin, doc_id=DOC_ID):
    """Restaure un fichier de sauvegarde JSON dans le document Grist."""
    with open(chemin, "r", encoding="utf-8") as f:
        sauvegarde = json.load(f)
    purger_anciennes_regles(api_url, headers, doc_id=doc_id)

    r_tbls = requests.get(f"{api_url}/docs/{doc_id}/tables", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r_tbls, "liste tables restauration")
    tables_existantes = {t["id"] for t in r_tbls.json().get("tables", [])}

    anciennes_res = [
        r for r in sauvegarde["_grist_ACLResources"]
        if r["id"] > 1 and (
            r["fields"].get("tableId") == "*" or r["fields"].get("tableId") in tables_existantes
        )
    ]
    correspondance = {1: 1}
    if anciennes_res:
        r = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLResources/records",
            headers=headers,
            json={"records": [{"fields": {k: a["fields"][k] for k in CHAMPS_RESSOURCE}} for a in anciennes_res]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r, "restauration _grist_ACLResources")
        for ancienne, nouvelle in zip(anciennes_res, r.json()["records"]):
            correspondance[ancienne["id"]] = nouvelle["id"]

    anciennes_regles = [
        r for r in sauvegarde["_grist_ACLRules"]
        if r["id"] > 1 and r["fields"].get("resource") in correspondance
    ]
    if anciennes_regles:
        records = []
        for a in anciennes_regles:
            champs = {k: a["fields"].get(k) for k in CHAMPS_REGLE}
            if champs.get("userAttributes") is None:
                champs.pop("userAttributes", None)
            champs["resource"] = correspondance[champs["resource"]]
            champs["permissions"] = 0
            champs["principals"] = ""
            records.append({"fields": champs})
        r_post = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
            headers=headers,
            json={"records": records},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_post, "restauration _grist_ACLRules")
    print(f"Règles ACL restaurées depuis {chemin}.")


def _regle(resource, permissions, formule, memo, user_attributes=""):
    regle = {
        "resource": resource,
        "permissions": 0,
        "permissionsText": permissions,
        "principals": "",
        "aclFormula": formule,
        "memo": memo,
    }
    if user_attributes:
        regle["userAttributes"] = user_attributes
    return regle


def construire_regles(ids):
    """Retourne la liste ordonnée des règles ACL ; rulePos suit l'ordre de la liste."""
    (
        res_all,
        res_ref_connecte,
        res_ref_agents,
        res_acces_gest,
        res_procedures,
        res_evenements,
        res_natinf,
        res_themes,
        res_communes,
    ) = ids

    regles = [
        _regle(
            res_all,
            "",
            "",
            "Attribut utilisateur Agent (lien Referentiel_Agents par Email)",
            user_attributes=USER_ATTR_AGENT,
        ),
        _regle(res_all, "-S", f"not ({EST_PROPRIETAIRE})", "Structure du classeur réservée aux propriétaires"),

        _regle(res_ref_connecte, "+R-U", EST_LIGNE_UTILISATEUR, "Identification de session sur sa propre ligne"),
        _regle(res_ref_connecte, "-R-U", "", "Masquage de Est_Connecte sur les autres lignes"),

        _regle(res_ref_agents, "+R+U+C+D", EST_GESTIONNAIRE, "Gestion annuaire réservée aux gestionnaires"),
        _regle(res_ref_agents, "+R-U-C-D", EST_AGENT, "Consultation annuaire pour les agents du service"),
        _regle(res_ref_agents, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),

        _regle(res_acces_gest, "+R+U+C+D", EST_GESTIONNAIRE, "Table technique réservée aux gestionnaires"),
        _regle(res_acces_gest, "-R-U-C-D", "", "Accès refusé aux non-gestionnaires"),

        _regle(res_procedures, "+R+U+C+D", EST_GESTIONNAIRE, "Pleins pouvoirs et suppression réservés aux gestionnaires"),
        _regle(res_procedures, "+R+U+C-D", EST_AGENT, "Lecture, création et édition du registre pour les agents du service"),
        _regle(res_procedures, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),

        _regle(res_evenements, "+R+U+C+D", EST_GESTIONNAIRE, "Pleins pouvoirs et suppression sur le suivi réservés aux gestionnaires"),
        _regle(res_evenements, "+R+U+C-D", EST_AGENT, "Lecture, création et édition des événements de suivi pour les agents"),
        _regle(res_evenements, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),

        _regle(res_natinf, "+R+U+C+D", EST_GESTIONNAIRE, "Mise à jour du référentiel NATINF réservée aux gestionnaires"),
        _regle(res_natinf, "+R-U-C-D", EST_AGENT, "Consultation NATINF pour les agents"),
        _regle(res_natinf, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),

        _regle(res_themes, "+R+U+C+D", EST_GESTIONNAIRE, "Mise à jour des thématiques réservée aux gestionnaires"),
        _regle(res_themes, "+R-U-C-D", EST_AGENT, "Consultation des thématiques pour les agents"),
        _regle(res_themes, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),

        _regle(res_communes, "+R+U+C+D", EST_GESTIONNAIRE, "Mise à jour des communes réservée aux gestionnaires"),
        _regle(res_communes, "+R-U-C-D", EST_AGENT, "Consultation des communes pour les agents"),
        _regle(res_communes, "-R-U-C-D", "", "Accès refusé aux tiers et anonymes"),
    ]
    for position, regle in enumerate(regles, start=1):
        regle["rulePos"] = float(position)
    return regles


def diagnostiquer_acces_document(api_url, headers, doc_id=DOC_ID):
    """Compare les agents actifs de Referentiel_Agents avec les accès effectifs sur le document."""
    r_acc = requests.get(f"{api_url}/docs/{doc_id}/access", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r_acc, "lecture accès document")
    users = r_acc.json().get("users", [])
    acces_par_email = {
        (u.get("email") or "").strip().lower(): (u.get("access") or u.get("parentAccess") or "")
        for u in users
        if u.get("email")
    }

    agents = _lire_table(api_url, headers, doc_id, "Referentiel_Agents")
    avec_acces = []
    sans_acces = []
    for rec in agents:
        f = rec["fields"]
        if not f.get("Actif"):
            continue
        email = (f.get("Email") or "").strip().lower()
        nom = f.get("Nom") or ""
        role_metier = f.get("Role") or "Agent"
        acces_doc = acces_par_email.get(email, "")
        if acces_doc in ("owners", "editors"):
            avec_acces.append((nom, email, acces_doc, role_metier))
        else:
            sans_acces.append((nom, email, acces_doc or "aucun", role_metier))

    print("\n=== Diagnostic des accès Grist sur le document ===")
    print(f"Agents actifs avec accès éditeur/propriétaire ({len(avec_acces)}) :")
    for nom, email, acc, role in avec_acces:
        print(f"  - {nom} ({email}) : accès Grist={acc}, rôle métier={role}")
    print(f"Agents actifs à inviter en Éditeur ({len(sans_acces)}) :")
    for nom, email, acc, role in sans_acces:
        print(f"  - {nom} ({email}) : accès Grist={acc}, rôle métier={role}")
    return {"avec_acces": avec_acces, "sans_acces": sans_acces}


def appliquer_regles_acces(
    api_url=None,
    headers=None,
    doc_id=DOC_ID,
    dossier_sauvegardes=DOSSIER_SAUVEGARDES,
):
    """Sauvegarde les ACL existantes, applique les nouvelles règles et vérifie les accès."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    print("=== Étape 1 : Sauvegarde et purge des anciennes règles ACL ===")
    sauvegarde = sauvegarder_regles(api_url, headers, doc_id=doc_id, dossier_sauvegardes=dossier_sauvegardes)
    purger_anciennes_regles(api_url, headers, doc_id=doc_id)

    try:
        print("=== Étape 2 : Création des ressources ACL ===")
        r_res = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLResources/records",
            headers=headers,
            json={"records": [{"fields": res} for res in RESSOURCES_ACL]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_res, "création ressources ACL")
        ids = [r["id"] for r in r_res.json()["records"]]
        print(f"{len(ids)} ressource(s) ACL créée(s).")

        print("=== Étape 3 : Injection des règles ACL ===")
        regles = construire_regles(ids)
        r_rules = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
            headers=headers,
            json={"records": [{"fields": regle} for regle in regles]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_rules, "injection règles ACL")
        nb_rules = len(r_rules.json()["records"])
        print(f"{nb_rules} règle(s) ACL injectée(s) avec succès.")
    except Exception:
        print("Échec lors de l'injection ACL : restauration de la sauvegarde.")
        restaurer_regles(api_url, headers, sauvegarde, doc_id=doc_id)
        raise

    diag = diagnostiquer_acces_document(api_url, headers, doc_id=doc_id)
    return {"sauvegarde": sauvegarde, "nb_ressources": len(ids), "nb_regles": nb_rules, "diagnostic": diag}


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--restaurer":
        url, cle = get_grist_credentials()
        hdrs = {"Authorization": f"Bearer {cle}", "Content-Type": "application/json"}
        restaurer_regles(url, hdrs, sys.argv[2], doc_id=DOC_ID)
    else:
        appliquer_regles_acces()
