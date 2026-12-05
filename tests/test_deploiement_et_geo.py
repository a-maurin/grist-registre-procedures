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

    def __init__(self):
        self.orgs_workspaces = {0: [{"id": 1, "name": "Procédures"}]}
        self.workspaces_docs = {1: []}
        self.docs = {}
        self.patch_columns_calls = 0
        self.patch_records_calls = []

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
                key_sets = {tuple(sorted(item["fields"].keys())) for item in payload["records"]}
                assert len(key_sets) == 1, f"Clés fields hétérogènes dans PATCH {tid} : {key_sets}"
                self.patch_records_calls.append((tid, len(payload["records"])))
                by_id = {r["id"]: r for r in doc["records"].get(tid, [])}
                for item in payload["records"]:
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
    assert serveur.patch_columns_calls > 0
    assert len(list(sauv_dir.glob("acl_*.json"))) == 1

    # 2e exécution sur le même document : aucun doublon créé
    res2 = dr.deployer_registre(doc_id=doc_id, dossier_sauvegardes=str(sauv_dir))
    assert res2["doc_id"] == doc_id
    assert res2["referentiels"]["natinf"] == 0
    assert res2["referentiels"]["themes"] == 0
    assert res2["referentiels"]["communes"] == 0
    assert res2["nb_demo"] == 0
    assert len(doc["records"]["Procedures"]) == 4
    assert len(doc["records"]["Referentiel_Agents"]) == 6
    assert len(doc["records"]["_grist_Pages"]) == 4
    assert len(doc["records"]["_grist_Views"]) == 4
