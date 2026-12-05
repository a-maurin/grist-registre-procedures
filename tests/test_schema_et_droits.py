# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Tests unitaires hors ligne pour le schéma Grist, les formules paramétrées
et les règles ACL.
"""

import ast
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
import configurer_colonnes as cc
import configurer_droits as cd
import creer_registre_procedures as crp


def _compiler_formule_grist(code_formule):
    """Enveloppe une formule Grist dans une fonction Python et vérifie sa syntaxe AST."""
    indente = "\n".join(f"    {ligne}" for ligne in code_formule.splitlines())
    source = (
        "def _formule_test(rec, user, Procedures, Referentiel_Agents, Referentiel_NATINF):\n"
        f"{indente}\n"
    )
    return ast.parse(source)


def test_configuration_exemple_sans_donnees_reelles():
    """Vérifie l'isolation de la configuration exemple lors des tests hors ligne."""
    if os.environ.get("GRIST_USE_EXAMPLE_CONFIG") == "1":
        assert config.ORG_ID == 0
        assert config.SERVICE_NOM == "Mon service"
        assert config.SERVICE_CODE == "SD00"
        assert config.TRIBUNAL_DEFAUT == "TJ Chef-lieu"
        assert config.DEPARTEMENTS == ["01"]
        assert not config.GRIST_API_KEY
        for ag in config.AGENTS_INITIAUX:
            assert "@ofb.gouv.fr" not in ag["Email"]


def test_normaliser_departements_chaines():
    """Vérifie la prise en charge des départements en chaînes (01, 2A, 2B, 971-976)."""
    assert config.normaliser_departements(["01", "2a", "2B", "971", "976", "01"]) == [
        "01", "2A", "2B", "971", "976"
    ]
    assert config.normaliser_departements("2b") == ["2B"]
    assert config.normaliser_departements([]) == []


def test_schema_tables_et_colonnes():
    """Vérifie la structure complète des 7 tables du modèle Grist."""
    par_table = {t["id"]: {c["id"]: c["fields"] for c in t["columns"]} for t in crp.SCHEMA_TABLES}
    attendues = {
        "Referentiel_Agents",
        "Referentiel_NATINF",
        "Referentiel_Themes",
        "Referentiel_Communes",
        "Procedures",
        "Evenements_Suivi",
        "Acces_Gestionnaires",
    }
    assert set(par_table.keys()) == attendues

    proc_cols = par_table["Procedures"]
    for col in (
        "Id_Source_Excel", "Num_Dossier_OSCEAN", "Num_Procedure", "Est_Complement",
        "Procedure_Parente", "Procedures_Jointes", "Num_Parquet", "Num_Parquet_Complementaire",
        "Tribunal", "Agent_Enqueteur", "Co_Enqueteurs", "Mis_En_Cause", "Partie_Civile",
        "Commune", "Localisation_Objet", "Codes_NATINF", "Nb_NATINF", "Libelles_NATINF",
        "Theme_PDC", "Description", "Date_Ouverture", "Annee_Ouverture", "Date_Cloture",
        "Date_Transmission_Parquet", "Delai_Investigation_Jours", "Statut", "Echeance_Note",
        "Orientation_Parquet", "Orientation_Details", "Date_Audience", "Decision_Audience",
        "Source_Maj", "Anomalies_Detectees", "Niveau_Alerte",
    ):
        assert col in proc_cols

    assert proc_cols["Procedure_Parente"]["type"] == "Ref:Procedures"
    assert proc_cols["Procedures_Jointes"]["type"] == "RefList:Procedures"
    assert proc_cols["Agent_Enqueteur"]["type"] == "Ref:Referentiel_Agents"
    assert proc_cols["Commune"]["type"] == "Ref:Referentiel_Communes"
    assert proc_cols["Theme_PDC"]["type"] == "Ref:Referentiel_Themes"


