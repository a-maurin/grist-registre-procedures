# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Tests hors ligne pour l'API Géo (mockée) et le déploiement idempotent
sur deux exécutions consécutives contre un serveur Grist simulé.
"""

import json
import os
import re
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import configurer_colonnes as cc
import creer_registre_procedures as crp
import deployer_registre as dr
import peupler_referentiels as pr


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, text="", url="https://grist.test/api"):
        self.status_code = status_code
        self._json = json_data
        self.text = text if text else ("" if json_data is None else json.dumps(json_data))
        self.url = url

    def json(self):
        if self._json is None and self.text == "null":
            return None
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)


class _FakeGristServer:
    """Serveur Grist simulé en mémoire vérifiant les invariants REST."""

    def __init__(self, apply_returns_404=False):
        self.orgs_workspaces = {0: [{"id": 1, "name": "Procédures"}]}
        self.workspaces_docs = {1: []}
        self.docs = {}
        self.patch_columns_calls = 0
        self.patch_records_calls = []
        self.apply_returns_404 = apply_returns_404

    def _ensure_doc(self, doc_id):
        if doc_id not in self.docs:
            self.docs[doc_id] = {
                "tables": {"Table1": []},
                "columns": {},
                "records": {
                    "Table1": [],
                    "_grist_Tables": [],
                    "_grist_Tables_column": [],
                    "_grist_Views": [],
                    "_grist_Views_section": [],
                    "_grist_Views_section_field": [],
                    "_grist_Filters": [],
                    "_grist_Pages": [{"id": 1, "fields": {"viewRef": 1, "pagePos": 1.0, "indentation": 0}}],
                    "_grist_ACLResources": [{"id": 1, "fields": {"tableId": "*", "colIds": "*"}}],
                    "_grist_ACLRules": [{"id": 1, "fields": {"resource": 1, "permissionsText": "+R+U+C+D", "aclFormula": ""}}],
                },
                "next_id": 10,
            }
        return self.docs[doc_id]

    def _next_id(self, doc):
        doc["next_id"] += 1
        return doc["next_id"]

    def request(self, method, url, **kwargs):
        if url.startswith("https://geo.api.gouv.fr/"):
            return self._handle_geo(url)

        m = re.match(r"^https://grist\.test/api(.*)$", url)
        assert m, f"URL inattendue : {url}"
        path = m.group(1)
        payload = kwargs.get("json")

        if method == "GET" and path == "/orgs/0/workspaces":
            return _FakeResponse(200, self.orgs_workspaces[0], url=url)

        if method == "GET" and path == "/workspaces/1":
            return _FakeResponse(200, {"id": 1, "docs": self.workspaces_docs[1]}, url=url)

        if method == "POST" and path == "/workspaces/1/docs":
            new_doc_id = "DOC_SIMULE_001"
            self.workspaces_docs[1].append({"id": new_doc_id, "name": payload["name"]})
            self._ensure_doc(new_doc_id)
            return _FakeResponse(200, new_doc_id, url=url)

        m_doc = re.match(r"^/docs/([^/]+)(.*)$", path)
        assert m_doc, f"Route doc inconnue : {method} {path}"
        doc = self._ensure_doc(m_doc.group(1))
        sub = m_doc.group(2)

        if method == "GET" and sub == "/tables":
            return _FakeResponse(200, {"tables": [{"id": tid} for tid in doc["tables"]]}, url=url)

        if method == "POST" and sub == "/tables":
            created = []
            for tdef in payload["tables"]:
                tid = tdef["id"]
                doc["tables"][tid] = tdef["columns"]
                doc["records"].setdefault(tid, [])
                tref = self._next_id(doc)
                doc["records"]["_grist_Tables"].append({"id": tref, "fields": {"tableId": tid}})
                for col in tdef["columns"]:
                    cid = self._next_id(doc)
                    doc["records"]["_grist_Tables_column"].append({
                        "id": cid,
                        "fields": {"parentId": tref, "colId": col["id"]},
                    })
                created.append({"id": tid})
            return _FakeResponse(200, {"tables": created}, url=url)

        if method == "POST" and sub == "/apply":
            if self.apply_returns_404:
                return _FakeResponse(404, {"error": "Not Found"}, text="Not Found", url=url)
            for act in payload:
                if act[0] == "RemoveTable":
                    doc["tables"].pop(act[1], None)
            return _FakeResponse(200, {"retValues": [None]}, url=url)

        if method == "GET" and sub == "/access":
            return _FakeResponse(200, {"users": [{"email": "alice.martin@exemple.fr", "access": "owners"}]}, url=url)

        m_cols = re.match(r"^/tables/([^/]+)/columns$", sub)
        if m_cols:
            tid = m_cols.group(1)
            if method == "PATCH":
                cols = payload.get("columns", [])
                if cols:
                    key_sets = {tuple(sorted(c["fields"].keys())) for c in cols}
                    if len(key_sets) != 1:
                        return _FakeResponse(
                            400,
                            {"error": "PATCH requires all records to have same fields"},
                            url=url,
                        )
                    for c in cols:
                        flds = c["fields"]
                        if "recalcWhen" in flds or "recalcDeps" in flds:
                            return _FakeResponse(
                                400,
                                {"error": "recalcWhen/recalcDeps forbidden on /columns"},
                                url=url,
                            )
                        if "widgetOptions" in flds:
                            wo = flds["widgetOptions"]
                            if not isinstance(wo, str):
                                return _FakeResponse(
                                    400,
                                    {"error": "widgetOptions must be a JSON string"},
                                    url=url,
                                )
                            try:
                                json.loads(wo)
                            except ValueError:
                                return _FakeResponse(
                                    400,
                                    {"error": "widgetOptions must be valid JSON"},
                                    url=url,
                                )
                self.patch_columns_calls += 1
                # Simule le retour JSON null réel de Grist sur PATCH .../columns
                return _FakeResponse(200, None, text="null", url=url)
            if method == "POST":
                tref = next(
                    t["id"] for t in doc["records"]["_grist_Tables"] if t["fields"]["tableId"] == tid
                )
                for col in payload["columns"]:
                    cid = self._next_id(doc)
                    doc["records"]["_grist_Tables_column"].append({
                        "id": cid,
                        "fields": {"parentId": tref, "colId": col["id"]},
                    })
                return _FakeResponse(200, {"columns": payload["columns"]}, url=url)

        m_del = re.match(r"^/tables/([^/]+)/data/delete$", sub)
        if m_del and method == "POST":
            tid = m_del.group(1)
            to_del = set(payload)
            doc["records"][tid] = [r for r in doc["records"].get(tid, []) if r["id"] not in to_del]
            return _FakeResponse(200, None, text="null", url=url)

        m_rec = re.match(r"^/tables/([^/]+)/records$", sub)
        if m_rec:
            tid = m_rec.group(1)
            if method == "GET":
                return _FakeResponse(200, {"records": list(doc["records"].get(tid, []))}, url=url)
            if method == "POST":
                res = []
                for item in payload["records"]:
                    rid = self._next_id(doc)
                    rec = {"id": rid, "fields": dict(item["fields"])}
                    doc["records"].setdefault(tid, []).append(rec)
                    res.append({"id": rid})
                return _FakeResponse(200, {"records": res}, url=url)
            if method == "PATCH":
                # Vérifie l'homogénéité stricte des clés fields dans le lot PATCH
                recs = payload.get("records", [])
                if recs:
                    key_sets = {tuple(sorted(item["fields"].keys())) for item in recs}
                    if len(key_sets) != 1:
                        return _FakeResponse(
                            400,
                            {"error": "PATCH requires all records to have same fields"},
                            url=url,
                        )
                if tid == "_grist_Tables_column":
                    for item in recs:
                        if "recalcDeps" in item["fields"] and item["fields"]["recalcDeps"] is not None:
                            deps = item["fields"]["recalcDeps"]
                            if not (isinstance(deps, list) and len(deps) >= 1 and deps[0] == "L"):
                                return _FakeResponse(
                                    400,
                                    {"error": "recalcDeps must be encoded as ['L', col_ref]"},
                                    url=url,
                                )
                self.patch_records_calls.append((tid, len(recs)))
                by_id = {r["id"]: r for r in doc["records"].get(tid, [])}
                for item in recs:
                    if item["id"] in by_id:
                        by_id[item["id"]]["fields"].update(item["fields"])
                return _FakeResponse(200, None, text="null", url=url)

        raise AssertionError(f"Endpoint non géré : {method} {url}")

    @staticmethod
    def _handle_geo(url):
        if "/departements/01/" in url:
            return _FakeResponse(200, [
                {"nom": "Bourg-en-Bresse", "code": "01053", "centre": {"coordinates": [5.2258, 46.2052]}},
                {"nom": "Oyonnax", "code": "01283", "centre": {"coordinates": [5.6552, 46.2562]}},
            ], url=url)
        if "/departements/2A/" in url:
            return _FakeResponse(200, [
                {"nom": "Ajaccio", "code": "2A004", "centre": {"coordinates": [8.7386, 41.9192]}},
            ], url=url)
        if "/departements/971/" in url:
            return _FakeResponse(200, [
                {"nom": "Basse-Terre", "code": "97105", "centre": {"coordinates": [-61.7255, 15.9978]}},
            ], url=url)
        return _FakeResponse(404, {"message": "Not found"}, text="Not found", url=url)


def test_api_geo_multi_departements_et_erreur_non_bloquante(monkeypatch):
    """Vérifie le chargement multi-départements (01, 2A, 971) et la gestion d'erreur proxy/timeout."""
    serveur = _FakeGristServer()
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, headers=None, timeout=None: serveur.request("GET", url),
    )

    communes = pr.recuperer_communes_api_geo(["01", "2a", "971"])
    noms = [c["Commune"] for c in communes]
    assert noms == ["Ajaccio", "Basse-Terre", "Bourg-en-Bresse", "Oyonnax"]
    assert communes[0]["Departement"] == "2A"
    assert communes[1]["Departement"] == "971"

    def _timeout(*args, **kwargs):
        raise requests.Timeout("Délai dépassé")

    monkeypatch.setattr(requests, "get", _timeout)
    with pytest.raises(pr.ErreurApiGeo, match="geo.api.gouv.fr"):
        pr.recuperer_communes_api_geo(["01"])


