# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Tests unitaires hors ligne des 4 widgets HTML et exécution réelle de la logique JS
dans un navigateur headless (Google Chrome / Chromium) sur données 100 % synthétiques.
"""

import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from widgets.aide_legende_html import generer_widget_aide_legende
from widgets.commun import CUSTOM_WIDGET_BUILDER_URL, construire_options_custom_widget
from widgets.gestion_agents_html import generer_widget_gestion_agents
from widgets.registre_html import generer_widget_registre
from widgets.synthese_html import generer_widget_synthese


def _trouver_chrome():
    for binaire in ("google-chrome", "chromium", "chromium-browser"):
        chemin = shutil.which(binaire)
        if chemin:
            return chemin
    raise RuntimeError("Aucun navigateur Chromium/Chrome disponible pour les tests JS.")


def _eval_js_chrome(js_code, expr):
    """Exécute un script JS complet suivi d'une expression dans Chrome headless et retourne le JSON."""
    chrome = _trouver_chrome()
    html_doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>"
        "<pre id='test-out'></pre>"
        "<script>\n"
        "try {\n"
        + js_code
        + "\nconst __res = ("
        + expr
        + ");\n"
        "document.getElementById('test-out').textContent = JSON.stringify({ ok: true, value: __res });\n"
        "} catch (err) {\n"
        "document.getElementById('test-out').textContent = JSON.stringify({ ok: false, error: String(err && err.stack || err) });\n"
        "}\n"
        "</script></body></html>"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_doc)
        chemin_html = tf.name
    try:
        proc = subprocess.run(
            [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", f"file://{chemin_html}"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
    finally:
        if os.path.exists(chemin_html):
            os.remove(chemin_html)

    m = re.search(r'<pre id="test-out">(.*?)</pre>', proc.stdout, re.DOTALL)
    assert m, f"Sortie Chrome inattendue : {proc.stdout[:400]}"
    payload = json.loads(html_lib.unescape(m.group(1)))
    assert payload.get("ok"), f"Erreur JS dans Chrome : {payload.get('error')}"
    return payload["value"]


def test_syntaxe_et_structure_quatre_widgets():
    """Vérifie la syntaxe JS réelle dans V8/Chrome et les contrats structurels des 4 widgets."""
    specs = [
        ("registre", generer_widget_registre(), "full"),
        ("synthese", generer_widget_synthese(), "full"),
        ("gestion_agents", generer_widget_gestion_agents(), "full"),
        ("aide_legende", generer_widget_aide_legende(), "read table"),
    ]

    for nom, spec, access_attendu in specs:
        assert "_html" in spec and "_js" in spec
        html_code = spec["_html"]
        js_code = spec["_js"]
        assert "<!DOCTYPE html>" in html_code
        assert "grist-plugin-api.js" in html_code

        ok = _eval_js_chrome("", f"(function() {{ new Function({json.dumps(js_code)}); return true; }})()")
        assert ok is True, f"Erreur syntaxe JS sur {nom}"

        opts = json.loads(construire_options_custom_widget(spec, access=access_attendu))
        cv = json.loads(opts["customView"])
        assert cv["url"] == CUSTOM_WIDGET_BUILDER_URL
        assert cv["access"] == access_attendu

        if os.environ.get("GRIST_USE_EXAMPLE_CONFIG") == "1":
            assert "@ofb.gouv.fr" not in html_code
            assert "@ofb.gouv.fr" not in js_code


def test_contrats_registre_droits_et_tiroir():
    """Vérifie les éléments critiques du tiroir, des droits et du journal optionnel."""
    spec = generer_widget_registre()
    html_code = spec["_html"]
    js_code = spec["_js"]

    for elem_id in (
        "regKpiBar", "fSearch", "fAnnee", "fAgent", "fStatut", "fOrientation", "fTheme",
        "fOnlyComplements", "fOnlyAnomalies", "regCountLabel", "btnResetFilters",
        "btnExportCsv", "btnExportParquet", "btnNewProc",
        "regDrawerBackdrop", "drawerAnomaliesBox", "drawerEventsSection",
        "btnDeleteProc", "regDeleteBackdrop", "inTribunal", "inStatut", "inAgent",
    ):
        assert elem_id in html_code

    assert 'btnDeleteProcEl.classList.toggle("hidden", !sessionCtx.isManager)' in js_code
    assert 'inTribunalEl.value = CONFIG.tribunalDefaut' in js_code
    assert 'inStatutEl.value = "En cours d\'enquête"' in js_code
    assert "connectedAgent.Actif !== false" in js_code
    assert "buildSelectOptionsWithHistorical" in js_code
    assert "captureScrollAnchor" in js_code
    assert "restoreScrollAnchor" in js_code


def test_js_recherche_sans_accents_et_filtres_combines():
    """Exécute filterProcedures et normalizeText dans Chrome sur données synthétiques."""
    js_code = generer_widget_registre()["_js"]
    scenario = r"""
    (function() {
      const lookups = {
        agentsById: {
          1: { id: 1, Nom: "Bob DUPONT", Actif: true },
          2: { id: 2, Nom: "Henri ANCIEN", Actif: false },
        },
        communesById: {
          10: { id: 10, Commune: "Bourg-en-Bresse" },
          11: { id: 11, Commune: "Oyonnax" },
        },
        themesById: {
          20: { id: 20, Theme: "Espèces protégées", Actif: true },
          21: { id: 21, Theme: "Inactif-Ancien thème", Actif: false },
        },
      };
      const raw = [
        {
          id: 101,
          Num_Procedure: "SD00-2025-PJ-0001",
          Num_Dossier_OSCEAN: "OF20250101-1",
          Agent_Enqueteur: 1,
          Commune: 10,
          Theme_PDC: 20,
          Annee_Ouverture: 2025,
          Statut: "Transmise parquet",
          Orientation_Parquet: "Composition pénale",
          Est_Complement: false,
          Codes_NATINF: "10415",
          Anomalies_Detectees: "",
          Mis_En_Cause: "Tiers Fictif Un",
        },
        {
          id: 102,
          Num_Procedure: "SD00-2024-PJ-0002-Complément-1",
          Num_Dossier_OSCEAN: "",
          Agent_Enqueteur: 2,
          Commune: 11,
          Theme_PDC: 21,
          Annee_Ouverture: 2024,
          Statut: "En cours d'enquête",
          Orientation_Parquet: "",
          Est_Complement: true,
          Procedure_Parente: 101,
          Codes_NATINF: "29923",
          Anomalies_Detectees: "N° dossier OSCEAN manquant",
          Mis_En_Cause: "Tiers Fictif Deux",
        },
      ];
      const recs = buildDisplayRecords(raw, lookups);
      const rAccent = filterProcedures(recs, { search: "especes" });
      const rComb = filterProcedures(recs, {
        annee: "2024",
        agentId: "2",
        onlyComplements: true,
        onlyAnomalies: true,
      });
      const rKpi = filterProcedures(recs, { kpi: "compPenale" });
      const kpis = computeKpis(recs);
      return {
        accentIds: rAccent.map((x) => x.id),
        combIds: rComb.map((x) => x.id),
        kpiIds: rKpi.map((x) => x.id),
        kpis: kpis,
      };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert out["accentIds"] == [101]
    assert out["combIds"] == [102]
    assert out["kpiIds"] == [101]
    assert out["kpis"]["total"] == 2
    assert out["kpis"]["complements"] == 1
    assert out["kpis"]["anomalies"] == 1
    assert out["kpis"]["compPenale"] == 1


def test_js_export_csv_bom_et_parquet():
    """Vérifie le BOM UTF-8, le séparateur ';' et les 14 colonnes de l'Export Parquet."""
    js_code = generer_widget_registre()["_js"]
    scenario = r"""
    (function() {
      const recs = buildDisplayRecords([
        {
          id: 1,
          Num_Procedure: "SD00-2026-PJ-0010",
          Num_Parquet: "26010/12",
          Num_Parquet_Complementaire: "26010/13",
          Mis_En_Cause: "Personne;Fictive",
          Commune: 1,
          Codes_NATINF: "10415_10417",
          Libelles_NATINF: "10415 — Destruction\n10417 — Capture",
          Agent_Enqueteur: 1,
          Date_Transmission_Parquet: 1772323200,
          Statut: "Suite connue",
          Orientation_Parquet: "Transaction pénale",
          Orientation_Details: "Montant réglé",
          Date_Audience: null,
          Decision_Audience: "",
        }
      ], {
        agentsById: { 1: { id: 1, Nom: "Alice MARTIN" } },
        communesById: { 1: { id: 1, Commune: "Bourg-en-Bresse" } },
        themesById: {},
      });
      const exp = buildParquetExportRows(recs);
      const csv = buildCsvUtf8Bom(exp.headers, exp.rows);
      return { headers: exp.headers, rows: exp.rows, csv: csv };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert out["headers"] == [
        "N° procédure",
        "N° parquet",
        "N° parquet complémentaire",
        "Mis en cause",
        "Commune",
        "Codes NATINF",
        "Qualifications NATINF",
        "Agent enquêteur",
        "Date transmission parquet",
        "Statut",
        "Orientation parquet",
        "Détails orientation",
        "Date audience",
        "Décision audience",
    ]
    assert out["csv"].startswith("\ufeff")
    assert '"Personne;Fictive"' in out["csv"]
    assert "01/03/2026" in out["csv"]
    assert ";" in out["csv"]


def test_js_referentiels_actifs_historiques_et_ancrage_scroll():
    """Vérifie le filtrage actif/historique des listes et la restauration de position de défilement."""
    js_code = generer_widget_registre()["_js"]
    scenario = r"""
    (function() {
      const agents = [
        { id: 1, Nom: "Alice MARTIN", Actif: true },
        { id: 2, Nom: "Henri ANCIEN", Actif: false },
      ];
      const htmlCreate = buildSelectOptionsWithHistorical(agents, 0, (a) => a.Nom, "Choisir");
      const htmlEditHist = buildSelectOptionsWithHistorical(agents, 2, (a) => a.Nom, "Choisir");

      const makeRow = (id, top, h) => ({
        offsetTop: top,
        offsetHeight: h,
        getAttribute: (k) => (k === "data-row-id" ? String(id) : null),
      });
      const wrapBefore = {
        scrollTop: 150,
        querySelectorAll: () => [makeRow(10, 0, 50), makeRow(11, 50, 50), makeRow(12, 140, 50), makeRow(13, 190, 50)],
      };
      const anchor = captureScrollAnchor(wrapBefore, 13);
      const wrapAfter = {
        scrollTop: 0,
        querySelectorAll: () => [makeRow(10, 0, 50), makeRow(11, 50, 50), makeRow(12, 140, 50), makeRow(13, 210, 50)],
      };
      const found = restoreScrollAnchor(wrapAfter, anchor);
      return {
        htmlCreate: htmlCreate,
        htmlEditHist: htmlEditHist,
        found: found,
        restoredScrollTop: wrapAfter.scrollTop,
      };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert "Henri ANCIEN" not in out["htmlCreate"]
    assert "Alice MARTIN" in out["htmlCreate"]
    assert "Henri ANCIEN (historique / inactif)" in out["htmlEditHist"]
    assert out["found"] is True
    assert out["restoredScrollTop"] == 170


def test_js_garde_fou_dernier_gestionnaire_actif():
    """Vérifie le garde-fou empêchant de supprimer ou rétrograder le dernier gestionnaire actif."""
    js_code = generer_widget_gestion_agents()["_js"]
    scenario = r"""
    (function() {
      const unSeul = [
        { id: 1, Nom: "Alice MARTIN", Role: "Gestionnaire", Actif: true },
        { id: 2, Nom: "Bob DUPONT", Role: "Agent", Actif: true },
        { id: 3, Nom: "Henri ANCIEN", Role: "Gestionnaire", Actif: false },
      ];
      const deux = [
        { id: 1, Nom: "Alice MARTIN", Role: "Gestionnaire", Actif: true },
        { id: 2, Nom: "Bob DUPONT", Role: "Gestionnaire", Actif: true },
      ];
      return {
        demoteLast: canChangeManagerStatus(unSeul, 1, "Agent", true),
        disableLast: canChangeManagerStatus(unSeul, 1, "Gestionnaire", false),
        demoteOneOfTwo: canChangeManagerStatus(deux, 1, "Agent", true),
      };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert out["demoteLast"]["allowed"] is False
    assert out["disableLast"]["allowed"] is False
    assert out["demoteOneOfTwo"]["allowed"] is True


def test_icones_svg_sans_emojis_quatre_widgets():
    """Vérifie l'adoption des icônes SVG inline et la suppression des emojis d'interface."""
    emojis_interdits = ("📋", "📊", "👥", "❓", "🔄", "📥", "⚖️", "➕", "🗑️", "⚠️", "🖨️")
    specs = [
        ("registre", generer_widget_registre()),
        ("synthese", generer_widget_synthese()),
        ("gestion_agents", generer_widget_gestion_agents()),
        ("aide_legende", generer_widget_aide_legende()),
    ]
    for nom, spec in specs:
        assert "<svg " in spec["_html"], f"Icône SVG absente dans {nom}"
        for em in emojis_interdits:
            assert em not in spec["_html"], f"Emoji {em} encore présent dans HTML {nom}"
            assert em not in spec["_js"], f"Emoji {em} encore présent dans JS {nom}"


def test_js_niveaux_alerte_filtres_avances_et_kpi():
    """Vérifie computeAlertLevel, parseAnomaliesList, countActiveFilters et filtres qualité."""
    js_code = generer_widget_registre()["_js"]
    scenario = r"""
    (function() {
      const lookups = {
        agentsById: {
          1: { id: 1, Nom: "Alice MARTIN", Actif: true },
          2: { id: 2, Nom: "Bob DUPONT", Actif: true },
        },
        communesById: { 10: { id: 10, Commune: "Bourg-en-Bresse" } },
        themesById: { 20: { id: 20, Theme: "Eau" } },
      };
      const raw = [
        {
          id: 1,
          Num_Procedure: "SD00-2026-PJ-0001",
          Agent_Enqueteur: 1,
          Commune: 10,
          Theme_PDC: 20,
          Statut: "Clôturée",
          Niveau_Alerte: "Critique",
          Anomalies_Detectees: "[Critique] Date clôture antérieure à ouverture",
        },
        {
          id: 2,
          Num_Procedure: "SD00-2025-PJ-0002",
          Agent_Enqueteur: 2,
          Commune: 10,
          Theme_PDC: 20,
          Statut: "Transmise parquet",
          Anomalies_Detectees: "[À compléter] N° parquet manquant ou inconnu",
        },
        {
          id: 3,
          Num_Procedure: "SD00-2026-PJ-0003",
          Agent_Enqueteur: 1,
          Commune: 10,
          Theme_PDC: 20,
          Statut: "En cours d'enquête",
          Anomalies_Detectees: "[Informatif] N° dossier OSCEAN à renseigner",
        },
        {
          id: 4,
          Num_Procedure: "SD00-2026-PJ-0004",
          Agent_Enqueteur: 2,
          Commune: 10,
          Theme_PDC: 20,
          Statut: "Clôturée",
          Niveau_Alerte: "OK",
          Anomalies_Detectees: "",
        },
      ];
      const recs = buildDisplayRecords(raw, lookups);
      const kpis = computeKpis(recs);
      const crit = filterProcedures(recs, { kpi: "critiques" });
      const acomp = filterProcedures(recs, { niveauAlerte: "À compléter" });
      const mine = filterProcedures(recs, { onlyMine: true, connectedAgentId: 1 });
      const parsed = parseAnomaliesList("[Critique] Doublon n° procédure | [À compléter] N° parquet manquant ou inconnu");
      const activeCount = countActiveFilters({ search: "abc", onlyMine: true, kpi: "critiques" });
      return {
        levels: recs.map((r) => r.Niveau_Alerte_Calcul),
        kpis: kpis,
        critIds: crit.map((r) => r.id),
        acompIds: acomp.map((r) => r.id),
        mineIds: mine.map((r) => r.id),
        parsed: parsed,
        activeCount: activeCount,
      };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert out["levels"] == ["Critique", "À compléter", "Informatif", "OK"]
    assert out["kpis"]["critiques"] == 1
    assert out["kpis"]["aCompleter"] == 1
    assert out["kpis"]["informatifs"] == 1
    assert out["critIds"] == [1]
    assert out["acompIds"] == [2]
    assert out["mineIds"] == [1, 3]
    assert out["parsed"][0]["targetFieldId"] == "inNumProc"
    assert out["parsed"][1]["targetFieldId"] == "inNumParquet"
    assert out["activeCount"] == 3


def test_dom_registre_chrome_1366px_et_interactions():
    """Monte le DOM complet du widget registre dans Chrome headless à 1366 px."""
    chrome = _trouver_chrome()
    spec = generer_widget_registre()
    html_src = spec["_html"]
    js_src = spec["_js"]

    mock_grist_js = r"""
    window.grist = {
      ready: function () {},
      onRecords: function () {},
      docApi: {
        fetchTable: async function (name) {
          if (name === "Referentiel_Agents") {
            return {
              id: [1, 2],
              Nom: ["Alice MARTIN", "Bob DUPONT"],
              Email: ["alice@example.org", "bob@example.org"],
              Trigramme: ["AM", "BD"],
              Role: ["Agent", "Gestionnaire"],
              Actif: [true, true],
              Est_Connecte: [true, false],
            };
          }
          if (name === "Acces_Gestionnaires") {
            return { id: [], Titre: [] };
          }
          if (name === "Referentiel_Communes") {
            return { id: [10], Commune: ["Saint-Jean-de-Losne"] };
          }
          if (name === "Referentiel_Themes") {
            return { id: [20], Theme: ["Travaux en cours d'eau et zones humides"], Actif: [true] };
          }
          if (name === "Referentiel_NATINF") {
            return {
              id: [1, 2],
              Code_NATINF: ["10415", "35582"],
              Nature: ["DELIT", "DELIT"],
              Qualification: ["Destruction d'espèce protégée", "Utilisation inappropriée de produit phytopharmaceutique"],
            };
          }
          if (name === "Evenements_Suivi") {
            return { id: [], Procedure: [], Date_Evenement: [], Type_Evenement: [], Auteur: [], Commentaire: [] };
          }
          if (name === "Procedures") {
            return {
              id: [101, 102],
              Num_Procedure: ["SD00-2025-PJ-0010", "SD00-2025-PJ-0010-Complément-1"],
              Num_Dossier_OSCEAN: ["OF20250115-12", "OF20250115-12"],
              Est_Complement: [false, true],
              Procedure_Parente: [0, 101],
              Agent_Enqueteur: [1, 2],
              Co_Enqueteurs: ["BD", ""],
              Mis_En_Cause: ["Exploitation agricole fictive très longue pour tester le retour à la ligne", "Exploitation agricole fictive très longue pour tester le retour à la ligne"],
              Partie_Civile: ["", ""],
              Commune: [10, 10],
              Theme_PDC: [20, 20],
              Codes_NATINF: ["10415_35582", "35582"],
              Nb_NATINF: [2, 1],
              Libelles_NATINF: ["10415 — Destruction d'espèce protégée\n35582 — Utilisation inappropriée", "35582 — Utilisation inappropriée"],
              Date_Ouverture: [1736899200, 1740787200],
              Annee_Ouverture: [2025, 2025],
              Date_Cloture: [1736812800, null],
              Date_Transmission_Parquet: [null, null],
              Delai_Investigation_Jours: [null, null],
              Statut: ["Clôturée", "En cours d'enquête"],
              Echeance_Note: ["Vérification des dates", ""],
              Num_Parquet: ["25012/01", ""],
              Num_Parquet_Complementaire: ["", ""],
              Tribunal: ["TJ Chef-lieu", "TJ Chef-lieu"],
              Orientation_Parquet: ["Composition pénale", ""],
              Date_Audience: [null, null],
              Orientation_Details: ["", ""],
              Decision_Audience: ["", ""],
              Localisation_Objet: ["Cours d'eau test", "Cours d'eau test"],
              Description: ["", ""],
              Source_Maj: ["Test", "Test"],
              Anomalies_Detectees: ["[Critique] Date clôture antérieure à ouverture", ""],
              Niveau_Alerte: ["Critique", "OK"],
            };
          }
          return { id: [] };
        },
      },
    };
    """

    probe_js = r"""
    window.__domProbeDone = false;
    setTimeout(async function () {
      try {
        await new Promise((r) => setTimeout(r, 250));
        const thCount = document.querySelectorAll("#regTable thead th").length;
        const rowsBefore = document.querySelectorAll("#regTableBody tr[data-row-id]").length;
        const docScrollW = document.documentElement.scrollWidth;
        const wrapEl = document.getElementById("regTableWrap");
        const tableEl = document.getElementById("regTable");
        const tableOverflow = tableEl.scrollWidth > wrapEl.clientWidth + 2;

        document.getElementById("btnDensityToggle").click();
        const isCompact = document.getElementById("regWrap").classList.contains("density-compact");

        document.getElementById("btnOnlyMine").click();
        const rowsMine = document.querySelectorAll("#regTableBody tr[data-row-id]").length;
        document.getElementById("btnResetFilters").click();

        const compChip = document.querySelector('#regTableBody [data-open-proc-id="101"]');
        compChip.click();
        const parentOpenedTitle = document.getElementById("drawerTitle").textContent;
        const hasCritBox = document.getElementById("drawerAnomaliesBox").classList.contains("alert-critique");
        const jumpCount = document.querySelectorAll("#drawerAnomaliesBox [data-focus-field]").length;
        const delHiddenForAgent = document.getElementById("btnDeleteProc").classList.contains("hidden");

        document.querySelector('#regTableBody tr[data-row-id="102"]').click();
        const childHasParentLink = !document.getElementById("drawerParentLink").classList.contains("hidden");

        const out = document.createElement("pre");
        out.id = "dom-probe-out";
        out.textContent = JSON.stringify({
          ok: true,
          thCount,
          rowsBefore,
          docScrollW,
          tableOverflow,
          isCompact,
          rowsMine,
          parentOpenedTitle,
          hasCritBox,
          jumpCount,
          delHiddenForAgent,
          childHasParentLink,
        });
        document.body.appendChild(out);
      } catch (err) {
        const out = document.createElement("pre");
        out.id = "dom-probe-out";
        out.textContent = JSON.stringify({ ok: false, error: String(err && err.stack || err) });
        document.body.appendChild(out);
      }
    }, 50);
    """

    html_test = html_src.replace(
        '<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>',
        f"<script>{mock_grist_js}</script>",
    ).replace(
        "</body>",
        f"<script>{js_src}\n{probe_js}</script>\n</body>",
    )

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_test)
        chemin_html = tf.name
    try:
        proc = subprocess.run(
            [
                chrome,
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--window-size=1366,768",
                "--virtual-time-budget=2000",
                "--dump-dom",
                f"file://{chemin_html}",
            ],
            capture_output=True,
            text=True,
            timeout=25,
            check=True,
        )
    finally:
        if os.path.exists(chemin_html):
            os.remove(chemin_html)

    m = re.search(r'<pre id="dom-probe-out">(.*?)</pre>', proc.stdout, re.DOTALL)
    assert m, f"Sortie DOM Chrome absente : {proc.stdout[:500]}"
    payload = json.loads(html_lib.unescape(m.group(1)))
    assert payload.get("ok"), f"Erreur DOM Chrome : {payload.get('error')}"
    assert payload["thCount"] == 7
    assert payload["rowsBefore"] == 2
    assert payload["docScrollW"] <= 1366
    assert payload["tableOverflow"] is False
    assert payload["isCompact"] is True
    assert payload["rowsMine"] == 1
    assert payload["parentOpenedTitle"] == "SD00-2025-PJ-0010"
    assert payload["hasCritBox"] is True
    assert payload["jumpCount"] == 1
    assert payload["delHiddenForAgent"] is True
    assert payload["childHasParentLink"] is True


def test_js_lot3_fonctions_pures():
    """Vérifie les helpers purs du Lot 3 dans Chrome headless."""
    js_code = generer_widget_registre()["_js"]
    scenario = r"""
    (function() {
      const records = [
        { id: 1, Num_Procedure: "SD00-2026-PJ-0108", Codes_NATINF: "99999_10415" },
        { id: 2, Num_Procedure: "SD00-2026-PJ-0012", Codes_NATINF: "99999_35582_10415" },
        { id: 3, Num_Procedure: "SD00-2026-PJ-0015", Codes_NATINF: "99999" },
        {
          id: 101,
          Num_Procedure: "SD00-2025-PJ-0010",
          Num_Dossier_OSCEAN: "OF20250115-12",
          Num_Parquet: "25012/01",
          Mis_En_Cause: "Tiers Fictif",
          Commune: 10,
          Commune_Nom: "Bourg-en-Bresse",
          Theme_PDC: 20,
          Codes_NATINF: "10415_35582",
          Tribunal: "TJ Chef-lieu",
        },
        {
          id: 102,
          Num_Procedure: "SD00-2025-PJ-0010-Complément-1",
          Est_Complement: true,
          Procedure_Parente: 101,
          Codes_NATINF: "35582",
        },
      ];
      const next2026 = computeNextProcedureNumber(records, 2026);
      const next2027 = computeNextProcedureNumber(records, 2027);
      const conflict = findProcedureNumberConflict(records, " sd00-2026-pj-0108 ", 0);
      const noConflictSelf = findProcedureNumberConflict(records, "SD00-2026-PJ-0108", 1);
      const compFromChild = buildComplementPrefill(records[4], records);
      const topNatinf = computeTopNatinfCodes(records, 8);

      const communes = [
        { id: 10, Commune: "Bourg-en-Bresse", Code_INSEE: "01053" },
        { id: 11, Commune: "Saint-Jean-de-Losne", Code_INSEE: "21554" },
      ];
      const natinfByCode = {
        "10415": { Code_NATINF: "10415", Qualification: "Destruction d'espèce protégée" },
        "35582": { Code_NATINF: "35582", Qualification: "Utilisation inappropriée produit phytopharmaceutique" },
      };
      const acCom = searchReferenceItems(communes, "bourg", (c) => c.Commune, 10);
      const acNat = searchReferenceItems(Object.values(natinfByCode), "phyto", (n) => n.Code_NATINF + " " + n.Qualification, 10);
      const parsedOsc = parseOsceanTextBlock(
        "Procédure OF20261115-42 ouverte le 15/11/2026 à 01053-Bourg-en-Bresse pour NATINF 10415, 35582 et 99999",
        communes,
        natinfByCode
      );
      return {
        next2026,
        next2027,
        conflictId: conflict ? conflict.id : null,
        noConflictSelf,
        compFromChild,
        topNatinf,
        acComNames: acCom.map((c) => c.Commune),
        acNatCodes: acNat.map((n) => n.Code_NATINF),
        parsedOsc,
      };
    })()
    """
    out = _eval_js_chrome(js_code, scenario)
    assert out["next2026"] == "SD00-2026-PJ-0109"
    assert out["next2027"] == "SD00-2027-PJ-0001"
    assert out["conflictId"] == 1
    assert out["noConflictSelf"] is None
    assert out["compFromChild"]["Procedure_Parente"] == 101
    assert out["compFromChild"]["Num_Procedure"] == "SD00-2025-PJ-0010-Complément-2"
    assert out["compFromChild"]["Num_Dossier_OSCEAN"] == "OF20250115-12"
    assert out["compFromChild"]["Num_Parquet"] == "25012/01"
    assert all(x["code"] != "99999" for x in out["topNatinf"])
    assert [x["code"] for x in out["topNatinf"][:2]] == ["10415", "35582"]
    assert out["acComNames"] == ["Bourg-en-Bresse"]
    assert out["acNatCodes"] == ["35582"]
    assert out["parsedOsc"]["numOscean"] == "OF20261115-42"
    assert out["parsedOsc"]["dateOuverture"] == "2026-11-15"
    assert out["parsedOsc"]["communeNom"] == "Bourg-en-Bresse"
    assert out["parsedOsc"]["codesNatinf"] == ["10415", "35582"]


def test_dom_lot3_saisie_express_collision_complement_et_raccourcis():
    """Vérifie le comportement DOM complet du Lot 3 dans Chrome headless à 1366 px."""
    chrome = _trouver_chrome()
    spec = generer_widget_registre()
    html_src = spec["_html"]
    js_src = spec["_js"]
    annee_courante = __import__("datetime").date.today().year

    mock_grist_js = f"""
    window.__writeCalls = 0;
    window.__simulateConcurrentCollision = false;
    window.grist = {{
      ready: function () {{}},
      onRecords: function () {{}},
      docApi: {{
        applyUserActions: async function () {{
          window.__writeCalls += 1;
          return {{ retValues: [999] }};
        }},
        fetchTable: async function (name) {{
          if (name === "Referentiel_Agents") {{
            return {{
              id: [1],
              Nom: ["Alice MARTIN"],
              Email: ["alice@example.org"],
              Trigramme: ["AM"],
              Role: ["Agent"],
              Actif: [true],
              Est_Connecte: [true],
            }};
          }}
          if (name === "Acces_Gestionnaires") return {{ id: [], Titre: [] }};
          if (name === "Referentiel_Communes") {{
            return {{ id: [10, 11], Commune: ["Bourg-en-Bresse", "Oyonnax"], Code_INSEE: ["01053", "21038"] }};
          }}
          if (name === "Referentiel_Themes") {{
            return {{ id: [20], Theme: ["Eau"], Actif: [true] }};
          }}
          if (name === "Referentiel_NATINF") {{
            return {{
              id: [1, 2, 3],
              Code_NATINF: ["10415", "35582", "99999"],
              Nature: ["DELIT", "DELIT", "AUTRE"],
              Qualification: ["Destruction espèce protégée", "Produit phytopharmaceutique", "Non codifié"],
            }};
          }}
          if (name === "Evenements_Suivi") {{
            return {{ id: [], Procedure: [], Date_Evenement: [], Type_Evenement: [], Auteur: [], Commentaire: [] }};
          }}
          if (name === "Procedures") {{
            const base = {{
              id: [101, 102, 103],
              Num_Procedure: ["SD00-{annee_courante}-PJ-0108", "SD00-2025-PJ-0010", "SD00-2025-PJ-0010-Complément-1"],
              Num_Dossier_OSCEAN: ["OF20260501-1", "OF20250115-12", "OF20250115-12"],
              Est_Complement: [false, false, true],
              Procedure_Parente: [0, 0, 102],
              Agent_Enqueteur: [1, 1, 1],
              Co_Enqueteurs: ["", "", ""],
              Mis_En_Cause: ["Tiers A", "Tiers B", "Tiers B"],
              Partie_Civile: ["", "", ""],
              Commune: [10, 10, 10],
              Theme_PDC: [20, 20, 20],
              Codes_NATINF: ["99999_10415", "99999_35582_10415", "99999"],
              Nb_NATINF: [2, 3, 1],
              Libelles_NATINF: ["10415 — Destruction", "35582 — Phyto", "99999"],
              Date_Ouverture: [1736899200, 1736899200, 1740787200],
              Annee_Ouverture: [{annee_courante}, 2025, 2025],
              Date_Cloture: [null, null, null],
              Date_Transmission_Parquet: [null, null, null],
              Delai_Investigation_Jours: [null, null, null],
              Statut: ["En cours d'enquête", "En cours d'enquête", "En cours d'enquête"],
              Echeance_Note: ["", "", ""],
              Num_Parquet: ["", "25012/01", ""],
              Num_Parquet_Complementaire: ["", "", ""],
              Tribunal: ["TJ Chef-lieu", "TJ Chef-lieu", "TJ Chef-lieu"],
              Orientation_Parquet: ["", "", ""],
              Date_Audience: [null, null, null],
              Orientation_Details: ["", "", ""],
              Decision_Audience: ["", "", ""],
              Localisation_Objet: ["", "", ""],
              Description: ["", "", ""],
              Source_Maj: ["Test", "Test", "Test"],
              Anomalies_Detectees: ["", "", ""],
              Niveau_Alerte: ["OK", "OK", "OK"],
            }};
            if (window.__simulateConcurrentCollision) {{
              for (const k of Object.keys(base)) {{
                if (k === "id") base[k].push(998);
                else if (k === "Num_Procedure") base[k].push("SD00-{annee_courante}-PJ-0109");
                else base[k].push(base[k][0]);
              }}
            }}
            return base;
          }}
          return {{ id: [] }};
        }},
      }},
    }};
    """

    probe_js = r"""
    setTimeout(async function () {
      try {
        await new Promise((r) => setTimeout(r, 250));

        // 1. Raccourci N -> création express
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "n", bubbles: true }));
        const createOpened = document.getElementById("regDrawerBackdrop").classList.contains("open");
        const prefilledNum = document.getElementById("inNumProc").value;
        const parquetCollapsed = !document.getElementById("secDetailsParquet").open;
        const terrainCollapsed = !document.getElementById("secDetailsTerrain").open;
        const freqCodes = Array.from(document.querySelectorAll("#natinfFrequentChips [data-freq-natinf]"))
          .map((b) => b.getAttribute("data-freq-natinf"));

        // 2. Collage OSCEAN sans écrasement
        document.getElementById("inNumOscean").value = "OF20260101-99";
        document.getElementById("inOsceanPaste").value = "OF20261115-42 le 15/11/2026 01053-Bourg-en-Bresse NATINF 10415 35582 99999";
        document.getElementById("btnAnalyzeOscean").click();
        const osceanKept = document.getElementById("inNumOscean").value;
        const communeFromPaste = document.getElementById("inCommuneInput").value;
        const natinfFromPaste = document.getElementById("inCodesNatinf").value;

        // 3. Double contrôle collision au submit
        window.__simulateConcurrentCollision = true;
        document.getElementById("btnSaveProc").click();
        await new Promise((r) => setTimeout(r, 120));
        const writesAfterCollision = window.__writeCalls;
        const collisionErr = document.getElementById("drawerErr").textContent;
        const collisionHint = document.getElementById("numProcDupHint").textContent;
        window.__simulateConcurrentCollision = false;

        // 4. Priorité de Échap (autocomplétion d'abord, puis tiroir)
        const comInput = document.getElementById("inCommuneInput");
        comInput.value = "bour";
        comInput.dispatchEvent(new Event("input", { bubbles: true }));
        const acOpened = document.getElementById("communeAcMenu").classList.contains("open");
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
        const acClosedAfterEsc1 = !document.getElementById("communeAcMenu").classList.contains("open");
        const drawerStillOpenAfterEsc1 = document.getElementById("regDrawerBackdrop").classList.contains("open");
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
        const drawerClosedAfterEsc2 = !document.getElementById("regDrawerBackdrop").classList.contains("open");

        // 5. + Complément d'enquête depuis un complément existant (103 -> rattaché à 102)
        document.querySelector('#regTableBody tr[data-row-id="103"]').click();
        document.getElementById("btnNewComplement").click();
        const compNum = document.getElementById("inNumProc").value;
        const compParentVal = document.getElementById("inProcedureParente").value;
        const compTerrainOpen = document.getElementById("secDetailsTerrain").open;

        // 6. Action rapide sans enregistrement automatique
        document.querySelector('#regTableBody tr[data-row-id="102"]').click();
        document.querySelector('[data-quick-action="transmettre"]').click();
        const quickStatut = document.getElementById("inStatut").value;
        const quickDateTrans = document.getElementById("inDateTransmission").value;
        const quickParquetOpen = document.getElementById("secDetailsParquet").open;
        const quickFocusId = document.activeElement ? document.activeElement.id : "";
        const writesAfterQuick = window.__writeCalls;

        // 7. Raccourci / vers recherche
        document.getElementById("btnCloseDrawer").click();
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
        const searchFocusedId = document.activeElement ? document.activeElement.id : "";

        const out = document.createElement("pre");
        out.id = "lot3-probe-out";
        out.textContent = JSON.stringify({
          ok: true,
          createOpened,
          prefilledNum,
          parquetCollapsed,
          terrainCollapsed,
          freqCodes,
          osceanKept,
          communeFromPaste,
          natinfFromPaste,
          writesAfterCollision,
          collisionErr,
          collisionHint,
          acOpened,
          acClosedAfterEsc1,
          drawerStillOpenAfterEsc1,
          drawerClosedAfterEsc2,
          compNum,
          compParentVal,
          compTerrainOpen,
          quickStatut,
          quickDateTrans,
          quickParquetOpen,
          quickFocusId,
          writesAfterQuick,
          searchFocusedId,
        });
        document.body.appendChild(out);
      } catch (err) {
        const out = document.createElement("pre");
        out.id = "lot3-probe-out";
        out.textContent = JSON.stringify({ ok: false, error: String(err && err.stack || err) });
        document.body.appendChild(out);
      }
    }, 50);
    """

    html_test = html_src.replace(
        '<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>',
        f"<script>{mock_grist_js}</script>",
    ).replace(
        "</body>",
        f"<script>{js_src}\n{probe_js}</script>\n</body>",
    )

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_test)
        chemin_html = tf.name
    try:
        proc = subprocess.run(
            [
                chrome,
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--window-size=1366,768",
                "--virtual-time-budget=2000",
                "--dump-dom",
                f"file://{chemin_html}",
            ],
            capture_output=True,
            text=True,
            timeout=25,
            check=True,
        )
    finally:
        if os.path.exists(chemin_html):
            os.remove(chemin_html)

    m = re.search(r'<pre id="lot3-probe-out">(.*?)</pre>', proc.stdout, re.DOTALL)
    assert m, f"Sortie DOM Lot 3 absente : {proc.stdout[:500]}"
    payload = json.loads(html_lib.unescape(m.group(1)))
    assert payload.get("ok"), f"Erreur DOM Lot 3 : {payload.get('error')}"
    assert payload["createOpened"] is True
    assert payload["prefilledNum"] == f"SD00-{annee_courante}-PJ-0109"
    assert payload["parquetCollapsed"] is True
    assert payload["terrainCollapsed"] is True
    assert "99999" not in payload["freqCodes"]
    assert "10415" in payload["freqCodes"]
    assert payload["osceanKept"] == "OF20260101-99"
    assert payload["communeFromPaste"] == "Bourg-en-Bresse"
    assert payload["natinfFromPaste"] == "10415_35582"
    assert payload["writesAfterCollision"] == 0
    assert f"SD00-{annee_courante}-PJ-0110" in payload["collisionErr"]
    assert f"SD00-{annee_courante}-PJ-0110" in payload["collisionHint"]
    assert payload["acOpened"] is True
    assert payload["acClosedAfterEsc1"] is True
    assert payload["drawerStillOpenAfterEsc1"] is True
    assert payload["drawerClosedAfterEsc2"] is True
    assert payload["compNum"] == "SD00-2025-PJ-0010-Complément-2"
    assert payload["compParentVal"] == "102"
    assert payload["compTerrainOpen"] is True
    assert payload["quickStatut"] == "Transmise parquet"
    assert len(payload["quickDateTrans"]) == 10
    assert payload["quickParquetOpen"] is True
    assert payload["quickFocusId"] == "inNumParquet"
    assert payload["writesAfterQuick"] == 0
    assert payload["searchFocusedId"] == "fSearch"


def test_vues_cibles_synthese_sur_acces_gestionnaires():
    """Vérifie que les vues Synthèse et Gestion des agents sont cloisonnées sur Acces_Gestionnaires."""
    import configurer_vues as cv

    tables_par_vue = {nom: table_id for nom, table_id, _, _, _, _, _ in cv.VUES_CIBLES}
    assert tables_par_vue["📊 Synthèse et pilotage"] == "Acces_Gestionnaires"
    assert tables_par_vue["👥 Gestion des agents"] == "Acces_Gestionnaires"
    assert tables_par_vue["📋 Registre des procédures"] == "Procedures"
    assert tables_par_vue["❓ Aide et légende"] == "Procedures"


def test_migration_section_et_idempotence_configurer_vues(monkeypatch):
    """Simule la migration de section Procedures -> Acces_Gestionnaires et vérifie l'idempotence."""
    import configurer_vues as cv

    etat = {
        "_grist_Views": [
            {
                "id": 10,
                "fields": {
                    "name": "📊 Synthèse et pilotage",
                    "type": "empty",
                    "layoutSpec": json.dumps({"children": [{"size": 100, "leaf": 20}], "collapsed": []}),
                },
            }
        ],
        "_grist_Views_section": [
            {
                "id": 20,
                "fields": {
                    "parentId": 10,
                    "parentKey": "custom",
                    "tableRef": 1,
                    "title": "Synthèse et pilotage",
                    "options": "{}",
                },
            }
        ],
        "_grist_Filters": [{"id": 30, "fields": {"viewSectionRef": 20}}],
        "_grist_Views_section_field": [{"id": 40, "fields": {"parentId": 20}}],
        "_grist_Pages": [
            {"id": 50, "fields": {"viewRef": 10, "pagePos": 2.0, "indentation": 0}},
            {"id": 51, "fields": {"viewRef": 10, "pagePos": 9.0, "indentation": 0}},
        ],
    }
    prochain_id = {"_grist_Views_section": 21, "_grist_Pages": 52, "_grist_Views": 11}
    journal_ops = []

    class _Resp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    def _table_from_url(url):
        parts = url.split("/tables/", 1)[1].split("/")
        return parts[0]

    def fake_get(url, headers=None, timeout=None):
        tbl = _table_from_url(url)
        return _Resp({"records": [dict(r, fields=dict(r["fields"])) for r in etat[tbl]]})

    def fake_post(url, headers=None, json=None, timeout=None):
        tbl = _table_from_url(url)
        if url.endswith("/data/delete"):
            ids_del = set(json or [])
            journal_ops.append(("delete", tbl, sorted(ids_del)))
            etat[tbl] = [r for r in etat[tbl] if r["id"] not in ids_del]
            return _Resp({})
        created = []
        for rec in (json or {}).get("records", []):
            nid = prochain_id[tbl]
            prochain_id[tbl] += 1
            nouv = {"id": nid, "fields": dict(rec["fields"])}
            etat[tbl].append(nouv)
            created.append(nouv)
        journal_ops.append(("post", tbl, [r["id"] for r in created]))
        return _Resp({"records": created})

    def fake_patch(url, headers=None, json=None, timeout=None):
        tbl = _table_from_url(url)
        patched_ids = []
        for rec in (json or {}).get("records", []):
            patched_ids.append(rec["id"])
            for ex in etat[tbl]:
                if ex["id"] == rec["id"]:
                    ex["fields"].update(rec["fields"])
        journal_ops.append(("patch", tbl, patched_ids))
        return _Resp({})

    monkeypatch.setattr(cv.requests, "get", fake_get)
    monkeypatch.setattr(cv.requests, "post", fake_post)
    monkeypatch.setattr(cv.requests, "patch", fake_patch)

    spec = generer_widget_synthese()
    view_id_1 = cv._deployer_vue_widget(
        "https://example.invalid/api", {}, "DOC_TEST", "📊 Synthèse et pilotage", 2, "Synthèse et pilotage", spec, "full"
    )
    cv._ordonner_et_masquer_pages("https://example.invalid/api", {}, "DOC_TEST", [(view_id_1, 2.0, 0)])

    assert view_id_1 == 10
    assert len(etat["_grist_Views_section"]) == 1
    sec_migree = etat["_grist_Views_section"][0]
    assert sec_migree["id"] == 21
    assert sec_migree["fields"]["tableRef"] == 2
    assert etat["_grist_Filters"] == []
    assert etat["_grist_Views_section_field"] == []
    layout = json.loads(etat["_grist_Views"][0]["fields"]["layoutSpec"])
    assert layout["children"] == [{"size": 100, "leaf": 21}]
    assert len(etat["_grist_Pages"]) == 1
    assert etat["_grist_Pages"][0]["fields"]["viewRef"] == 10
    assert etat["_grist_Pages"][0]["fields"]["pagePos"] == 2.0

    idx_patch_view = next(i for i, op in enumerate(journal_ops) if op == ("patch", "_grist_Views", [10]))
    idx_del_sec = next(i for i, op in enumerate(journal_ops) if op == ("delete", "_grist_Views_section", [20]))
    assert idx_patch_view < idx_del_sec

    journal_ops.clear()
    view_id_2 = cv._deployer_vue_widget(
        "https://example.invalid/api", {}, "DOC_TEST", "📊 Synthèse et pilotage", 2, "Synthèse et pilotage", spec, "full"
    )
    cv._ordonner_et_masquer_pages("https://example.invalid/api", {}, "DOC_TEST", [(view_id_2, 2.0, 0)])

    assert view_id_2 == 10
    assert all(op[0] != "post" and op[0] != "delete" for op in journal_ops)
    assert ("patch", "_grist_Views_section", [21]) in journal_ops
    assert len(etat["_grist_Pages"]) == 1


def test_dom_synthese_controle_acces_agent_erreur_et_gestionnaire():
    """Vérifie le contrôle fail-closed du widget Synthèse (agent, erreur, gestionnaire)."""
    chrome = _trouver_chrome()
    spec = generer_widget_synthese()
    html_src = spec["_html"]
    js_src = spec["_js"]

    def _exec_scenario(scenario_mode):
        mock_grist_js = f"""
        window.__fetchedTables = [];
        window.grist = {{
          ready: function () {{}},
          onRecords: function () {{}},
          docApi: {{
            fetchTable: async function (name) {{
              window.__fetchedTables.push(name);
              if (name === "Referentiel_Agents") {{
                return {{
                  id: [1, 2],
                  Nom: ["Alice MARTIN", "Bob DUPONT"],
                  Email: ["alice@example.org", "bob@example.org"],
                  Trigramme: ["AM", "BD"],
                  Role: ["{ 'Gestionnaire' if scenario_mode == 'manager' else 'Agent' }", "Gestionnaire"],
                  Actif: [true, true],
                  Est_Connecte: [true, false],
                }};
              }}
              if (name === "Acces_Gestionnaires") {{
                if ("{scenario_mode}" === "error") {{
                  throw new Error("Accès refusé par ACL");
                }}
                if ("{scenario_mode}" === "manager") {{
                  return {{ id: [1], Titre: ["Verrou Espace gestionnaires"] }};
                }}
                return {{ id: [], Titre: [] }};
              }}
              if (name === "Referentiel_Themes") {{
                return {{ id: [20], Theme: ["Eau"] }};
              }}
              if (name === "Procedures") {{
                return {{
                  id: [101, 102],
                  Agent_Enqueteur: [1, 2],
                  Theme_PDC: [20, 20],
                  Annee_Ouverture: [2025, 2025],
                  Est_Complement: [false, true],
                  Statut: ["En cours d'enquête", "Suite connue"],
                  Orientation_Parquet: ["", "Composition pénale"],
                  Delai_Investigation_Jours: [null, 45],
                  Niveau_Alerte: ["OK", "OK"],
                  Anomalies_Detectees: ["", ""],
                  Num_Procedure: ["SD00-2025-PJ-0001", "SD00-2025-PJ-0001-Complément-1"],
                  Num_Dossier_OSCEAN: ["OF20250101-1", "OF20250101-1"],
                  Num_Parquet: ["", "25001/01"],
                  Date_Ouverture: [1736899200, 1736899200],
                  Date_Cloture: [null, 1740787200],
                  Date_Transmission_Parquet: [null, 1740787200],
                }};
              }}
              return {{ id: [] }};
            }},
          }},
        }};
        """

        probe_js = """
        setTimeout(async function () {
          try {
            await new Promise((r) => setTimeout(r, 250));
            const out = document.createElement("pre");
            out.id = "syn-probe-out";
            out.textContent = JSON.stringify({
              ok: true,
              fetchedTables: window.__fetchedTables,
              restrictedHidden: document.getElementById("synRestricted").classList.contains("hidden"),
              mainHidden: document.getElementById("synMainApp").classList.contains("hidden"),
              exportHidden: document.getElementById("btnSynExportCsv").classList.contains("hidden"),
              printHidden: document.getElementById("btnSynPrint").classList.contains("hidden"),
              badgeText: document.getElementById("synSessionBadge").textContent,
              kpiTotal: document.getElementById("synKpiTotal").textContent,
              agentRowsCount: document.querySelectorAll("#synAgentTableBody tr.syn-agent-row").length,
            });
            document.body.appendChild(out);
          } catch (err) {
            const out = document.createElement("pre");
            out.id = "syn-probe-out";
            out.textContent = JSON.stringify({ ok: false, error: String(err && err.stack || err) });
            document.body.appendChild(out);
          }
        }, 50);
        """

        html_test = html_src.replace(
            '<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>',
            f"<script>{mock_grist_js}</script>",
        ).replace(
            "</body>",
            f"<script>{js_src}\n{probe_js}</script>\n</body>",
        )

        with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
            tf.write(html_test)
            chemin_html = tf.name
        try:
            proc = subprocess.run(
                [
                    chrome,
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--window-size=1366,768",
                    "--virtual-time-budget=2000",
                    "--dump-dom",
                    f"file://{chemin_html}",
                ],
                capture_output=True,
                text=True,
                timeout=25,
                check=True,
            )
        finally:
            if os.path.exists(chemin_html):
                os.remove(chemin_html)

        m = re.search(r'<pre id="syn-probe-out">(.*?)</pre>', proc.stdout, re.DOTALL)
        assert m, f"Sortie DOM synthèse absente ({scenario_mode}) : {proc.stdout[:500]}"
        payload = json.loads(html_lib.unescape(m.group(1)))
        assert payload.get("ok"), f"Erreur DOM synthèse ({scenario_mode}) : {payload.get('error')}"
        return payload

    for mode_bloque in ("agent", "error"):
        res = _exec_scenario(mode_bloque)
        assert res["restrictedHidden"] is False, mode_bloque
        assert res["mainHidden"] is True, mode_bloque
        assert res["exportHidden"] is True, mode_bloque
        assert res["printHidden"] is True, mode_bloque
        assert "Accès restreint" in res["badgeText"]
        assert "Procedures" not in res["fetchedTables"]
        assert "Referentiel_Themes" not in res["fetchedTables"]

    res_mgr = _exec_scenario("manager")
    assert res_mgr["restrictedHidden"] is True
    assert res_mgr["mainHidden"] is False
    assert res_mgr["exportHidden"] is False
    assert res_mgr["printHidden"] is False
    assert "Gestionnaire" in res_mgr["badgeText"]
    assert res_mgr["kpiTotal"] == "2"
    assert res_mgr["agentRowsCount"] == 2
    assert "Procedures" in res_mgr["fetchedTables"]