def test_formules_grist_syntaxe_et_choix():
    """Vérifie la validité syntaxique de chaque formule Python et la cohérence des choix."""
    for formule in (
        cc.FORMULE_EST_CONNECTE,
        cc.FORMULE_AGENT_CONNECTE,
        cc.FORMULE_NB_NATINF,
        cc.FORMULE_LIBELLES_NATINF,
        cc.FORMULE_ANNEE_OUVERTURE,
        cc.FORMULE_DELAI_JOURS,
        cc.FORMULE_ANOMALIES,
        cc.FORMULE_NIVEAU_ALERTE,
        cc.construire_formule_anomalies(service_code="SD99", delai_grace=30),
    ):
        _compiler_formule_grist(formule)

    assert config.DELAI_GRACE_PARQUET_JOURS == 45
    assert set(cc.CHOIX_STATUT) == set(cc.OPTIONS_STATUT["choiceOptions"].keys())
    assert set(cc.CHOIX_ORIENTATION) == set(cc.OPTIONS_ORIENTATION["choiceOptions"].keys())
    assert set(cc.CHOIX_ROLE) == set(cc.OPTIONS_ROLE["choiceOptions"].keys())
    assert set(cc.CHOIX_NIVEAU_ALERTE) == set(cc.OPTIONS_NIVEAU_ALERTE["choiceOptions"].keys())
    assert "Retour parquet" in cc.CHOIX_TYPE_EVENEMENT


def test_regles_acl_conformite_et_ordre():
    """Vérifie le modèle de droits ACL (sans emails en dur, double verrouillage gestionnaires)."""
    ids = list(range(10, 10 + len(cd.RESSOURCES_ACL)))
    regles = cd.construire_regles(ids)

    assert [r["rulePos"] for r in regles] == [float(i) for i in range(1, len(regles) + 1)]
    assert regles[0]["userAttributes"] == cd.USER_ATTR_AGENT
    assert "@ofb.gouv.fr" not in str(regles)
    assert "OWNER" in cd.EST_GESTIONNAIRE
    assert "OWNER" in cd.EST_AGENT

    # Règle structure (-S) réservée à OWNER
    assert any(r["permissionsText"] == "-S" and "OWNER" in r["aclFormula"] for r in regles)

    # Procedures (ressource index 4 -> id 14) : agent +R+U+C-D, gestionnaire +R+U+C+D
    res_proc_id = ids[4]
    regles_proc = [r for r in regles if r["resource"] == res_proc_id]
    assert [r["permissionsText"] for r in regles_proc] == ["+R+U+C+D", "+R+U+C-D", "-R-U-C-D"]

    # Acces_Gestionnaires (ressource index 3 -> id 13) : uniquement gestionnaire (-R-U-C-D sinon)
    res_ges_id = ids[3]
    regles_ges = [r for r in regles if r["resource"] == res_ges_id]
    assert [r["permissionsText"] for r in regles_ges] == ["+R+U+C+D", "-R-U-C-D"]


def _eval_formules_alertes(rec_attrs, all_records=None, known_natinf=None, service_code="SD00"):
    """Exécute réellement la formule d'anomalies puis FORMULE_NIVEAU_ALERTE en Python pur."""
    class _Rec:
        def __init__(self, **kw):
            self.Num_Procedure = ""
            self.Num_Dossier_OSCEAN = ""
            self.Num_Parquet = ""
            self.Date_Ouverture = None
            self.Date_Cloture = None
            self.Date_Transmission_Parquet = None
            self.Codes_NATINF = ""
            self.Statut = "En cours d'enquête"
            self.Orientation_Parquet = ""
            self.Procedure_Parente = None
            self.Anomalies_Detectees = ""
            for k, v in kw.items():
                setattr(self, k, v)

    class _ProcTable:
        def __init__(self, rows):
            self._rows = rows

        def lookupRecords(self, Num_Procedure=""):
            return [r for r in self._rows if r.Num_Procedure == Num_Procedure]

    class _NatinfTable:
        def __init__(self, codes):
            self._codes = set(codes)

        def lookupOne(self, Code_NATINF=""):
            return {"Code_NATINF": Code_NATINF} if Code_NATINF in self._codes else None

    rec = _Rec(**rec_attrs)
    rows = [_Rec(**r) for r in (all_records or [rec_attrs])]
    formule = cc.construire_formule_anomalies(service_code=service_code, delai_grace=45)
    ns = {}
    exec(
        "def _calc_anom(rec, Procedures, Referentiel_NATINF):\n"
        + "\n".join("    " + l for l in formule.splitlines())
        + "\n",
        ns,
    )
    exec(
        "def _calc_niv(rec):\n"
        + "\n".join("    " + l for l in cc.FORMULE_NIVEAU_ALERTE.splitlines())
        + "\n",
        ns,
    )
    anom = ns["_calc_anom"](rec, _ProcTable(rows), _NatinfTable(known_natinf or {"10415", "35582"}))
    rec.Anomalies_Detectees = anom
    niv = ns["_calc_niv"](rec)
    return anom, niv


