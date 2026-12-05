# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Chargeur centralisé de configuration pour le registre des procédures judiciaires Grist.

Ordre de priorité :
1. Valeurs génériques de « config_local.example.py » ;
2. Surcharge par « config_local.py » si présent (sauf si GRIST_USE_EXAMPLE_CONFIG=1) ;
3. Fichier local « .env » (variables manquantes dans os.environ) et variables d'environnement.
"""

import importlib.util
import json
import os
import re
import unicodedata

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DOC_ID_PLACEHOLDER = "REMPLACER_PAR_ID_DOCUMENT"
REQUEST_TIMEOUT = 20


def _charger_module_depuis_chemin(nom_module, chemin_fichier):
    """Charge un module Python à partir d'un chemin explicite."""
    spec = importlib.util.spec_from_file_location(nom_module, chemin_fichier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slugifier_identifiant(texte, defaut="service"):
    """Normalise un libellé en identifiant ASCII sûr (minuscules et underscores)."""
    brut = unicodedata.normalize("NFKD", str(texte or "")).encode("ascii", "ignore").decode("ascii")
    propre = re.sub(r"[^a-zA-Z0-9]+", "_", brut).strip("_").lower()
    return propre or defaut


def normaliser_grist_api_url(url):
    """Normalise l'URL de l'API Grist en retirant les '/' finaux et en ajoutant '/api' si absent."""
    cleaned = str(url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    if not cleaned.endswith("/api"):
        cleaned = f"{cleaned}/api"
    return cleaned


def normaliser_departements(departements):
    """Normalise la liste des codes département en chaînes nettoyées (ex. '01', '2A', '971')."""
    if departements is None:
        return []
    if isinstance(departements, (str, int)):
        brut = [departements]
    else:
        brut = list(departements)
    resultat = []
    vus = set()
    for item in brut:
        code = str(item or "").strip().upper()
        if code and code not in vus:
            vus.add(code)
            resultat.append(code)
    return resultat


def verifier_reponse_grist(resp, contexte=""):
    """Journalise status_code, URL et extrait du corps en cas d'erreur HTTP avant de lever."""
    status = getattr(resp, "status_code", None)
    if isinstance(status, int) and status >= 400:
        corps = (getattr(resp, "text", "") or "").strip()
        extrait = corps[:500] + ("..." if len(corps) > 500 else "")
        url = getattr(resp, "url", "") or ""
        prefixe = f"Erreur API Grist ({contexte}) " if contexte else "Erreur API Grist "
        print(f"{prefixe}[HTTP {status}] {url} : {extrait}")
    resp.raise_for_status()
    return resp


_exemple = _charger_module_depuis_chemin(
    "config_local_example", os.path.join(_BASE_DIR, "config_local.example.py")
)

_CLES_EXPORTEES = (
    "GRIST_API_URL",
    "GRIST_API_KEY",
    "ORG_ID",
    "WORKSPACE_NAME",
    "DOC_NAME",
    "DOC_ID",
    "DOC_URL",
    "SERVICE_NOM",
    "SERVICE_CODE",
    "CSV_PREFIX",
    "TRIBUNAL_DEFAUT",
    "DEPARTEMENTS",
    "EMAIL_PLACEHOLDER",
    "DELAI_GRACE_PARQUET_JOURS",
    "AGENTS_INITIAUX",
    "EMAILS_PROPRIETAIRES",
    "EMAILS_GESTIONNAIRES",
    "INSERER_DONNEES_DEMO",
)


def _charger_dotenv(chemin_env):
    """Charge un fichier .env simple (KEY=VALUE) sans écraser os.environ."""
    if not os.path.exists(chemin_env):
        return
    with open(chemin_env, "r", encoding="utf-8") as fichier:
        for ligne in fichier:
            propre = ligne.strip()
            if not propre or propre.startswith("#") or "=" not in propre:
                continue
            cle, valeur = propre.split("=", 1)
            cle = cle.strip()
            if cle.startswith("export "):
                cle = cle[7:].strip()
            valeur = valeur.strip()
            if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in ("'", '"'):
                valeur = valeur[1:-1]
            if cle:
                os.environ.setdefault(cle, valeur)


_charger_dotenv(os.path.join(_BASE_DIR, ".env"))

_valeurs = {cle: getattr(_exemple, cle) for cle in _CLES_EXPORTEES}

if os.environ.get("GRIST_USE_EXAMPLE_CONFIG") != "1":
    try:
        import config_local as _local

        for cle in _CLES_EXPORTEES:
            if hasattr(_local, cle):
                _valeurs[cle] = getattr(_local, cle)
    except ImportError:
        pass

if os.environ.get("GRIST_API_URL"):
    _valeurs["GRIST_API_URL"] = os.environ["GRIST_API_URL"]
if os.environ.get("GRIST_API_KEY"):
    _valeurs["GRIST_API_KEY"] = os.environ["GRIST_API_KEY"]
if os.environ.get("GRIST_DOC_ID"):
    _valeurs["DOC_ID"] = os.environ["GRIST_DOC_ID"]
if os.environ.get("GRIST_DOC_URL"):
    _valeurs["DOC_URL"] = os.environ["GRIST_DOC_URL"]
if os.environ.get("GRIST_ORG_ID"):
    org_env = os.environ["GRIST_ORG_ID"].strip()
    _valeurs["ORG_ID"] = int(org_env) if org_env.isdigit() else org_env

GRIST_API_URL = normaliser_grist_api_url(_valeurs["GRIST_API_URL"])
GRIST_API_KEY = _valeurs["GRIST_API_KEY"] or ""
ORG_ID = _valeurs["ORG_ID"]
WORKSPACE_NAME = _valeurs["WORKSPACE_NAME"]
DOC_NAME = _valeurs["DOC_NAME"]
DOC_ID = _valeurs["DOC_ID"]
DOC_URL = (_valeurs["DOC_URL"] or "").rstrip("/")
SERVICE_NOM = str(_valeurs["SERVICE_NOM"] or "Mon service").strip()
SERVICE_CODE = str(_valeurs["SERVICE_CODE"] or "SD00").strip()
CSV_PREFIX = slugifier_identifiant(_valeurs["CSV_PREFIX"] or SERVICE_NOM, "service")
TRIBUNAL_DEFAUT = str(_valeurs["TRIBUNAL_DEFAUT"] or "TJ Chef-lieu").strip()
DEPARTEMENTS = normaliser_departements(_valeurs["DEPARTEMENTS"])
EMAIL_PLACEHOLDER = str(_valeurs["EMAIL_PLACEHOLDER"] or "prenom.nom@exemple.fr").strip()
DELAI_GRACE_PARQUET_JOURS = int(_valeurs["DELAI_GRACE_PARQUET_JOURS"])
AGENTS_INITIAUX = list(_valeurs["AGENTS_INITIAUX"] or [])
EMAILS_PROPRIETAIRES = tuple(_valeurs["EMAILS_PROPRIETAIRES"] or ())
EMAILS_GESTIONNAIRES = tuple(_valeurs["EMAILS_GESTIONNAIRES"] or ())
INSERER_DONNEES_DEMO = bool(_valeurs["INSERER_DONNEES_DEMO"])


def get_grist_credentials():
    """Retourne le couple (api_url, api_key) depuis l'environnement, .env ou config_local.py."""
    api_url = normaliser_grist_api_url(os.environ.get("GRIST_API_URL") or GRIST_API_URL)
    api_key = os.environ.get("GRIST_API_KEY") or GRIST_API_KEY
    if api_url and api_key:
        return api_url, api_key

    config_paths = [
        os.path.expanduser("~/.gemini/config/mcp_config.json"),
        os.path.expanduser("~/.gemini/antigravity/mcp_config.json"),
        os.path.expanduser("~/.gemini/antigravity-ide/mcp_config.json"),
        os.path.expanduser("~/.gemini/antigravity-cli/mcp_config.json"),
    ]
    for cp in config_paths:
        if os.path.exists(cp):
            try:
                with open(cp, "r", encoding="utf-8") as fichier:
                    cfg = json.load(fichier)
                env = cfg.get("mcpServers", {}).get("grist", {}).get("env", {})
                if env.get("GRIST_API_URL") and env.get("GRIST_API_KEY"):
                    return normaliser_grist_api_url(env["GRIST_API_URL"]), env["GRIST_API_KEY"]
            except Exception:
                pass

    raise RuntimeError(
        "Identifiants Grist introuvables. Renseignez GRIST_API_URL et GRIST_API_KEY "
        "dans .env, config_local.py ou vos variables d'environnement."
    )