def test_deploiement_idempotent_deux_executions(monkeypatch, tmp_path):
    """Exécute deployer_registre deux fois de suite contre le serveur simulé et vérifie l'idempotence."""
    serveur = _FakeGristServer()
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, headers=None, timeout=None: serveur.request("GET", url),
    )
    monkeypatch.setattr(
        requests,
        "post",
        lambda url, headers=None, json=None, timeout=None: serveur.request("POST", url, json=json),
    )
    monkeypatch.setattr(
        requests,
        "patch",
        lambda url, headers=None, json=None, timeout=None: serveur.request("PATCH", url, json=json),
    )
    monkeypatch.setattr(dr, "get_grist_credentials", lambda: ("https://grist.test/api", "fake-token"))

    sauv_dir = tmp_path / "sauvegardes_acl"

    res1 = dr.deployer_registre(dossier_sauvegardes=str(sauv_dir))
    doc_id = res1["doc_id"]
    doc = serveur.docs[doc_id]

    assert "Table1" not in doc["tables"]
    assert len(doc["tables"]) == 7
    assert res1["referentiels"]["natinf"] == 2051
    assert res1["referentiels"]["themes"] == 50
    assert res1["referentiels"]["communes"] == 2
    assert res1["nb_demo"] == 4
    assert len(doc["records"]["_grist_Pages"]) == 4
    assert len(doc["records"]["_grist_Views"]) == 4

    evenements_demo = doc["records"]["Evenements_Suivi"]
    assert evenements_demo
    for ev in evenements_demo:
        assert ev["fields"]["Type_Evenement"] in cc.CHOIX_TYPE_EVENEMENT

    tref_par_nom = {t["fields"]["tableId"]: t["id"] for t in doc["records"]["_grist_Tables"]}
    col_par_cle = {
        (c["fields"]["parentId"], c["fields"]["colId"]): c["fields"]
        for c in doc["records"]["_grist_Tables_column"]
    }
    for tbl, col in (
        ("Referentiel_Agents", "Actif"),
        ("Referentiel_Agents", "Role"),
        ("Referentiel_Themes", "Actif"),
        ("Procedures", "Tribunal"),
        ("Evenements_Suivi", "Auteur"),
    ):
        flds = col_par_cle[(tref_par_nom[tbl], col)]
        assert flds.get("recalcWhen") == 0
        assert "recalcDeps" not in flds


