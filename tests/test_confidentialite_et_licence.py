# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Tests de conformité de licence (GNU GPL v3 + section 7(b)) et de neutralité
(absence de données locales ou personnelles avant publication GitHub).
"""

import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from widgets.aide_legende_html import generer_widget_aide_legende

RACINE = pathlib.Path(__file__).resolve().parent.parent

CHAINES_INTERDITES = (
    "SD21",
    "sd21",
    "Dijon",
    "Côte-d'Or",
    "Cote-d'Or",
    "apurer_lot1",
    "importer_historique_excel",
    "eTpLruhMCG2J",
    "Suivi procédures SD21",
    "COURTAUT",
    "MEYER",
    "MARACHE",
    "CHAPPA",
    "DIOLOT",
    "CHATEL",
    "CHETTA",
    "FOUTELET",
    "KUZMA",
    "LANIER",
    "VERY",
    "COMMEGRAIN",
    "CUENIN",
    "DERVAUX",
    "GHEERAERT",
    "MILLEY",
)


def test_licence_et_notice_conformes_gplv3():
    """Vérifie la présence de LICENSE, NOTICE (7b), en-têtes SPDX et pied de page d'aide."""
    license_path = RACINE / "LICENSE"
    notice_path = RACINE / "NOTICE"
    assert license_path.exists(), "Fichier LICENSE manquant"
    assert notice_path.exists(), "Fichier NOTICE manquant"

    license_txt = license_path.read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in license_txt
    assert "Version 3" in license_txt

    notice_txt = notice_path.read_text(encoding="utf-8")
    assert "Aguirre MAURIN" in notice_txt
    assert "GPL-3.0-or-later" in notice_txt
    assert "7(b)" in notice_txt
    assert "Registre des procédures — Aguirre MAURIN — Licence GNU GPL v3" in notice_txt

    aide_html = generer_widget_aide_legende()["_html"]
    assert "Registre des procédures — Aguirre MAURIN — Licence GNU GPL v3" in aide_html

    for py_file in sorted(RACINE.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        contenu = py_file.read_text(encoding="utf-8")
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in contenu, (
            f"En-tête SPDX manquant dans {py_file.relative_to(RACINE)}"
        )


def test_absence_totale_mentions_locales_et_personnelles():
    """Scanne tout le dépôt pour garantir l'absence de références locales ou nominatives."""
    extensions_verifiees = {".py", ".md", ".txt", ".json", ".ini", ".yml", ".yaml"}
    violations = []

    for fichier in sorted(RACINE.rglob("*")):
        if not fichier.is_file():
            continue
        if any(p in {"__pycache__", ".pytest_cache", ".git", "sauvegardes_acl"} for p in fichier.parts):
            continue
        if fichier.name == "test_confidentialite_et_licence.py":
            continue
        if fichier.suffix.lower() not in extensions_verifiees and fichier.name not in {"NOTICE", "LICENSE"}:
            continue

        texte = fichier.read_text(encoding="utf-8", errors="ignore")
        rel = fichier.relative_to(RACINE)
        for motif in CHAINES_INTERDITES:
            if motif in texte:
                violations.append(f"{rel} contient '{motif}'")

        for m in re.finditer(r"[\w.+-]+@ofb\.gouv\.fr", texte, re.IGNORECASE):
            if m.group(0).lower() != "aguirre.maurin@ofb.gouv.fr":
                violations.append(f"{rel} contient le courriel réel '{m.group(0)}'")

    cfg_ex = (RACINE / "config_local.example.py").read_text(encoding="utf-8")
    assert 'DEPARTEMENTS = ["21"]' not in cfg_ex
    assert not violations, "Mentions locales détectées :\n" + "\n".join(violations)


def test_qualite_referentiel_themes():
    """Vérifie que referentiels/themes.json ne contient que des thématiques nationales actives et complètes."""
    themes_path = RACINE / "referentiels" / "themes.json"
    themes = json.loads(themes_path.read_text(encoding="utf-8"))
    assert len(themes) > 0
    vus = set()
    for item in themes:
        nom = str(item.get("Theme") or "").strip()
        domaine = str(item.get("Domaine") or "").strip()
        pdc = str(item.get("Plan_Controle") or "").strip()
        assert nom and nom != "#N/A"
        assert not nom.lower().startswith("inactif-")
        assert item.get("Actif") is True
        assert domaine, f"Domaine vide pour la thématique {nom!r}"
        assert pdc, f"Plan_Controle vide pour la thématique {nom!r}"
        assert nom not in vus, f"Doublon détecté dans themes.json : {nom!r}"
        vus.add(nom)