def test_formule_anomalies_graduees_et_niveau():
    """Vérifie la graduation Critique / À compléter / Informatif / OK avec code service paramétré."""
    aujourd_hui = datetime.date.today()

    anom, niv = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0001",
        "Num_Dossier_OSCEAN": "OF20260101-1",
        "Codes_NATINF": "10415_35582",
        "Date_Ouverture": datetime.date(2026, 1, 1),
        "Date_Cloture": datetime.date(2026, 1, 10),
        "Statut": "Clôturée",
    })
    assert anom == "" and niv == "OK"

    _, niv_dup = _eval_formules_alertes(
        {"Num_Procedure": "SD00-2026-PJ-0001", "Num_Dossier_OSCEAN": "OF1"},
        all_records=[{"Num_Procedure": "SD00-2026-PJ-0001"}, {"Num_Procedure": "SD00-2026-PJ-0001"}],
    )
    assert niv_dup == "Critique"

    anom_autre, niv_autre = _eval_formules_alertes({
        "Num_Procedure": "SD99-2026-PJ-0031",
        "Num_Dossier_OSCEAN": "OF1",
    })
    assert "[Critique] Préfixe hors SD00" in anom_autre and niv_autre == "Critique"

    anom_dt, niv_dt = _eval_formules_alertes({
        "Num_Procedure": "SD00-2023-PJ-0035",
        "Num_Dossier_OSCEAN": "OF1",
        "Date_Ouverture": datetime.date(2023, 9, 30),
        "Date_Cloture": datetime.date(2023, 9, 25),
        "Statut": "Clôturée",
    })
    assert "[Critique] Date clôture antérieure à ouverture" in anom_dt and niv_dt == "Critique"

    anom_nat, niv_nat = _eval_formules_alertes({
        "Num_Procedure": "SD00-2025-PJ-0001",
        "Num_Dossier_OSCEAN": "OF1",
        "Codes_NATINF": "99998",
    })
    assert "[Critique] Code NATINF non référencé" in anom_nat and niv_nat == "Critique"

    anom_99999, niv_99999 = _eval_formules_alertes({
        "Num_Procedure": "SD00-2020-PJ-0001",
        "Num_Dossier_OSCEAN": "OF1",
        "Codes_NATINF": "99999",
        "Statut": "Clôturée",
    })
    assert "[Informatif] Code NATINF non codifié (99999)" in anom_99999 and niv_99999 == "Informatif"

    anom_osc_encours, niv_osc_encours = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0099",
        "Num_Dossier_OSCEAN": "",
        "Statut": "En cours d'enquête",
    })
    assert "[Informatif] N° dossier OSCEAN à renseigner" in anom_osc_encours and niv_osc_encours == "Informatif"

    anom_osc_clot, niv_osc_clot = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0099",
        "Num_Dossier_OSCEAN": "",
        "Statut": "Clôturée",
    })
    assert "[À compléter] N° dossier OSCEAN manquant" in anom_osc_clot and niv_osc_clot == "À compléter"

    class _Parent:
        Num_Dossier_OSCEAN = "OF20220518-79"
        Num_Parquet = "25009/02"

    anom_parent, niv_parent = _eval_formules_alertes({
        "Num_Procedure": "OF20220518-79-Complément-2",
        "Num_Dossier_OSCEAN": "",
        "Num_Parquet": "",
        "Statut": "Transmise parquet",
        "Date_Transmission_Parquet": datetime.date(2025, 1, 1),
        "Procedure_Parente": _Parent(),
    })
    assert anom_parent == "" and niv_parent == "OK"

    anom_grace, niv_grace = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0044",
        "Num_Dossier_OSCEAN": "OF1",
        "Statut": "Transmise parquet",
        "Date_Transmission_Parquet": aujourd_hui - datetime.timedelta(days=10),
    })
    assert anom_grace == "" and niv_grace == "OK"

    anom_retard, niv_retard = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0002",
        "Num_Dossier_OSCEAN": "OF1",
        "Statut": "Transmise parquet",
        "Date_Transmission_Parquet": aujourd_hui - datetime.timedelta(days=60),
    })
    assert "[À compléter] N° parquet manquant ou inconnu" in anom_retard and niv_retard == "À compléter"

    anom_dess, niv_dess = _eval_formules_alertes({
        "Num_Procedure": "SD00-2026-PJ-0007",
        "Num_Dossier_OSCEAN": "OF1",
        "Statut": "Dessaisie / Transférée",
        "Orientation_Parquet": "Dessaisissement",
        "Date_Transmission_Parquet": datetime.date(2026, 4, 23),
    })
    assert anom_dess == "" and niv_dess == "OK"


