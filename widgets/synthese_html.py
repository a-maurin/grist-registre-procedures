# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML « 📊 Synthèse et pilotage »."""

import html
import json

from config import CSV_PREFIX, SERVICE_NOM
from widgets.commun import (
    CHOIX_ORIENTATION,
    CHOIX_STATUT,
    COMMON_JS_HELPERS,
    OPTIONS_ORIENTATION,
    OPTIONS_STATUT,
    envelopper_document_html,
    svg_icon,
)

SYNTHESE_CSS = """
.syn-kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 10px;
  margin-bottom: 10px;
}
.syn-kpi-card {
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: var(--sig-radius);
  box-shadow: var(--sig-shadow);
  padding: 12px 14px;
}
.syn-kpi-label {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 700;
  color: var(--sig-muted);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.syn-kpi-val {
  font-size: 24px;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  color: var(--sig-text);
  margin-top: 4px;
  line-height: 1.15;
}
.syn-kpi-sub {
  font-size: 11.5px;
  color: var(--sig-muted);
  margin-top: 3px;
}
.syn-kpi-card.kpi-alert .syn-kpi-val {
  color: #b91c1c;
}
.syn-agent-row:hover td {
  background: #f6f9fd;
}
.syn-restricted {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  background: var(--sig-warn-bg);
  border: 1px solid var(--sig-warn-border);
  color: var(--sig-warn);
  border-radius: 10px;
  padding: 28px 18px;
  text-align: center;
  font-weight: 600;
}
"""