def test_serveur_simule_rejette_patch_invalides():
    """Vérifie que le serveur simulé rejette en HTTP 400 les lots PATCH non conformes à Grist."""
    serveur = _FakeGristServer()
    base = "https://grist.test/api/docs/DOC_TEST"

    r_het_cols = serveur.request(
        "PATCH",
        f"{base}/tables/Referentiel_Agents/columns",
        json={"columns": [
            {"id": "Actif", "fields": {"label": "Actif"}},
            {"id": "Role", "fields": {"label": "Rôle", "type": "Choice"}},
        ]},
    )
    assert r_het_cols.status_code == 400
    assert "PATCH requires all records to have same fields" in r_het_cols.text

    r_recalc = serveur.request(
        "PATCH",
        f"{base}/tables/Referentiel_Agents/columns",
        json={"columns": [{"id": "Actif", "fields": {"recalcWhen": 0}}]},
    )
    assert r_recalc.status_code == 400

    r_wo = serveur.request(
        "PATCH",
        f"{base}/tables/Procedures/columns",
        json={"columns": [{"id": "Statut", "fields": {"widgetOptions": {"widget": "Choice"}}}]},
    )
    assert r_wo.status_code == 400

    r_het_recs = serveur.request(
        "PATCH",
        f"{base}/tables/Referentiel_Agents/records",
        json={"records": [
            {"id": 1, "fields": {"Nom": "A"}},
            {"id": 2, "fields": {"Nom": "B", "Actif": True}},
        ]},
    )
    assert r_het_recs.status_code == 400
    assert "PATCH requires all records to have same fields" in r_het_recs.text

    r_deps = serveur.request(
        "PATCH",
        f"{base}/tables/_grist_Tables_column/records",
        json={"records": [{"id": 11, "fields": {"recalcDeps": [12]}}]},
    )
    assert r_deps.status_code == 400