def _resoudre_permission_acl(regles, resource_id, access, agent):
    """Évalue les formules ACL dans l'ordre Grist et renvoie le premier permissionsText applicable."""
    class _Agent:
        def __init__(self, role, actif):
            self.Role = role
            self.Actif = actif

    class _User:
        def __init__(self, acc, ag):
            self.Access = acc
            self.Email = "utilisateur@exemple.fr"
            self.Agent = _Agent(*ag) if ag is not None else None

    class _Rec:
        Email = "autre@exemple.fr"

    env = {
        "OWNER": "owners",
        "EDITOR": "editors",
        "VIEWER": "viewers",
        "user": _User(access, agent),
        "rec": _Rec(),
    }
    for regle in regles:
        if regle["resource"] != resource_id or not regle["permissionsText"]:
            continue
        formule = regle["aclFormula"]
        if not formule or eval(formule, {"__builtins__": {}}, env):
            return regle["permissionsText"]
    return None


def test_evaluation_acl_owner_gestionnaire_agent_inactif_et_exterieur():
    """Vérifie le modèle fail-closed ACL sur Acces_Gestionnaires et les 6 autres tables métier."""
    ids = list(range(10, 10 + len(cd.RESSOURCES_ACL)))
    regles = cd.construire_regles(ids)
    res_par_table = {
        (r["tableId"], r["colIds"]): idx
        for r, idx in zip(cd.RESSOURCES_ACL, ids)
    }
    toutes_tables = (
        "Acces_Gestionnaires",
        "Referentiel_Agents",
        "Procedures",
        "Evenements_Suivi",
        "Referentiel_NATINF",
        "Referentiel_Themes",
        "Referentiel_Communes",
    )

    # 1. OWNER hors Referentiel_Agents : pleins pouvoirs partout et structure non bloquée
    assert _resoudre_permission_acl(regles, res_par_table[("*", "*")], "owners", None) is None
    for tbl in toutes_tables:
        assert _resoudre_permission_acl(regles, res_par_table[(tbl, "*")], "owners", None) == "+R+U+C+D"

    # 2. EDITOR gestionnaire actif : pleins pouvoirs partout, structure verrouillée (-S)
    assert _resoudre_permission_acl(regles, res_par_table[("*", "*")], "editors", ("Gestionnaire", True)) == "-S"
    for tbl in toutes_tables:
        assert _resoudre_permission_acl(
            regles, res_par_table[(tbl, "*")], "editors", ("Gestionnaire", True)
        ) == "+R+U+C+D"

    # 3. EDITOR agent actif : bloqué sur Acces_Gestionnaires, +R+U+C-D sur suivi, lecture seule sur référentiels
    assert _resoudre_permission_acl(
        regles, res_par_table[("Acces_Gestionnaires", "*")], "editors", ("Agent", True)
    ) == "-R-U-C-D"
    for tbl in ("Procedures", "Evenements_Suivi"):
        assert _resoudre_permission_acl(regles, res_par_table[(tbl, "*")], "editors", ("Agent", True)) == "+R+U+C-D"
    for tbl in ("Referentiel_Agents", "Referentiel_NATINF", "Referentiel_Themes", "Referentiel_Communes"):
        assert _resoudre_permission_acl(regles, res_par_table[(tbl, "*")], "editors", ("Agent", True)) == "+R-U-C-D"

    # 4-7. Gestionnaire inactif, Agent inactif, EDITOR absent de l'annuaire et extérieur/anonyme : -R-U-C-D partout
    for acc, agent in (
        ("editors", ("Gestionnaire", False)),
        ("editors", ("Agent", False)),
        ("editors", None),
        ("viewers", None),
        ("", None),
    ):
        for tbl in toutes_tables:
            assert _resoudre_permission_acl(regles, res_par_table[(tbl, "*")], acc, agent) == "-R-U-C-D"
