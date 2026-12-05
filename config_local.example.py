# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Modèle de configuration locale pour le registre des procédures judiciaires Grist.

Copiez ce fichier vers « config_local.py » (ignoré par Git) et adaptez les valeurs
à votre instance Grist et à votre service avant d'exécuter « python3 deployer_registre.py ».
"""

# Paramètres de connexion à l'API Grist (peuvent aussi être fournis par .env ou l'environnement)
GRIST_API_URL = "https://grist.exemple.fr/api"
GRIST_API_KEY = ""

# Identification de l'organisation, de l'espace de travail et du document Grist
# Si DOC_ID est laissé vide ou au marqueur d'exemple, creer_registre_procedures.py
# crée le document automatiquement dans l'espace de travail configuré.
ORG_ID = 0
WORKSPACE_NAME = "Procédures"
DOC_NAME = "Registre des procédures"
DOC_ID = "REMPLACER_PAR_ID_DOCUMENT"
DOC_URL = "https://grist.exemple.fr/o/mon-service/XXXXXXXXXXXX/Registre-des-procedures"

# Identité du service, numérotation et juridiction par défaut
SERVICE_NOM = "Mon service"
SERVICE_CODE = "SD00"
CSV_PREFIX = "mon_service"
TRIBUNAL_DEFAUT = "TJ Chef-lieu"

# Département(s) couvert(s) en chaînes de caractères (ex. ["01"], ["2A", "2B"], ["971"])
# Utilisé pour peupler Referentiel_Communes via geo.api.gouv.fr.
DEPARTEMENTS = ["01"]

EMAIL_PLACEHOLDER = "prenom.nom@exemple.fr"
DELAI_GRACE_PARQUET_JOURS = 45

# Annuaire initial importé dans Referentiel_Agents lors du déploiement
AGENTS_INITIAUX = [
    {"Nom": "Alice MARTIN", "Nom_Excel": "MARTIN Alice", "Email": "alice.martin@exemple.fr", "Trigramme": "AM", "Actif": True},
    {"Nom": "Bob DUPONT", "Nom_Excel": "DUPONT Bob", "Email": "bob.dupont@exemple.fr", "Trigramme": "BD", "Actif": True},
    {"Nom": "Claire BERNARD", "Nom_Excel": "BERNARD Claire", "Email": "claire.bernard@exemple.fr", "Trigramme": "CB", "Actif": True},
    {"Nom": "David LEROY", "Nom_Excel": "LEROY David", "Email": "david.leroy@exemple.fr", "Trigramme": "DL", "Actif": True},
    {"Nom": "Emma MOREAU", "Nom_Excel": "MOREAU Emma", "Email": "emma.moreau@exemple.fr", "Trigramme": "EM", "Actif": True},
    {"Nom": "Henri ANCIEN", "Nom_Excel": "ANCIEN Henri", "Email": "", "Trigramme": "", "Actif": False},
]

# Périmètres initiaux des rôles (le rôle Gestionnaire devient ensuite dynamique via Referentiel_Agents.Role)
EMAILS_PROPRIETAIRES = (
    "alice.martin@exemple.fr",
)
EMAILS_GESTIONNAIRES = (
    "alice.martin@exemple.fr",
)

# Insérer un jeu de démonstration fictif lors de la première initialisation (Procedures vide)
INSERER_DONNEES_DEMO = True