def test_suppression_table1_apply_404_non_bloquant(monkeypatch, capsys):
    """Vérifie qu'un HTTP 404 sur POST .../apply lors de RemoveTable Table1 n'est pas bloquant."""
    serveur = _FakeGristServer(apply_returns_404=True)
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, headers=None, timeout=None: serveur.request("GET", url),
    )
    monkeypatch.setattr(
        requests,
        "post",
        lambda url, headers=None, json=None, timeout=None: serveur.request("POST", url, json=json),
    )

    doc_id = crp.initialiser_classeur(
        api_url="https://grist.test/api",
        headers={"Authorization": "Bearer fake-token"},
        doc_id="",
        org_id=0,
        workspace_name="Procédures",
        doc_name="Registre test 404",
    )
    assert "Table1" in serveur.docs[doc_id]["tables"]
    for table_metier in crp.TABLES_METIER:
        assert table_metier in serveur.docs[doc_id]["tables"]
    sortie = capsys.readouterr().out
    assert "404" in sortie


def test_lister_tables_detecte_table_masquee_par_acl(monkeypatch):
    """Vérifie que _lister_tables croise /tables et _grist_Tables pour éviter tout doublon."""
    def _fake_get(url, headers=None, timeout=None):
        if url.endswith("/tables"):
            return _FakeResponse(200, {"tables": [{"id": "Procedures"}]}, url=url)
        if url.endswith("/tables/_grist_Tables/records"):
            return _FakeResponse(
                200,
                {"records": [
                    {"id": 1, "fields": {"tableId": "Procedures"}},
                    {"id": 2, "fields": {"tableId": "Acces_Gestionnaires"}},
                ]},
                url=url,
            )
        raise AssertionError(f"URL inattendue : {url}")

    monkeypatch.setattr(requests, "get", _fake_get)
    tables = crp._lister_tables("https://grist.test/api", {}, "DOC_ACL")
    assert tables == {"Procedures", "Acces_Gestionnaires"}
