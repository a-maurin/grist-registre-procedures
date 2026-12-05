# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Orchestrateur clé en main pour déployer ou mettre à jour le registre des procédures Grist.

Enchaîne de manière idempotente :
1. Création / initialisation du document et des 7 tables (creer_registre_procedures) ;
2. Configuration REST des colonnes, choix, formules et annuaire (configurer_colonnes) ;
3. Peuplement des référentiels NATINF, Thèmes PDC et Communes via geo.api.gouv.fr (peupler_referentiels) ;
4. Insertion optionnelle du jeu de démonstration si Procedures est vide ;
5. Déploiement des 4 vues HTML et masquage des grilles brutes (configurer_vues) ;
6. Sauvegarde et application des règles ACL dynamiques (configurer_droits).
"""

import argparse

from config import DOC_ID, INSERER_DONNEES_DEMO, get_grist_credentials
from configurer_colonnes import configurer_colonnes
from configurer_droits import DOSSIER_SAUVEGARDES, appliquer_regles_acces
from configurer_vues import deployer_vues
from creer_registre_procedures import initialiser_classeur
from peupler_referentiels import inserer_donnees_demo, peupler_referentiels


def deployer_registre(
    doc_id=DOC_ID,
    skip_acl=False,
    sans_communes=False,
    sans_demo=False,
    tolerer_echec_geo=True,
    dossier_sauvegardes=DOSSIER_SAUVEGARDES,
):
    """Déploie intégralement le classeur Grist depuis zéro ou le met à jour sur place."""
    api_url, api_key = get_grist_credentials()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    print("=== [1/6] Initialisation du document et du schéma Grist ===")
    doc_cible = initialiser_classeur(api_url=api_url, headers=headers, doc_id=doc_id)

    print("=== [2/6] Configuration des colonnes, formules et agents ===")
    nb_cols = configurer_colonnes(api_url=api_url, headers=headers, doc_id=doc_cible)

    print("=== [3/6] Peuplement des référentiels NATINF, Thèmes et Communes ===")
    ref_info = peupler_referentiels(
        api_url=api_url,
        headers=headers,
        doc_id=doc_cible,
        inclure_communes=not sans_communes,
        tolerer_echec_geo=tolerer_echec_geo,
    )

    print("=== [4/6] Jeu de démonstration optionnel ===")
    nb_demo = 0
    if INSERER_DONNEES_DEMO and not sans_demo:
        nb_demo = inserer_donnees_demo(api_url=api_url, headers=headers, doc_id=doc_cible)
    else:
        print("Jeu de démonstration désactivé.")

    print("=== [5/6] Déploiement des quatre vues HTML ===")
    vues = deployer_vues(api_url=api_url, headers=headers, doc_id=doc_cible)

    acl_info = None
    if skip_acl:
        print("=== [6/6] Règles ACL ignorées (--skip-acl) ===")
    else:
        print("=== [6/6] Sauvegarde et application des règles ACL ===")
        acl_info = appliquer_regles_acces(
            api_url=api_url,
            headers=headers,
            doc_id=doc_cible,
            dossier_sauvegardes=dossier_sauvegardes,
        )

    print(f"\nDéploiement terminé avec succès sur le document {doc_cible}.")
    return {
        "doc_id": doc_cible,
        "nb_colonnes": nb_cols,
        "referentiels": ref_info,
        "nb_demo": nb_demo,
        "vues": vues,
        "acl": acl_info,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Déploie ou met à jour le registre des procédures Grist.")
    parser.add_argument("--doc-id", default=DOC_ID, help="Identifiant du document Grist cible (optionnel).")
    parser.add_argument("--skip-acl", action="store_true", help="Ne pas appliquer les règles ACL.")
    parser.add_argument("--sans-communes", action="store_true", help="Ne pas interroger geo.api.gouv.fr.")
    parser.add_argument("--sans-demo", action="store_true", help="Ne pas insérer le jeu de démonstration.")
    args = parser.parse_args(argv)
    return deployer_registre(
        doc_id=args.doc_id,
        skip_acl=args.skip_acl,
        sans_communes=args.sans_communes,
        sans_demo=args.sans_demo,
    )


if __name__ == "__main__":
    main()