def generer_widget_synthese():
    """Retourne {_html, _js} pour le tableau de bord de synthèse et pilotage."""
    service_echappe = html.escape(SERVICE_NOM)
    body_html = f"""  <div class="sig-wrap">
    <div class="sig-header no-print">
      <div class="sig-title-row">
        <span class="sig-title-icon">{svg_icon("chart", 18)}</span>
        <div>
          <h1 class="sig-title">Synthèse et pilotage</h1>
          <p class="sig-subtitle">Indicateurs d'activité judiciaire, délais et suites — {service_echappe}</p>
        </div>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
        <span class="sig-role-badge sig-role-agent" id="synSessionBadge">Vérification...</span>
        <button type="button" class="sig-btn" id="btnSynRefresh">{svg_icon("refresh", 14)} Actualiser</button>
        <button type="button" class="sig-btn hidden" id="btnSynExportCsv">{svg_icon("download", 14)} Exporter bilan CSV</button>
        <button type="button" class="sig-btn sig-btn-primary hidden" id="btnSynPrint">{svg_icon("printer", 14)} Imprimer</button>
      </div>
    </div>

    <div id="synRestricted" class="syn-restricted hidden no-print">
      {svg_icon("alert-triangle", 22)}
      <span>Accès réservé aux gestionnaires du service.</span>
    </div>

    <div id="synBanner" class="sig-banner no-print" role="status"></div>

    <div id="synMainApp" class="hidden">
      <div class="sig-filters no-print">
      <div style="flex:0 1 130px;">
        <label for="synAnnee" style="display:block;font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;">Année</label>
        <select class="sig-select" id="synAnnee"><option value="">Toutes</option></select>
      </div>
      <div style="flex:1 1 200px;">
        <label for="synAgent" style="display:block;font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;">Agent enquêteur</label>
        <select class="sig-select" id="synAgent"><option value="">Tous</option></select>
      </div>
      <div style="flex:1 1 240px;">
        <label for="synTheme" style="display:block;font-size:11px;font-weight:700;color:#475569;text-transform:uppercase;">Thématique PDC</label>
        <select class="sig-select" id="synTheme"><option value="">Toutes</option></select>
      </div>
      <div style="padding-top:15px;">
        <button type="button" class="sig-btn" id="btnSynReset">{svg_icon("reset", 13)} Réinitialiser</button>
      </div>
    </div>

    <div class="syn-kpi-grid">
      <div class="syn-kpi-card">
        <div class="syn-kpi-label">{svg_icon("clipboard", 13)} Total procédures</div>
        <div class="syn-kpi-val" id="synKpiTotal">0</div>
        <div class="syn-kpi-sub" id="synKpiComplements">0 compléments</div>
      </div>
      <div class="syn-kpi-card">
        <div class="syn-kpi-label">{svg_icon("clock", 13)} En cours / À transmettre</div>
        <div class="syn-kpi-val" id="synKpiEncours">0</div>
        <div class="syn-kpi-sub">Investigations ou attente envoi</div>
      </div>
      <div class="syn-kpi-card">
        <div class="syn-kpi-label">{svg_icon("scale", 13)} Transmises / Suites</div>
        <div class="syn-kpi-val" id="synKpiTransmises">0</div>
        <div class="syn-kpi-sub" id="synKpiTauxSuite">0 % avec suite connue</div>
      </div>
      <div class="syn-kpi-card">
        <div class="syn-kpi-label">{svg_icon("calendar", 13)} Délai moyen enquête</div>
        <div class="syn-kpi-val" id="synKpiDelai">—</div>
        <div class="syn-kpi-sub" id="synKpiDelaiCount">Sur dossiers clôturés</div>
      </div>
      <div class="syn-kpi-card kpi-alert">
        <div class="syn-kpi-label">{svg_icon("alert-circle", 13)} Alertes critiques</div>
        <div class="syn-kpi-val" id="synKpiAnomalies">0</div>
        <div class="syn-kpi-sub" id="synKpiAlertesDetail">0 à compléter · 0 info</div>
      </div>
    </div>

    <div class="sig-grid-2">
      <div class="sig-card print-avoid-break">
        <h2>{svg_icon("filter", 15)} Répartition par statut</h2>
        <div id="chartStatuts"></div>
      </div>
      <div class="sig-card print-avoid-break">
        <h2>{svg_icon("scale", 15)} Répartition par orientation parquet</h2>
        <div id="chartOrientations"></div>
      </div>
    </div>

    <div class="sig-grid-2">
      <div class="sig-card print-avoid-break">
        <h2>{svg_icon("chart", 15)} Volume annuel des procédures</h2>
        <div id="chartAnnuel"></div>
      </div>
      <div class="sig-card print-avoid-break">
        <h2>{svg_icon("folder", 15)} Top 10 des thématiques PDC</h2>
        <div id="chartThemes"></div>
      </div>
    </div>

    <div class="sig-card print-avoid-break">
      <h2>{svg_icon("users", 15)} Bilan par agent enquêteur</h2>
      <div class="sig-table-wrap">
        <table class="sig-table">
          <thead>
            <tr>
              <th>Agent</th>
              <th>Total</th>
              <th>En cours / À transmettre</th>
              <th>Clôturées</th>
              <th>Transmises parquet</th>
              <th>Suites connues</th>
              <th>Délai moyen (j)</th>
            </tr>
          </thead>
          <tbody id="synAgentTableBody"></tbody>
        </table>
      </div>
    </div>
    </div>
  </div>"""

    cfg_json = json.dumps(
        {
            "csvPrefix": CSV_PREFIX,
            "statuts": CHOIX_STATUT,
            "statutPalette": OPTIONS_STATUT["choiceOptions"],
            "orientations": CHOIX_ORIENTATION,
            "orientationPalette": OPTIONS_ORIENTATION["choiceOptions"],
        },
        ensure_ascii=False,
    )

    js_body = r"""
(function () {
  if (typeof document === "undefined" || typeof grist === "undefined") return;
  const CONFIG = __CFG_JSON__;
  grist.ready({ requiredAccess: "full" });

  const bannerEl = document.getElementById("synBanner");
  const sessionBadgeEl = document.getElementById("synSessionBadge");
  const restrictedEl = document.getElementById("synRestricted");
  const mainAppEl = document.getElementById("synMainApp");
  const btnExportCsvEl = document.getElementById("btnSynExportCsv");
  const btnPrintEl = document.getElementById("btnSynPrint");
  const synAnneeEl = document.getElementById("synAnnee");
  const synAgentEl = document.getElementById("synAgent");
  const synThemeEl = document.getElementById("synTheme");

  let sessionCtx = { agents: [], activeAgents: [], agentsById: {}, connectedAgent: null, isManager: false };
  let allProcs = [];
  let agentsById = {};
  let themesById = {};
  let lastFiltered = [];
  let lastAgentRows = [];
  let reloadTimer = null;

  function applyRestrictedState() {
    sessionBadgeEl.className = "sig-badge badge-warn";
    sessionBadgeEl.innerHTML = svgIcon("alert-triangle", 13) + "<span>Accès restreint</span>";
    mainAppEl.classList.add("hidden");
    btnExportCsvEl.classList.add("hidden");
    btnPrintEl.classList.add("hidden");
    restrictedEl.classList.remove("hidden");
    allProcs = [];
    lastFiltered = [];
    lastAgentRows = [];
  }

  function renderSvgBars(containerEl, items, colorResolver, totalRef) {
    if (!items.length) {
      containerEl.innerHTML = '<div style="color:#64748b;font-size:12px;">Aucune donnée pour ces filtres.</div>';
      return;
    }
    const maxVal = Math.max(1, ...items.map((it) => it.value));
    const denom = Math.max(1, totalRef || items.reduce((s, it) => s + it.value, 0));
    const rowH = 26;
    const height = items.length * rowH + 8;
    const width = 580;
    const labelW = 210;
    const barMaxW = 265;

    const bars = items.map((it, idx) => {
      const y = idx * rowH + 5;
      const w = Math.round((it.value / maxVal) * barMaxW);
      const pct = Math.round((it.value / denom) * 100);
      const fill = colorResolver ? colorResolver(it.label) : "#134e7e";
      const lbl = it.label.length > 31 ? (it.label.slice(0, 30) + "…") : it.label;
      return (
        "<g>" +
          "<title>" + escapeHtml(it.label + " : " + it.value + " (" + pct + " %)") + "</title>" +
          '<text x="0" y="' + (y + 14) + '" font-size="11.5" fill="#334155">' + escapeHtml(lbl) + "</text>" +
          '<rect x="' + labelW + '" y="' + (y + 3) + '" width="' + barMaxW + '" height="15" rx="4" fill="#f1f5f9"></rect>' +
          '<rect x="' + labelW + '" y="' + (y + 3) + '" width="' + Math.max(3, w) + '" height="15" rx="4" fill="' + escapeHtml(fill) + '"></rect>' +
          '<text x="' + (labelW + barMaxW + 8) + '" y="' + (y + 14) + '" font-size="11.5" font-weight="700" fill="#0f172a">' + it.value +
            ' <tspan font-weight="500" fill="#64748b">(' + pct + ' %)</tspan></text>' +
        "</g>"
      );
    }).join("");

    containerEl.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '" style="width:100%;height:auto;display:block;">' + bars + "</svg>";
  }

  function renderDashboard() {
    const annee = synAnneeEl.value ? Number(synAnneeEl.value) : 0;
    const agentId = synAgentEl.value ? Number(synAgentEl.value) : 0;
    const themeId = synThemeEl.value ? Number(synThemeEl.value) : 0;

    const filtered = allProcs.filter((p) => {
      if (annee && Number(p.Annee_Ouverture) !== annee) return false;
      if (agentId && Number(p.Agent_Enqueteur) !== agentId) return false;
      if (themeId && Number(p.Theme_PDC) !== themeId) return false;
      return true;
    });
    lastFiltered = filtered;

    const total = filtered.length;
    const comp = filtered.filter((p) => p.Est_Complement === true).length;
    const encours = filtered.filter((p) => p.Statut === "En cours d'enquête" || p.Statut === "À présenter / À transmettre").length;
    const transmises = filtered.filter((p) => p.Statut === "Transmise parquet" || p.Statut === "Suite connue").length;
    const suites = filtered.filter((p) => p.Statut === "Suite connue").length;
    const critiques = filtered.filter((p) => computeAlertLevel(p) === "Critique").length;
    const aCompleter = filtered.filter((p) => computeAlertLevel(p) === "À compléter").length;
    const informatifs = filtered.filter((p) => computeAlertLevel(p) === "Informatif").length;
    const delais = filtered
      .map((p) => p.Delai_Investigation_Jours)
      .filter((d) => typeof d === "number" && Number.isFinite(d) && d >= 0);
    const moyDelai = delais.length ? Math.round(delais.reduce((a, b) => a + b, 0) / delais.length) : null;

    document.getElementById("synKpiTotal").textContent = total;
    document.getElementById("synKpiComplements").textContent = comp + " complément(s)";
    document.getElementById("synKpiEncours").textContent = encours;
    document.getElementById("synKpiTransmises").textContent = transmises;
    document.getElementById("synKpiTauxSuite").textContent = (total ? Math.round((suites / total) * 100) : 0) + " % avec suite connue";
    document.getElementById("synKpiDelai").textContent = moyDelai !== null ? (moyDelai + " j") : "—";
    document.getElementById("synKpiDelaiCount").textContent = "Sur " + delais.length + " dossier(s) datés";
    document.getElementById("synKpiAnomalies").textContent = critiques;
    document.getElementById("synKpiAlertesDetail").textContent = aCompleter + " à compléter · " + informatifs + " info";

    const countBy = (arr, fn) => {
      const m = {};
      for (const item of arr) {
        const k = fn(item);
        if (!k) continue;
        m[k] = (m[k] || 0) + 1;
      }
      return Object.entries(m).map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
    };

    renderSvgBars(
      document.getElementById("chartStatuts"),
      countBy(filtered, (p) => p.Statut || "Non défini"),
      (lbl) => (CONFIG.statutPalette[lbl] && CONFIG.statutPalette[lbl].fillColor) || "#64748b",
      total
    );
    const orientItems = countBy(filtered, (p) => p.Orientation_Parquet || "");
    const orientTotal = orientItems.reduce((s, it) => s + it.value, 0);
    renderSvgBars(
      document.getElementById("chartOrientations"),
      orientItems,
      (lbl) => (CONFIG.orientationPalette[lbl] && CONFIG.orientationPalette[lbl].fillColor) || "#134e7e",
      orientTotal
    );

    const annuelMap = {};
    for (const p of filtered) {
      const y = Number(p.Annee_Ouverture) || 0;
      if (y > 0) annuelMap[y] = (annuelMap[y] || 0) + 1;
    }
    const annuelItems = Object.entries(annuelMap)
      .sort((a, b) => Number(a[0]) - Number(b[0]))
      .map(([y, v]) => ({ label: y, value: v }));
    renderSvgBars(document.getElementById("chartAnnuel"), annuelItems, () => "#134e7e", total);

    const topThemes = countBy(filtered, (p) => {
      const th = themesById[p.Theme_PDC];
      return th ? th.Theme : "";
    }).slice(0, 10);
    renderSvgBars(document.getElementById("chartThemes"), topThemes, () => "#0b7285", total);

    const statsAgents = {};
    for (const p of filtered) {
      const ag = agentsById[p.Agent_Enqueteur];
      const nom = ag ? ag.Nom : "Non renseigné";
      if (!statsAgents[nom]) {
        statsAgents[nom] = { nom, total: 0, encours: 0, cloturees: 0, transmises: 0, suites: 0, delais: [] };
      }
      const st = statsAgents[nom];
      st.total += 1;
      if (p.Statut === "En cours d'enquête" || p.Statut === "À présenter / À transmettre") st.encours += 1;
      if (p.Statut === "Clôturée") st.cloturees += 1;
      if (p.Statut === "Transmise parquet") st.transmises += 1;
      if (p.Statut === "Suite connue") st.suites += 1;
      if (typeof p.Delai_Investigation_Jours === "number" && p.Delai_Investigation_Jours >= 0) {
        st.delais.push(p.Delai_Investigation_Jours);
      }
    }
    lastAgentRows = Object.values(statsAgents).sort((a, b) => b.total - a.total || a.nom.localeCompare(b.nom, "fr"));
    const tbody = document.getElementById("synAgentTableBody");
    if (!lastAgentRows.length) {
      tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#64748b;padding:16px;">Aucune donnée.</td></tr>';
      return;
    }
    tbody.innerHTML = lastAgentRows.map((a) => {
      const moy = a.delais.length ? Math.round(a.delais.reduce((x, y) => x + y, 0) / a.delais.length) + " j" : "—";
      return (
        '<tr class="syn-agent-row">' +
          "<td><strong>" + escapeHtml(a.nom) + "</strong></td>" +
          "<td>" + a.total + "</td>" +
          "<td>" + a.encours + "</td>" +
          "<td>" + a.cloturees + "</td>" +
          "<td>" + a.transmises + "</td>" +
          "<td>" + a.suites + "</td>" +
          "<td>" + moy + "</td>" +
        "</tr>"
      );
    }).join("");
  }

  async function refreshAll() {
    try {
      sessionCtx = await loadSessionContext();
    } catch (err) {
      sessionCtx = { agents: [], activeAgents: [], agentsById: {}, connectedAgent: null, isManager: false };
      applyRestrictedState();
      showBanner(bannerEl, formatGristError(err), "err");
      return;
    }

    if (!sessionCtx || !sessionCtx.isManager) {
      applyRestrictedState();
      return;
    }

    restrictedEl.classList.add("hidden");
    mainAppEl.classList.remove("hidden");
    btnExportCsvEl.classList.remove("hidden");
    btnPrintEl.classList.remove("hidden");
    renderSessionRoleBadge(sessionBadgeEl, sessionCtx);

    const [rawProcs, rawThemes] = await Promise.all([
      grist.docApi.fetchTable("Procedures"),
      grist.docApi.fetchTable("Referentiel_Themes"),
    ]);
    allProcs = tableToRows(rawProcs);
    const agents = (sessionCtx.agents || []).slice();
    const themes = tableToRows(rawThemes).filter((t) => t && t.Theme).sort((a, b) => String(a.Theme).localeCompare(String(b.Theme), "fr"));

    agentsById = {};
    for (const a of agents) agentsById[a.id] = a;
    themesById = {};
    for (const t of themes) themesById[t.id] = t;

    const prevY = synAnneeEl.value;
    const prevA = synAgentEl.value;
    const prevT = synThemeEl.value;
    const years = Array.from(new Set(allProcs.map((p) => Number(p.Annee_Ouverture) || 0).filter((y) => y > 0))).sort((a, b) => b - a);
    synAnneeEl.innerHTML = '<option value="">Toutes</option>' + years.map((y) => '<option value="' + y + '">' + y + "</option>").join("");
    synAnneeEl.value = prevY;
    synAgentEl.innerHTML = '<option value="">Tous</option>' + agents.map((a) => '<option value="' + a.id + '">' + escapeHtml(a.Nom) + "</option>").join("");
    synAgentEl.value = prevA;
    synThemeEl.innerHTML = '<option value="">Toutes</option>' + themes.map((t) => '<option value="' + t.id + '">' + escapeHtml(t.Theme) + "</option>").join("");
    synThemeEl.value = prevT;

    renderDashboard();
  }

  [synAnneeEl, synAgentEl, synThemeEl].forEach((el) => el.addEventListener("change", renderDashboard));
  document.getElementById("btnSynReset").addEventListener("click", () => {
    synAnneeEl.value = "";
    synAgentEl.value = "";
    synThemeEl.value = "";
    renderDashboard();
  });
  document.getElementById("btnSynRefresh").addEventListener("click", () => refreshAll().catch((e) => showBanner(bannerEl, formatGristError(e), "err")));
  btnPrintEl.addEventListener("click", () => {
    if (!sessionCtx.isManager) return;
    window.print();
  });
  btnExportCsvEl.addEventListener("click", () => {
    if (!sessionCtx.isManager) return;
    const headers = ["Agent", "Total", "En_cours_ou_a_transmettre", "Cloturees", "Transmises_parquet", "Suites_connues", "Delai_moyen_jours"];
    const rows = lastAgentRows.map((a) => [
      a.nom,
      a.total,
      a.encours,
      a.cloturees,
      a.transmises,
      a.suites,
      a.delais.length ? Math.round(a.delais.reduce((x, y) => x + y, 0) / a.delais.length) : "",
    ]);
    const today = new Date().toISOString().slice(0, 10);
    downloadCsv(CONFIG.csvPrefix + "_synthese_agents_" + today + ".csv", headers, rows);
  });

  grist.onRecords(() => {
    clearTimeout(reloadTimer);
    reloadTimer = setTimeout(() => {
      refreshAll().catch((err) => showBanner(bannerEl, formatGristError(err), "err"));
    }, 150);
  });

  refreshAll().catch((err) => showBanner(bannerEl, formatGristError(err), "err"));
})();
""".replace("__CFG_JSON__", cfg_json)

    return {
        "_html": envelopper_document_html("Synthèse et pilotage", body_html, extra_css=SYNTHESE_CSS),
        "_js": COMMON_JS_HELPERS + "\n" + js_body,
    }
