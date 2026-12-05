# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML principal « 📋 Registre des procédures »."""

import html
import json

from config import CSV_PREFIX, SERVICE_CODE, SERVICE_NOM, TRIBUNAL_DEFAUT
from widgets.commun import (
    CHOIX_NIVEAU_ALERTE,
    CHOIX_ORIENTATION,
    CHOIX_STATUT,
    CHOIX_TYPE_EVENEMENT,
    COMMON_JS_HELPERS,
    OPTIONS_ORIENTATION,
    OPTIONS_STATUT,
    envelopper_document_html,
    svg_icon,
)

REGISTRE_CSS = """
html, body {
  height: 100vh;
  overflow: hidden;
}
.sig-wrap {
  height: 100vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding-bottom: 10px;
}
.sig-header, .reg-kpis, .sig-filters, #regBanner {
  flex-shrink: 0;
}
.reg-kpis {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.reg-kpi-group {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  padding: 4px 6px;
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: 999px;
  box-shadow: var(--sig-shadow);
}
.reg-kpi-group-label {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--sig-muted);
  padding: 0 5px 0 7px;
}
.reg-kpi-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 1px solid transparent;
  background: #f4f6f9;
  color: #334155;
  border-radius: 999px;
  padding: 3px 9px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
}
.reg-kpi-pill:hover {
  background: #e8eef6;
  border-color: #cbd5e1;
}
.reg-kpi-pill.active {
  background: var(--sig-primary);
  border-color: var(--sig-primary);
  color: #ffffff;
}
.reg-kpi-pill.kpi-critique { background: #fff5f5; color: #b91c1c; border-color: #fecaca; }
.reg-kpi-pill.kpi-critique:hover { background: #fee2e2; }
.reg-kpi-pill.kpi-critique.active { background: #b91c1c; border-color: #b91c1c; color: #ffffff; }
.reg-kpi-pill.kpi-acompleter { background: #fffbeb; color: #92400e; border-color: #fde68a; }
.reg-kpi-pill.kpi-acompleter:hover { background: #fef3c7; }
.reg-kpi-pill.kpi-acompleter.active { background: #b45309; border-color: #b45309; color: #ffffff; }
.reg-kpi-pill.kpi-informatif { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }
.reg-kpi-pill.kpi-informatif.active { background: #475569; border-color: #475569; color: #ffffff; }
.reg-kpi-count {
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  background: rgba(15, 23, 42, 0.08);
}
.reg-kpi-pill.active .reg-kpi-count {
  background: rgba(255, 255, 255, 0.24);
  color: #ffffff;
}
.sig-filters {
  gap: 7px;
  padding: 8px 11px;
}
.reg-filter-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1 1 118px;
  min-width: 0;
}
.reg-filter-item label {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.02em;
  color: var(--sig-muted);
}
.reg-search-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.reg-search-wrap .sig-ico {
  position: absolute;
  left: 9px;
  color: #64748b;
  pointer-events: none;
}
.reg-search-wrap input {
  padding-left: 29px;
}
.reg-filter-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding-top: 13px;
}
.reg-filter-checks {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding-top: 11px;
}
.reg-filter-checks label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.reg-count-pill {
  font-size: 11.5px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: #334155;
  background: #f1f5f9;
  border: 1px solid var(--sig-border);
  border-radius: 999px;
  padding: 3px 9px;
  white-space: nowrap;
}
.reg-active-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 17px;
  height: 17px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--sig-primary);
  color: #ffffff;
  font-size: 10.5px;
  font-weight: 700;
}
#regTableWrap {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  position: relative;
}
#regTable {
  table-layout: fixed;
  width: 100%;
}
#regTable thead th {
  position: sticky;
  top: 0;
  z-index: 2;
}
#regTable thead th.sort-active {
  color: var(--sig-primary);
  background: #edf3fa;
}
.reg-row {
  cursor: pointer;
  transition: background-color 100ms ease;
}
.reg-row:hover td { background: #f6f9fd; }
.reg-row.selected td { background: #eaf2fa; }
.reg-primary {
  font-weight: 600;
  color: var(--sig-text);
  overflow-wrap: anywhere;
}
.reg-sub {
  font-size: 11px;
  color: var(--sig-muted);
  margin-top: 2px;
  overflow-wrap: anywhere;
}
.reg-sub-ellipsis {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.reg-natinf-list {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}
.reg-natinf-chip {
  display: inline-block;
  padding: 1px 5px;
  border-radius: 5px;
  background: #f1f5f9;
  border: 1px solid #d7e0eb;
  color: #1e293b;
  font-family: var(--sig-mono);
  font-size: 11px;
  font-weight: 700;
}
.reg-link-chip {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-left: 4px;
  padding: 1px 6px;
  border-radius: 999px;
  border: 1px solid #b8d4ee;
  background: #eaf2fa;
  color: #0d3c63;
  font-family: inherit;
  font-size: 10.5px;
  font-weight: 700;
  cursor: pointer;
  vertical-align: middle;
}
.reg-link-chip:hover {
  background: #d8e8f8;
  border-color: var(--sig-primary);
}
.reg-children-chip {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  margin-left: 4px;
  padding: 1px 6px;
  border-radius: 999px;
  border: 1px solid #cbd5e1;
  background: #f8fafc;
  color: #475569;
  font-size: 10.5px;
  font-weight: 600;
  vertical-align: middle;
}
.density-compact #regTable th {
  padding: 6px 8px;
  font-size: 11px;
}
.density-compact #regTable td {
  padding: 4px 8px;
  font-size: 12px;
  line-height: 1.32;
}
.density-compact .reg-sub {
  font-size: 10.5px;
  margin-top: 1px;
}
.reg-drawer-backdrop {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.42);
  backdrop-filter: blur(1px);
  z-index: 950;
  justify-content: flex-end;
}
.reg-drawer-backdrop.open { display: flex; }
.reg-drawer {
  width: min(720px, 100vw);
  height: 100vh;
  background: #f6f8fb;
  border-left: 1px solid var(--sig-border-strong);
  display: flex;
  flex-direction: column;
  box-shadow: -10px 0 28px rgba(15, 23, 42, 0.16);
}
.reg-drawer-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 16px;
  border-bottom: 1px solid var(--sig-border);
  background: var(--sig-surface);
  flex-shrink: 0;
}
.reg-drawer-badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 5px;
}
.reg-quick-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: #f8fafc;
  border-bottom: 1px solid var(--sig-border);
  flex-shrink: 0;
}
.reg-quick-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--sig-muted);
  margin-right: 2px;
}
.reg-quick-notice {
  background: var(--sig-primary-soft);
  border: 1px solid #b8d4ee;
  color: #0d3c63;
  border-radius: 8px;
  padding: 7px 10px;
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 600;
}
.reg-drawer-body {
  flex: 1 1 auto;
  overflow-y: auto;
  padding: 12px 16px 16px;
}
.reg-drawer-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 11px 16px;
  border-top: 1px solid var(--sig-border);
  background: var(--sig-surface);
  flex-shrink: 0;
}
.reg-alert-box {
  border-radius: 9px;
  padding: 10px 12px;
  margin-bottom: 12px;
  font-size: 12px;
  border: 1px solid var(--sig-warn-border);
  background: var(--sig-warn-bg);
  color: var(--sig-warn);
}
.reg-alert-box.alert-critique {
  background: #fef2f2;
  border-color: #fecaca;
  color: #991b1b;
}
.reg-alert-box.alert-acompleter {
  background: #fffbeb;
  border-color: #fde68a;
  color: #92400e;
}
.reg-alert-box.alert-informatif {
  background: #f1f5f9;
  border-color: #cbd5e1;
  color: #334155;
}
.reg-alert-items {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 7px;
}
.reg-alert-jump {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 8px;
  border-radius: 6px;
  border: 1px solid rgba(15, 23, 42, 0.14);
  background: rgba(255, 255, 255, 0.85);
  color: inherit;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.reg-alert-jump:hover { background: #ffffff; }
.reg-paste-details {
  background: #f8fafc;
  border: 1px dashed #b8c7da;
  border-radius: 10px;
  padding: 9px 12px;
  margin-bottom: 10px;
}
.reg-paste-details summary {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--sig-primary);
  list-style: none;
}
.reg-paste-details summary::-webkit-details-marker { display: none; }
.reg-paste-summary {
  margin-top: 6px;
  font-size: 11.5px;
  color: #334155;
  font-weight: 600;
}
.reg-step-card {
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: 10px;
  padding: 12px 14px 6px;
  margin-bottom: 10px;
  box-shadow: var(--sig-shadow);
}
details.reg-step-card {
  padding-bottom: 10px;
}
details.reg-step-card[open] {
  padding-bottom: 6px;
}
.reg-step-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 0 0 10px;
  padding-bottom: 7px;
  border-bottom: 1px solid #eef2f6;
  font-size: 13px;
  font-weight: 700;
  color: #1e293b;
}
summary.reg-step-head {
  cursor: pointer;
  list-style: none;
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}
summary.reg-step-head::-webkit-details-marker { display: none; }
details.reg-step-card[open] > summary.reg-step-head {
  margin-bottom: 10px;
  padding-bottom: 7px;
  border-bottom: 1px solid #eef2f6;
}
.reg-step-chevron {
  transition: transform 150ms ease;
  color: var(--sig-muted);
}
details[open] .reg-step-chevron {
  transform: rotate(180deg);
}
.reg-step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 999px;
  background: var(--sig-primary-soft);
  color: var(--sig-primary);
  border: 1px solid #b8d4ee;
  font-size: 11px;
  font-weight: 800;
  flex-shrink: 0;
}
.reg-dup-hint {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 5px;
  padding: 5px 8px;
  border-radius: 6px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  font-size: 11.5px;
  font-weight: 600;
}
.reg-field-flash {
  border-color: var(--sig-primary) !important;
  box-shadow: 0 0 0 4px rgba(19, 78, 126, 0.22) !important;
}
.reg-ac-wrap {
  position: relative;
}
.reg-ac-menu {
  display: none;
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 2px);
  max-height: 220px;
  overflow-y: auto;
  background: #ffffff;
  border: 1px solid var(--sig-border-strong);
  border-radius: 8px;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.14);
  z-index: 40;
  padding: 3px;
}
.reg-ac-menu.open { display: block; }
.reg-ac-item {
  display: block;
  width: 100%;
  text-align: left;
  padding: 6px 8px;
  border: none;
  background: transparent;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12px;
  color: var(--sig-text);
  cursor: pointer;
}
.reg-ac-item:hover,
.reg-ac-item.active {
  background: var(--sig-primary-soft);
  color: var(--sig-primary);
}
.reg-natinf-chips-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  margin-bottom: 6px;
}
.reg-chip-rm {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: 999px;
  background: var(--sig-primary-soft);
  border: 1px solid #b8d4ee;
  color: #0d3c63;
  font-family: var(--sig-mono);
  font-size: 11px;
  font-weight: 700;
}
.reg-chip-rm button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: inherit;
  cursor: pointer;
  padding: 0;
}
.reg-chip-freq {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid var(--sig-border-strong);
  background: #f8fafc;
  color: #334155;
  font-family: var(--sig-mono);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.reg-chip-freq:hover {
  background: #edf3fa;
  border-color: var(--sig-primary);
}
.reg-chip-freq.selected {
  background: var(--sig-primary);
  border-color: var(--sig-primary);
  color: #ffffff;
}
.reg-natinf-preview {
  background: #f8fafc;
  border: 1px solid var(--sig-border);
  border-radius: 7px;
  padding: 7px 10px;
  font-size: 11.5px;
  color: #334155;
  white-space: pre-line;
  margin-top: 4px;
  margin-bottom: 8px;
}
.reg-timeline {
  position: relative;
  padding-left: 16px;
  margin-bottom: 10px;
}
.reg-timeline::before {
  content: "";
  position: absolute;
  left: 5px;
  top: 4px;
  bottom: 4px;
  width: 2px;
  background: #dbe4ef;
}
.reg-evt-item {
  position: relative;
  background: #f8fafc;
  border: 1px solid var(--sig-border);
  border-radius: 8px;
  padding: 8px 10px;
  margin-bottom: 7px;
  font-size: 12px;
}
.reg-evt-item::before {
  content: "";
  position: absolute;
  left: -15px;
  top: 12px;
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--sig-primary);
  border: 2px solid #ffffff;
  box-shadow: 0 0 0 1px #b8d4ee;
}
"""


def generer_widget_registre():
    """Retourne {_html, _js} pour le registre interactif des procédures."""
    service_echappe = html.escape(SERVICE_NOM)
    code_echappe = html.escape(SERVICE_CODE)
    tribunal_echappe = html.escape(TRIBUNAL_DEFAUT)

    body_html = f"""  <div class="sig-wrap" id="regWrap">
    <div class="sig-header no-print">
      <div class="sig-title-row">
        <span class="sig-title-icon">{svg_icon("clipboard", 18)}</span>
        <div>
          <h1 class="sig-title">Registre des procédures judiciaires</h1>
          <p class="sig-subtitle">Suivi opérationnel et retours parquet — {service_echappe}</p>
        </div>
        <span class="sig-role-badge sig-role-agent" id="regSessionBadge">Session...</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;">
        <button type="button" class="sig-btn sig-btn-sm" id="btnDensityToggle" title="Basculer entre affichage confortable et compact">{svg_icon("density", 14)} <span id="densityToggleLabel">Confortable</span></button>
        <button type="button" class="sig-btn" id="btnRefresh">{svg_icon("refresh", 14)} Actualiser</button>
        <button type="button" class="sig-btn" id="btnExportCsv">{svg_icon("download", 14)} Exporter CSV</button>
        <button type="button" class="sig-btn" id="btnExportParquet">{svg_icon("scale", 14)} Export Parquet</button>
        <button type="button" class="sig-btn sig-btn-primary" id="btnNewProc" title="Raccourci : touche N">{svg_icon("plus", 14)} Nouvelle procédure</button>
      </div>
    </div>

    <div id="regBanner" class="sig-banner no-print" role="status"></div>

    <div class="reg-kpis no-print" id="regKpiBar">
      <div class="reg-kpi-group">
        <span class="reg-kpi-group-label">Avancement</span>
        <button type="button" class="reg-kpi-pill active" data-kpi="all">Total <span class="reg-kpi-count" id="kpiTotal">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="encours">En cours <span class="reg-kpi-count" id="kpiEncours">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="apresenter">À transmettre <span class="reg-kpi-count" id="kpiApresenter">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="transmise">Transmises <span class="reg-kpi-count" id="kpiTransmise">0</span></button>
      </div>
      <div class="reg-kpi-group">
        <span class="reg-kpi-group-label">Suites</span>
        <button type="button" class="reg-kpi-pill" data-kpi="compPenale">Compositions <span class="reg-kpi-count" id="kpiCompPenale">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="transPenale">Transactions <span class="reg-kpi-count" id="kpiTransPenale">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="poursuites">Poursuites <span class="reg-kpi-count" id="kpiPoursuites">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="css">CSS <span class="reg-kpi-count" id="kpiCss">0</span></button>
        <button type="button" class="reg-kpi-pill" data-kpi="complements">Compléments <span class="reg-kpi-count" id="kpiComplements">0</span></button>
      </div>
      <div class="reg-kpi-group">
        <span class="reg-kpi-group-label">Qualité</span>
        <button type="button" class="reg-kpi-pill kpi-critique" data-kpi="critiques">{svg_icon("alert-circle", 12)} Critiques <span class="reg-kpi-count" id="kpiCritiques">0</span></button>
        <button type="button" class="reg-kpi-pill kpi-acompleter" data-kpi="aCompleter">{svg_icon("alert-triangle", 12)} À compléter <span class="reg-kpi-count" id="kpiACompleter">0</span></button>
        <button type="button" class="reg-kpi-pill kpi-informatif" data-kpi="informatifs">{svg_icon("info", 12)} Informatif <span class="reg-kpi-count" id="kpiInformatifs">0</span></button>
      </div>
    </div>

    <div class="sig-filters no-print" id="regFilters">
      <div class="reg-filter-item" style="flex:2 1 220px;">
        <label for="fSearch">Recherche rapide (/)</label>
        <div class="reg-search-wrap">
          {svg_icon("search", 14)}
          <input type="search" class="sig-input" id="fSearch" placeholder="N° procédure, OSCEAN, parquet, mis en cause, commune, NATINF...">
        </div>
      </div>
      <div class="reg-filter-item" style="flex:0 1 92px;">
        <label for="fAnnee">Année</label>
        <select class="sig-select" id="fAnnee"><option value="">Toutes</option></select>
      </div>
      <div class="reg-filter-item">
        <label for="fAgent">Agent</label>
        <select class="sig-select" id="fAgent"><option value="">Tous</option></select>
      </div>
      <div class="reg-filter-item">
        <label for="fStatut">Statut</label>
        <select class="sig-select" id="fStatut"><option value="">Tous</option></select>
      </div>
      <div class="reg-filter-item">
        <label for="fOrientation">Orientation</label>
        <select class="sig-select" id="fOrientation"><option value="">Toutes</option></select>
      </div>
      <div class="reg-filter-item">
        <label for="fTheme">Thématique PDC</label>
        <select class="sig-select" id="fTheme"><option value="">Toutes</option></select>
      </div>
      <div class="reg-filter-item" style="flex:0 1 124px;">
        <label for="fNiveauAlerte">Qualité</label>
        <select class="sig-select" id="fNiveauAlerte">
          <option value="">Tous niveaux</option>
          <option value="Critique">Critique</option>
          <option value="À compléter">À compléter</option>
          <option value="Informatif">Informatif</option>
          <option value="OK">OK</option>
        </select>
      </div>
      <div class="reg-filter-checks">
        <label><input type="checkbox" id="fOnlyComplements"> Compléments seuls</label>
        <label><input type="checkbox" id="fOnlyAnomalies"> Alertes seules</label>
      </div>
      <div class="reg-filter-actions">
        <button type="button" class="sig-btn sig-btn-sm sig-btn-toggle hidden" id="btnOnlyMine" title="Filtrer sur mes procédures en tant qu'enquêteur">{svg_icon("user", 13)} Mes dossiers</button>
        <span class="reg-count-pill" id="regCountLabel">0 / 0</span>
        <button type="button" class="sig-btn sig-btn-sm" id="btnResetFilters">{svg_icon("reset", 13)} Réinitialiser <span class="reg-active-count hidden" id="regActiveFiltersBadge">0</span></button>
      </div>
    </div>

    <div class="sig-table-wrap" id="regTableWrap">
      <table class="sig-table" id="regTable">
        <colgroup>
          <col style="width:18%;">
          <col style="width:18%;">
          <col style="width:13%;">
          <col style="width:11%;">
          <col style="width:12%;">
          <col style="width:18%;">
          <col style="width:10%;">
        </colgroup>
        <thead>
          <tr>
            <th class="sig-th-sort" data-sort="Num_Procedure">Procédure</th>
            <th class="sig-th-sort" data-sort="Commune_Nom">Affaire et lieu</th>
            <th>Infractions</th>
            <th class="sig-th-sort" data-sort="Agent_Nom">Enquêteur</th>
            <th class="sig-th-sort" data-sort="Date_Ouverture">Dates</th>
            <th class="sig-th-sort" data-sort="Statut">Avancement et parquet</th>
            <th class="sig-th-sort" data-sort="Niveau_Alerte_Calcul">Qualité</th>
          </tr>
        </thead>
        <tbody id="regTableBody">
          <tr><td colspan="7" style="text-align:center;color:#64748b;padding:24px;">Chargement des procédures...</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <div id="regDrawerBackdrop" class="reg-drawer-backdrop no-print" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
    <div class="reg-drawer" id="regDrawer">
      <div class="reg-drawer-head">
        <div style="min-width:0;flex:1;">
          <h2 id="drawerTitle" style="margin:0;font-size:15.5px;">Fiche procédure</h2>
          <div id="drawerSub" style="font-size:11.5px;color:#64748b;margin-top:2px;"></div>
          <div class="reg-drawer-badges">
            <span id="drawerStatusBadge"></span>
            <span id="drawerAlertBadge"></span>
            <button type="button" class="reg-link-chip hidden" id="drawerParentLink"></button>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;flex-shrink:0;">
          <button type="button" class="sig-btn sig-btn-sm hidden" id="btnNewComplement" title="Créer un complément rattaché à la procédure mère racine">{svg_icon("plus", 13)} + Complément d'enquête</button>
          <button type="button" class="sig-btn sig-btn-sm" id="btnCloseDrawer" aria-label="Fermer le tiroir">{svg_icon("x", 14)} Fermer</button>
        </div>
      </div>

      <div class="reg-quick-bar hidden" id="drawerQuickActions">
        <span class="reg-quick-label">{svg_icon("zap", 12)} Actions rapides</span>
        <button type="button" class="sig-btn sig-btn-sm" data-quick-action="apresenter">{svg_icon("check", 12)} Marquer à transmettre</button>
        <button type="button" class="sig-btn sig-btn-sm" data-quick-action="cloturer">{svg_icon("calendar", 12)} Clôturer aujourd'hui</button>
        <button type="button" class="sig-btn sig-btn-sm" data-quick-action="transmettre">{svg_icon("send", 12)} Transmettre au parquet</button>
        <button type="button" class="sig-btn sig-btn-sm" data-quick-action="suite">{svg_icon("scale", 12)} Saisir une suite</button>
      </div>

      <div class="reg-drawer-body" id="regDrawerBody">
        <div id="drawerErr" class="sig-banner" role="alert"></div>
        <div id="drawerQuickNotice" class="reg-quick-notice hidden" role="status"></div>
        <div id="drawerAnomaliesBox" class="reg-alert-box hidden"></div>

        <details id="osceanPasteDetails" class="reg-paste-details hidden">
          <summary>{svg_icon("copy", 14)} Coller un texte OSCEAN (pré-remplissage sans écrasement) <span style="margin-left:auto;">{svg_icon("chevron-down", 14)}</span></summary>
          <div style="margin-top:8px;">
            <textarea id="inOsceanPaste" class="sig-textarea" rows="3" placeholder="Collez ici un extrait OSCEAN contenant le n° OF..., la date, la commune ou les codes NATINF..."></textarea>
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:6px;">
              <span id="osceanPasteSummary" class="reg-paste-summary"></span>
              <button type="button" class="sig-btn sig-btn-sm sig-btn-primary" id="btnAnalyzeOscean">{svg_icon("zap", 12)} Analyser et pré-remplir</button>
            </div>
          </div>
        </details>

        <form id="drawerForm" novalidate>
          <div class="reg-step-card">
            <div class="reg-step-head"><span><span class="reg-step-num">1</span> Saisie essentielle (retour de terrain)</span></div>
            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inNumProc">N° procédure *</label>
                <input type="text" id="inNumProc" class="sig-mono" required placeholder="{code_echappe}-2026-PJ-0001">
                <div id="numProcDupHint" class="reg-dup-hint hidden"></div>
              </div>
              <div class="sig-field">
                <label for="inNumOscean">N° dossier OSCEAN (facultatif)</label>
                <input type="text" id="inNumOscean" class="sig-mono" placeholder="OF20260101-1">
              </div>
            </div>

            <div class="sig-grid-3">
              <div class="sig-field">
                <label for="inAgent">Agent enquêteur *</label>
                <select id="inAgent" required></select>
              </div>
              <div class="sig-field">
                <label for="inDateOuverture">Date d'ouverture</label>
                <input type="date" id="inDateOuverture">
              </div>
              <div class="sig-field">
                <label for="inCommuneInput">Commune</label>
                <div class="reg-ac-wrap">
                  <input type="text" id="inCommuneInput" autocomplete="off" placeholder="Taper sans accents...">
                  <div id="communeAcMenu" class="reg-ac-menu" role="listbox"></div>
                </div>
              </div>
            </div>

            <div class="sig-field">
              <label for="inMisEnCause">Mis en cause</label>
              <input type="text" id="inMisEnCause">
            </div>

            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inCodesNatinf">Codes NATINF (séparés par _)</label>
                <input type="text" id="inCodesNatinf" class="sig-mono" placeholder="Ex. 10415_10417">
              </div>
              <div class="sig-field">
                <label for="natinfQuickSearch">Rechercher et ajouter un code NATINF</label>
                <div style="display:flex;gap:6px;">
                  <div class="reg-ac-wrap" style="flex:1;">
                    <input type="text" id="natinfQuickSearch" autocomplete="off" placeholder="Code ou mot-clé...">
                    <div id="natinfAcMenu" class="reg-ac-menu" role="listbox"></div>
                  </div>
                  <button type="button" class="sig-btn" id="btnAddNatinf">{svg_icon("plus", 13)} Ajouter</button>
                </div>
              </div>
            </div>
            <div id="natinfSelectedChips" class="reg-natinf-chips-row hidden"></div>
            <div style="margin-bottom:6px;">
              <div style="font-size:11px;font-weight:700;color:var(--sig-muted);margin-bottom:4px;">Codes fréquents du service (1 clic) :</div>
              <div id="natinfFrequentChips" class="reg-natinf-chips-row"></div>
            </div>
            <div id="natinfPreview" class="reg-natinf-preview hidden"></div>

            <div class="sig-field">
              <label for="inDescription">Description courte de la procédure</label>
              <textarea id="inDescription" rows="2"></textarea>
            </div>
          </div>

          <details class="reg-step-card" id="secDetailsTerrain">
            <summary class="reg-step-head">
              <span><span class="reg-step-num">2</span> Compléter les détails (terrain, complément, thématique)</span>
              <span class="reg-step-chevron">{svg_icon("chevron-down", 15)}</span>
            </summary>
            <div class="sig-grid-2">
              <div class="sig-field">
                <label style="display:flex;align-items:center;gap:6px;padding-top:18px;">
                  <input type="checkbox" id="inEstComplement"> Complément d'enquête
                </label>
              </div>
              <div class="sig-field" id="grpParente">
                <label for="inProcedureParente">Procédure parente</label>
                <select id="inProcedureParente"><option value="">Aucune</option></select>
              </div>
            </div>

            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inCoEnqueteurs">Co-enquêteurs</label>
                <input type="text" id="inCoEnqueteurs" placeholder="Noms ou trigrammes">
              </div>
              <div class="sig-field">
                <label for="inPartieCivile">Partie civile</label>
                <input type="text" id="inPartieCivile">
              </div>
            </div>

            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inTheme">Thématique PDC</label>
                <select id="inTheme"></select>
              </div>
              <div class="sig-field">
                <label for="inLocalisationObjet">Localisation et objet</label>
                <input type="text" id="inLocalisationObjet" placeholder="Lieu-dit, cours d'eau, précision terrain...">
              </div>
            </div>
          </details>

          <details class="reg-step-card" id="secDetailsParquet">
            <summary class="reg-step-head">
              <span><span class="reg-step-num">3</span> Clôture, transmission parquet et audience</span>
              <span class="reg-step-chevron">{svg_icon("chevron-down", 15)}</span>
            </summary>
            <div class="sig-grid-3">
              <div class="sig-field">
                <label for="inStatut">Statut *</label>
                <select id="inStatut" required></select>
              </div>
              <div class="sig-field">
                <label for="inDateCloture">Date de clôture</label>
                <input type="date" id="inDateCloture">
              </div>
              <div class="sig-field">
                <label for="inDateTransmission">Transmission parquet</label>
                <input type="date" id="inDateTransmission">
              </div>
            </div>

            <div class="sig-field">
              <label for="inEcheanceNote">Échéance / Note d'avancement</label>
              <input type="text" id="inEcheanceNote" placeholder="Ex. Réunion traitement octobre">
            </div>

            <div class="sig-grid-3">
              <div class="sig-field">
                <label for="inNumParquet">N° parquet</label>
                <input type="text" id="inNumParquet" class="sig-mono" placeholder="26042/58">
              </div>
              <div class="sig-field">
                <label for="inNumParquetComp">N° parquet complémentaire</label>
                <input type="text" id="inNumParquetComp" class="sig-mono">
              </div>
              <div class="sig-field">
                <label for="inTribunal">Tribunal</label>
                <input type="text" id="inTribunal" value="{tribunal_echappe}">
              </div>
            </div>

            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inOrientation">Orientation parquet</label>
                <select id="inOrientation"><option value="">Non définie</option></select>
              </div>
              <div class="sig-field">
                <label for="inDateAudience">Date d'audience</label>
                <input type="date" id="inDateAudience">
              </div>
            </div>

            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inOrientationDetails">Détails de l'orientation</label>
                <input type="text" id="inOrientationDetails">
              </div>
              <div class="sig-field">
                <label for="inDecisionAudience">Décision d'audience</label>
                <input type="text" id="inDecisionAudience">
              </div>
            </div>
          </details>
        </form>

        <div id="drawerEventsSection" class="reg-step-card hidden">
          <div class="reg-step-head"><span><span class="reg-step-num">4</span> Journal chronologique de suivi</span></div>
          <div id="drawerEventsList" class="reg-timeline"></div>
          <div style="padding:10px;background:#f8fafc;border:1px solid var(--sig-border);border-radius:8px;margin-bottom:10px;">
            <div class="sig-grid-2">
              <div class="sig-field">
                <label for="inEvtDate">Date</label>
                <input type="date" id="inEvtDate">
              </div>
              <div class="sig-field">
                <label for="inEvtType">Type d'événement</label>
                <select id="inEvtType"></select>
              </div>
            </div>
            <div class="sig-field">
              <label for="inEvtComment">Commentaire / retour parquet</label>
              <textarea id="inEvtComment" rows="2" placeholder="Note rapide sans ressaisir le statut..."></textarea>
            </div>
            <div style="display:flex;justify-content:flex-end;">
              <button type="button" class="sig-btn sig-btn-sm" id="btnAddEvent">{svg_icon("plus", 13)} Ajouter au journal</button>
            </div>
          </div>
        </div>
      </div>
      <div class="reg-drawer-foot">
        <button type="button" class="sig-btn sig-btn-danger hidden" id="btnDeleteProc">{svg_icon("trash", 14)} Supprimer</button>
        <div style="display:flex;align-items:center;gap:8px;margin-left:auto;">
          <span style="font-size:11px;color:var(--sig-muted);">Ctrl+Entrée</span>
          <button type="button" class="sig-btn" id="btnCancelDrawer">Annuler</button>
          <button type="submit" form="drawerForm" class="sig-btn sig-btn-primary" id="btnSaveProc">Enregistrer</button>
        </div>
      </div>
    </div>
  </div>

  <div id="regDeleteBackdrop" class="sig-modal-backdrop no-print" role="dialog" aria-modal="true" aria-labelledby="regDeleteTitle">
    <div class="sig-modal" style="max-width:460px;">
      <h2 id="regDeleteTitle" style="margin:0 0 8px;font-size:16px;color:#991b1b;">Confirmer la suppression</h2>
      <p id="regDeleteMsg" style="margin:0 0 12px;color:#334155;"></p>
      <div id="regDeleteErr" class="sig-banner" role="alert"></div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button type="button" class="sig-btn" id="btnCancelDeleteProc">Annuler</button>
        <button type="button" class="sig-btn sig-btn-danger" id="btnConfirmDeleteProc">Supprimer définitivement</button>
      </div>
    </div>
  </div>"""

    cfg_json = json.dumps(
        {
            "csvPrefix": CSV_PREFIX,
            "serviceCode": SERVICE_CODE,
            "tribunalDefaut": TRIBUNAL_DEFAUT,
            "densityKey": f"{CSV_PREFIX}_registre_density",
            "statuts": CHOIX_STATUT,
            "statutPalette": OPTIONS_STATUT["choiceOptions"],
            "orientations": CHOIX_ORIENTATION,
            "orientationPalette": OPTIONS_ORIENTATION["choiceOptions"],
            "niveauxAlerte": CHOIX_NIVEAU_ALERTE,
            "typesEvenement": CHOIX_TYPE_EVENEMENT,
        },
        ensure_ascii=False,
    )

    js_pure = r"""
function computeNextProcedureNumber(records, year, serviceCode) {
  const y = Number(year) || new Date().getFullYear();
  const code = String(serviceCode || (typeof CONFIG !== "undefined" && CONFIG.serviceCode) || "SD00").trim();
  const escaped = code.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const prefix = code + "-" + y + "-PJ-";
  const re = new RegExp("^" + escaped + "-" + y + "-PJ-(\\d+)", "i");
  let maxRank = 0;
  for (const r of records || []) {
    const num = String((r && r.Num_Procedure) || "").trim();
    const m = num.match(re);
    if (m) {
      const rank = Number(m[1]) || 0;
      if (rank > maxRank) maxRank = rank;
    }
  }
  return prefix + String(maxRank + 1).padStart(4, "0");
}

function findProcedureNumberConflict(records, numProc, excludeId) {
  const target = normalizeText(numProc || "");
  if (!target) return null;
  const exId = Number(excludeId) || 0;
  for (const r of records || []) {
    if (!r) continue;
    if (exId && Number(r.id) === exId) continue;
    if (normalizeText(r.Num_Procedure || "") === target) return r;
  }
  return null;
}

function resolveRootProcedure(proc, records) {
  if (!proc) return null;
  const byId = {};
  for (const r of records || []) {
    if (r && r.id) byId[Number(r.id)] = r;
  }
  const seen = new Set();
  let cur = proc;
  while (cur && cur.Procedure_Parente) {
    const pid = Number(cur.Procedure_Parente);
    if (!pid || seen.has(pid) || !byId[pid]) break;
    seen.add(Number(cur.id) || 0);
    cur = byId[pid];
  }
  return cur;
}

function buildComplementPrefill(sourceProc, records, defaultTribunal) {
  if (!sourceProc) return null;
  const root = resolveRootProcedure(sourceProc, records) || sourceProc;
  const rootNumRaw = String(root.Num_Procedure || "").trim();
  const baseNum = rootNumRaw.replace(/-Compl[eé]ment-\d+$/i, "");
  const baseNorm = normalizeText(baseNum);
  let maxRank = 0;
  for (const r of records || []) {
    if (!r) continue;
    const num = String(r.Num_Procedure || "").trim();
    const sameRoot = Number(r.Procedure_Parente) === Number(root.id);
    const m = num.match(/^(.*?)-Compl[eé]ment-(\d+)$/i);
    if (m) {
      const prefixNorm = normalizeText(m[1]);
      if (sameRoot || (baseNorm && prefixNorm === baseNorm)) {
        const rank = Number(m[2]) || 0;
        if (rank > maxRank) maxRank = rank;
      }
    }
  }
  const nextNum = (baseNum || rootNumRaw) + "-Complément-" + (maxRank + 1);
  return {
    Est_Complement: true,
    Procedure_Parente: Number(root.id) || 0,
    Parent_Num_Proc: rootNumRaw,
    Num_Procedure: nextNum,
    Num_Dossier_OSCEAN: root.Num_Dossier_OSCEAN || sourceProc.Num_Dossier_OSCEAN || "",
    Num_Parquet: root.Num_Parquet || sourceProc.Num_Parquet || "",
    Mis_En_Cause: root.Mis_En_Cause || sourceProc.Mis_En_Cause || "",
    Commune: root.Commune || sourceProc.Commune || 0,
    Commune_Nom: root.Commune_Nom || sourceProc.Commune_Nom || "",
    Theme_PDC: root.Theme_PDC || sourceProc.Theme_PDC || 0,
    Codes_NATINF: root.Codes_NATINF || sourceProc.Codes_NATINF || "",
    Tribunal: root.Tribunal || sourceProc.Tribunal || defaultTribunal || (typeof CONFIG !== "undefined" && CONFIG.tribunalDefaut) || "TJ Chef-lieu",
  };
}

function normalizeNatinfCodesList(rawStr) {
  const parts = String(rawStr || "").split(/[\s_;,]+/).map((s) => s.trim()).filter(Boolean);
  const seen = new Set();
  const res = [];
  for (const code of parts) {
    if (!seen.has(code)) {
      seen.add(code);
      res.push(code);
    }
  }
  return res;
}

function computeTopNatinfCodes(records, limit) {
  const maxItems = limit || 8;
  const counts = {};
  for (const r of records || []) {
    const codes = normalizeNatinfCodesList(r && r.Codes_NATINF);
    for (const c of codes) {
      if (c === "99999") continue;
      counts[c] = (counts[c] || 0) + 1;
    }
  }
  return Object.entries(counts)
    .map(([code, count]) => ({ code, count }))
    .sort((a, b) => b.count - a.count || a.code.localeCompare(b.code, "fr", { numeric: true }))
    .slice(0, maxItems);
}

function searchReferenceItems(items, query, getSearchText, limit) {
  const maxItems = limit || 12;
  const q = normalizeText(query || "");
  const tokens = q ? q.split(" ").filter(Boolean) : [];
  const list = [];
  for (const it of items || []) {
    if (!it) continue;
    const txt = normalizeText(getSearchText(it));
    if (!tokens.length) {
      list.push({ item: it, score: 0 });
      continue;
    }
    if (!tokens.every((tok) => txt.includes(tok))) continue;
    let score = 1;
    if (txt.startsWith(q)) score = 3;
    else if (txt.split(" ").some((w) => w.startsWith(tokens[0]))) score = 2;
    list.push({ item: it, score });
  }
  list.sort((a, b) => b.score - a.score || String(getSearchText(a.item)).localeCompare(String(getSearchText(b.item)), "fr"));
  return list.slice(0, maxItems).map((x) => x.item);
}

function parseOsceanTextBlock(rawText, communesList, natinfByCode) {
  const txt = String(rawText || "");
  const res = {
    numOscean: "",
    dateOuverture: "",
    codesNatinf: [],
    communeId: 0,
    communeNom: "",
  };
  if (!txt.trim()) return res;

  let cleanedForCodes = txt;

  const mOsc = txt.match(/\b((?:OF|AF|ON)\d{8}-\d+)\b/i);
  if (mOsc) {
    res.numOscean = mOsc[1].toUpperCase();
    cleanedForCodes = cleanedForCodes.replace(mOsc[0], " ");
  }

  const mDateFr = txt.match(/\b(\d{2})\/(\d{2})\/(\d{4})\b/);
  const mDateIso = txt.match(/\b(\d{4})-(\d{2})-(\d{2})\b/);
  if (mDateFr) {
    res.dateOuverture = mDateFr[3] + "-" + mDateFr[2] + "-" + mDateFr[1];
    cleanedForCodes = cleanedForCodes.replace(mDateFr[0], " ");
  } else if (mDateIso) {
    res.dateOuverture = mDateIso[1] + "-" + mDateIso[2] + "-" + mDateIso[3];
    cleanedForCodes = cleanedForCodes.replace(mDateIso[0], " ");
  } else if (res.numOscean) {
    const md = res.numOscean.match(/^(?:OF|AF|ON)(\d{4})(\d{2})(\d{2})-/);
    if (md && Number(md[2]) >= 1 && Number(md[2]) <= 12 && Number(md[3]) >= 1 && Number(md[3]) <= 31) {
      res.dateOuverture = md[1] + "-" + md[2] + "-" + md[3];
    }
  }

  const communesSorted = (communesList || []).slice().sort((a, b) => String(b.Commune || "").length - String(a.Commune || "").length);
  const mInsee = txt.match(/\b(\d{5})\s*-\s*([^\r\n,;]+)/);
  if (mInsee) {
    const insee = mInsee[1];
    const comPartNorm = normalizeText(mInsee[2]);
    const matchInsee = communesSorted.find((c) => String(c.Code_INSEE || "").trim() === insee)
      || communesSorted.find((c) => comPartNorm.startsWith(normalizeText(c.Commune)));
    if (matchInsee) {
      res.communeId = Number(matchInsee.id) || 0;
      res.communeNom = matchInsee.Commune || "";
      cleanedForCodes = cleanedForCodes.replace(insee, " ");
    }
  }
  if (!res.communeNom) {
    const padded = " " + normalizeText(txt).replace(/[^a-z0-9]/g, " ") + " ";
    for (const c of communesSorted) {
      const key = normalizeText(c.Commune).replace(/[^a-z0-9]/g, " ").trim();
      if (key.length < 3) continue;
      if (padded.includes(" " + key + " ")) {
        res.communeId = Number(c.id) || 0;
        res.communeNom = c.Commune || "";
        break;
      }
    }
  }

  const natinfMap = natinfByCode || {};
  const seenCodes = new Set();
  const codeMatches = cleanedForCodes.match(/\b\d{2,5}\b/g) || [];
  for (const code of codeMatches) {
    if (code === "99999" || seenCodes.has(code)) continue;
    if (natinfMap[code]) {
      seenCodes.add(code);
      res.codesNatinf.push(code);
    }
  }

  return res;
}

function buildDisplayRecords(rawProcs, lookups) {
  const agentsById = (lookups && lookups.agentsById) || {};
  const communesById = (lookups && lookups.communesById) || {};
  const themesById = (lookups && lookups.themesById) || {};
  const procsById = {};
  const childrenCountById = {};
  for (const p of rawProcs || []) {
    if (p && p.id) procsById[p.id] = p;
    if (p && p.Est_Complement === true && p.Procedure_Parente) {
      const pid = Number(p.Procedure_Parente);
      if (pid > 0) childrenCountById[pid] = (childrenCountById[pid] || 0) + 1;
    }
  }

  return (rawProcs || []).map((p) => {
    const ag = agentsById[p.Agent_Enqueteur];
    const com = communesById[p.Commune];
    const th = themesById[p.Theme_PDC];
    const parent = procsById[p.Procedure_Parente];

    const agentNom = ag ? (ag.Nom || "") : "";
    const communeNom = com ? (com.Commune || "") : "";
    const themeNom = th ? (th.Theme || "") : "";
    const parentNum = parent ? (parent.Num_Procedure || "") : "";
    const anomalies = String(p.Anomalies_Detectees || "").trim();
    const niveauAlerte = computeAlertLevel(p);
    const annee = Number(p.Annee_Ouverture) || 0;

    const searchBlob = normalizeText([
      p.Num_Procedure,
      p.Num_Dossier_OSCEAN,
      p.Num_Parquet,
      p.Num_Parquet_Complementaire,
      p.Mis_En_Cause,
      p.Partie_Civile,
      communeNom,
      p.Codes_NATINF,
      p.Libelles_NATINF,
      p.Localisation_Objet,
      p.Description,
      p.Echeance_Note,
      agentNom,
      themeNom,
      p.Orientation_Parquet,
      p.Orientation_Details,
      p.Decision_Audience,
      anomalies,
      niveauAlerte,
    ].join(" "));

    return Object.assign({}, p, {
      Agent_Nom: agentNom,
      Commune_Nom: communeNom,
      Theme_Nom: themeNom,
      Parent_Num_Proc: parentNum,
      Children_Count: childrenCountById[p.id] || 0,
      Annee_Calcul: annee,
      Niveau_Alerte_Calcul: niveauAlerte,
      Est_Anomalie: niveauAlerte !== "OK" || anomalies.length > 0,
      Search_Blob: searchBlob,
    });
  });
}

function computeKpis(records) {
  const res = {
    total: 0,
    encours: 0,
    apresenter: 0,
    transmise: 0,
    compPenale: 0,
    transPenale: 0,
    poursuites: 0,
    css: 0,
    complements: 0,
    anomalies: 0,
    critiques: 0,
    aCompleter: 0,
    informatifs: 0,
  };
  for (const r of records || []) {
    res.total += 1;
    if (r.Statut === "En cours d'enquête") res.encours += 1;
    if (r.Statut === "À présenter / À transmettre") res.apresenter += 1;
    if (r.Statut === "Transmise parquet") res.transmise += 1;
    if (r.Orientation_Parquet === "Composition pénale") res.compPenale += 1;
    if (r.Orientation_Parquet === "Transaction pénale") res.transPenale += 1;
    if (
      r.Orientation_Parquet === "Poursuite judiciaire" ||
      r.Orientation_Parquet === "Convocation au tribunal" ||
      r.Orientation_Parquet === "Ordonnance pénale" ||
      r.Orientation_Parquet === "CRPC"
    ) {
      res.poursuites += 1;
    }
    if (r.Orientation_Parquet === "Classement sans suite") res.css += 1;
    if (r.Est_Complement === true) res.complements += 1;
    if (r.Est_Anomalie) res.anomalies += 1;
    const niv = r.Niveau_Alerte_Calcul || computeAlertLevel(r);
    if (niv === "Critique") res.critiques += 1;
    if (niv === "À compléter") res.aCompleter += 1;
    if (niv === "Informatif") res.informatifs += 1;
  }
  return res;
}

function matchesKpi(r, kpiKey) {
  if (!kpiKey || kpiKey === "all") return true;
  if (kpiKey === "encours") return r.Statut === "En cours d'enquête";
  if (kpiKey === "apresenter") return r.Statut === "À présenter / À transmettre";
  if (kpiKey === "transmise") return r.Statut === "Transmise parquet";
  if (kpiKey === "compPenale") return r.Orientation_Parquet === "Composition pénale";
  if (kpiKey === "transPenale") return r.Orientation_Parquet === "Transaction pénale";
  if (kpiKey === "poursuites") {
    return (
      r.Orientation_Parquet === "Poursuite judiciaire" ||
      r.Orientation_Parquet === "Convocation au tribunal" ||
      r.Orientation_Parquet === "Ordonnance pénale" ||
      r.Orientation_Parquet === "CRPC"
    );
  }
  if (kpiKey === "css") return r.Orientation_Parquet === "Classement sans suite";
  if (kpiKey === "complements") return r.Est_Complement === true;
  if (kpiKey === "anomalies") return Boolean(r.Est_Anomalie);
  const niv = r.Niveau_Alerte_Calcul || computeAlertLevel(r);
  if (kpiKey === "critiques") return niv === "Critique";
  if (kpiKey === "aCompleter") return niv === "À compléter";
  if (kpiKey === "informatifs") return niv === "Informatif";
  return true;
}

function countActiveFilters(state) {
  const st = state || {};
  let count = 0;
  if (normalizeText(st.search || "")) count += 1;
  if (st.annee) count += 1;
  if (st.agentId) count += 1;
  if (st.statut) count += 1;
  if (st.orientation) count += 1;
  if (st.themeId) count += 1;
  if (st.niveauAlerte) count += 1;
  if (st.onlyComplements) count += 1;
  if (st.onlyAnomalies) count += 1;
  if (st.onlyMine) count += 1;
  if (st.kpi && st.kpi !== "all") count += 1;
  return count;
}

function filterProcedures(records, state) {
  const st = state || {};
  const q = normalizeText(st.search || "");
  const annee = st.annee ? Number(st.annee) : 0;
  const agentId = st.agentId ? Number(st.agentId) : 0;
  const statut = st.statut || "";
  const orientation = st.orientation || "";
  const themeId = st.themeId ? Number(st.themeId) : 0;
  const niveauAlerte = st.niveauAlerte || "";
  const onlyComplements = Boolean(st.onlyComplements);
  const onlyAnomalies = Boolean(st.onlyAnomalies);
  const onlyMine = Boolean(st.onlyMine);
  const connectedAgentId = st.connectedAgentId ? Number(st.connectedAgentId) : 0;
  const kpi = st.kpi || "all";

  return (records || []).filter((r) => {
    if (!matchesKpi(r, kpi)) return false;
    if (annee && Number(r.Annee_Calcul) !== annee) return false;
    if (agentId && Number(r.Agent_Enqueteur) !== agentId) return false;
    if (onlyMine && connectedAgentId && Number(r.Agent_Enqueteur) !== connectedAgentId) return false;
    if (statut && r.Statut !== statut) return false;
    if (orientation && r.Orientation_Parquet !== orientation) return false;
    if (themeId && Number(r.Theme_PDC) !== themeId) return false;
    if (niveauAlerte && (r.Niveau_Alerte_Calcul || computeAlertLevel(r)) !== niveauAlerte) return false;
    if (onlyComplements && r.Est_Complement !== true) return false;
    if (onlyAnomalies && !r.Est_Anomalie) return false;
    if (q && !(r.Search_Blob || "").includes(q)) return false;
    return true;
  });
}

function sortProcedures(records, sortKey, sortDir) {
  const dir = sortDir === "asc" ? 1 : -1;
  const key = sortKey || "Date_Ouverture";
  const levelRank = { "Critique": 1, "À compléter": 2, "Informatif": 3, "OK": 4 };
  return (records || []).slice().sort((a, b) => {
    if (key === "Niveau_Alerte_Calcul") {
      const ra = levelRank[a.Niveau_Alerte_Calcul || "OK"] || 9;
      const rb = levelRank[b.Niveau_Alerte_Calcul || "OK"] || 9;
      if (ra !== rb) return (ra - rb) * dir;
    } else {
      const va = a[key] ?? "";
      const vb = b[key] ?? "";
      if (typeof va === "number" && typeof vb === "number") {
        if (va !== vb) return (va - vb) * dir;
      } else {
        const cmp = String(va).localeCompare(String(vb), "fr");
        if (cmp !== 0) return cmp * dir;
      }
    }
    return ((a.id || 0) - (b.id || 0)) * dir;
  });
}

function buildSelectOptionsWithHistorical(items, currentId, labelFn, emptyLabel) {
  const curIdNum = Number(currentId) || 0;
  const opts = [];
  if (emptyLabel !== undefined && emptyLabel !== null) {
    opts.push('<option value="">' + escapeHtml(emptyLabel) + "</option>");
  }
  const activeItems = (items || []).filter((it) => it && it.Actif !== false);
  for (const it of activeItems) {
    const selected = Number(it.id) === curIdNum ? " selected" : "";
    opts.push('<option value="' + it.id + '"' + selected + ">" + escapeHtml(labelFn(it)) + "</option>");
  }
  if (curIdNum > 0) {
    const alreadyPresent = activeItems.some((it) => Number(it.id) === curIdNum);
    if (!alreadyPresent) {
      const hist = (items || []).find((it) => it && Number(it.id) === curIdNum);
      if (hist) {
        opts.push(
          '<option value="' + hist.id + '" selected>' +
            escapeHtml(labelFn(hist) + " (historique / inactif)") +
          "</option>"
        );
      }
    }
  }
  return opts.join("");
}

function captureScrollAnchor(wrapEl, preferredRowId) {
  if (!wrapEl) return null;
  const scrollTop = Number(wrapEl.scrollTop) || 0;
  const rows = wrapEl.querySelectorAll ? Array.from(wrapEl.querySelectorAll("tr[data-row-id]")) : [];
  let target = null;
  if (preferredRowId) {
    target = rows.find((tr) => Number(tr.getAttribute("data-row-id")) === Number(preferredRowId)) || null;
  }
  if (!target) {
    target = rows.find((tr) => (Number(tr.offsetTop) || 0) + (Number(tr.offsetHeight) || 0) >= scrollTop) || rows[0] || null;
  }
  if (!target) {
    return { rowId: null, offsetDelta: 0, scrollTop };
  }
  return {
    rowId: Number(target.getAttribute("data-row-id")),
    offsetDelta: (Number(target.offsetTop) || 0) - scrollTop,
    scrollTop,
  };
}

function restoreScrollAnchor(wrapEl, anchor) {
  if (!wrapEl || !anchor) return false;
  const rows = wrapEl.querySelectorAll ? Array.from(wrapEl.querySelectorAll("tr[data-row-id]")) : [];
  if (anchor.rowId) {
    const target = rows.find((tr) => Number(tr.getAttribute("data-row-id")) === Number(anchor.rowId));
    if (target) {
      wrapEl.scrollTop = Math.max(0, (Number(target.offsetTop) || 0) - (Number(anchor.offsetDelta) || 0));
      return true;
    }
  }
  wrapEl.scrollTop = Math.max(0, Number(anchor.scrollTop) || 0);
  return false;
}

function buildParquetExportRows(records) {
  const headers = [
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
  ];
  const rows = (records || []).map((r) => [
    r.Num_Procedure || "",
    r.Num_Parquet || "",
    r.Num_Parquet_Complementaire || "",
    r.Mis_En_Cause || "",
    r.Commune_Nom || "",
    r.Codes_NATINF || "",
    r.Libelles_NATINF || "",
    r.Agent_Nom || "",
    formatDateFr(r.Date_Transmission_Parquet),
    r.Statut || "",
    r.Orientation_Parquet || "",
    r.Orientation_Details || "",
    formatDateFr(r.Date_Audience),
    r.Decision_Audience || "",
  ]);
  return { headers, rows };
}

function buildFullExportRows(records) {
  const headers = [
    "N° procédure",
    "N° dossier OSCEAN",
    "Complément",
    "Procédure parente",
    "N° parquet",
    "N° parquet complémentaire",
    "Tribunal",
    "Agent enquêteur",
    "Co-enquêteurs",
    "Mis en cause",
    "Partie civile",
    "Commune",
    "Localisation et objet",
    "Codes NATINF",
    "Nombre NATINF",
    "Qualifications NATINF",
    "Thématique PDC",
    "Date ouverture",
    "Date clôture",
    "Date transmission parquet",
    "Délai (jours)",
    "Statut",
    "Échéance / Note",
    "Orientation parquet",
    "Détails orientation",
    "Date audience",
    "Décision audience",
    "Niveau d'alerte",
    "Anomalies détectées",
  ];
  const rows = (records || []).map((r) => [
    r.Num_Procedure || "",
    r.Num_Dossier_OSCEAN || "",
    r.Est_Complement ? "Oui" : "Non",
    r.Parent_Num_Proc || "",
    r.Num_Parquet || "",
    r.Num_Parquet_Complementaire || "",
    r.Tribunal || "",
    r.Agent_Nom || "",
    r.Co_Enqueteurs || "",
    r.Mis_En_Cause || "",
    r.Partie_Civile || "",
    r.Commune_Nom || "",
    r.Localisation_Objet || "",
    r.Codes_NATINF || "",
    r.Nb_NATINF ?? "",
    r.Libelles_NATINF || "",
    r.Theme_Nom || "",
    formatDateFr(r.Date_Ouverture),
    formatDateFr(r.Date_Cloture),
    formatDateFr(r.Date_Transmission_Parquet),
    r.Delai_Investigation_Jours ?? "",
    r.Statut || "",
    r.Echeance_Note || "",
    r.Orientation_Parquet || "",
    r.Orientation_Details || "",
    formatDateFr(r.Date_Audience),
    r.Decision_Audience || "",
    r.Niveau_Alerte_Calcul || computeAlertLevel(r),
    r.Anomalies_Detectees || "",
  ]);
  return { headers, rows };
}
"""

    js_app = r"""
(function () {
  if (typeof document === "undefined" || typeof grist === "undefined") return;
  const CONFIG = __CFG_JSON__;
  const DENSITY_KEY = CONFIG.densityKey || "registre_density";
  grist.ready({ requiredAccess: "full" });

  const regWrapEl = document.getElementById("regWrap");
  const sessionBadgeEl = document.getElementById("regSessionBadge");
  const btnDensityToggleEl = document.getElementById("btnDensityToggle");
  const densityToggleLabelEl = document.getElementById("densityToggleLabel");
  const bannerEl = document.getElementById("regBanner");
  const kpiBarEl = document.getElementById("regKpiBar");
  const tableWrapEl = document.getElementById("regTableWrap");
  const tableBodyEl = document.getElementById("regTableBody");
  const countLabelEl = document.getElementById("regCountLabel");
  const activeFiltersBadgeEl = document.getElementById("regActiveFiltersBadge");
  const btnOnlyMineEl = document.getElementById("btnOnlyMine");

  const fSearchEl = document.getElementById("fSearch");
  const fAnneeEl = document.getElementById("fAnnee");
  const fAgentEl = document.getElementById("fAgent");
  const fStatutEl = document.getElementById("fStatut");
  const fOrientationEl = document.getElementById("fOrientation");
  const fThemeEl = document.getElementById("fTheme");
  const fNiveauAlerteEl = document.getElementById("fNiveauAlerte");
  const fOnlyComplementsEl = document.getElementById("fOnlyComplements");
  const fOnlyAnomaliesEl = document.getElementById("fOnlyAnomalies");

  const drawerBackdropEl = document.getElementById("regDrawerBackdrop");
  const drawerBodyEl = document.getElementById("regDrawerBody");
  const drawerTitleEl = document.getElementById("drawerTitle");
  const drawerSubEl = document.getElementById("drawerSub");
  const drawerStatusBadgeEl = document.getElementById("drawerStatusBadge");
  const drawerAlertBadgeEl = document.getElementById("drawerAlertBadge");
  const drawerParentLinkEl = document.getElementById("drawerParentLink");
  const btnNewComplementEl = document.getElementById("btnNewComplement");
  const drawerQuickActionsEl = document.getElementById("drawerQuickActions");
  const drawerQuickNoticeEl = document.getElementById("drawerQuickNotice");
  const drawerErrEl = document.getElementById("drawerErr");
  const drawerAnomaliesBoxEl = document.getElementById("drawerAnomaliesBox");
  const osceanPasteDetailsEl = document.getElementById("osceanPasteDetails");
  const inOsceanPasteEl = document.getElementById("inOsceanPaste");
  const osceanPasteSummaryEl = document.getElementById("osceanPasteSummary");
  const btnAnalyzeOsceanEl = document.getElementById("btnAnalyzeOscean");
  const drawerFormEl = document.getElementById("drawerForm");
  const secDetailsTerrainEl = document.getElementById("secDetailsTerrain");
  const secDetailsParquetEl = document.getElementById("secDetailsParquet");
  const drawerEventsSectionEl = document.getElementById("drawerEventsSection");
  const drawerEventsListEl = document.getElementById("drawerEventsList");

  const inNumProcEl = document.getElementById("inNumProc");
  const numProcDupHintEl = document.getElementById("numProcDupHint");
  const inNumOsceanEl = document.getElementById("inNumOscean");
  const inAgentEl = document.getElementById("inAgent");
  const inCoEnqueteursEl = document.getElementById("inCoEnqueteurs");
  const inEstComplementEl = document.getElementById("inEstComplement");
  const inProcedureParenteEl = document.getElementById("inProcedureParente");
  const inMisEnCauseEl = document.getElementById("inMisEnCause");
  const inPartieCivileEl = document.getElementById("inPartieCivile");
  const inCommuneInputEl = document.getElementById("inCommuneInput");
  const communeAcMenuEl = document.getElementById("communeAcMenu");
  const inThemeEl = document.getElementById("inTheme");
  const inLocalisationObjetEl = document.getElementById("inLocalisationObjet");
  const inCodesNatinfEl = document.getElementById("inCodesNatinf");
  const natinfQuickSearchEl = document.getElementById("natinfQuickSearch");
  const natinfAcMenuEl = document.getElementById("natinfAcMenu");
  const btnAddNatinfEl = document.getElementById("btnAddNatinf");
  const natinfSelectedChipsEl = document.getElementById("natinfSelectedChips");
  const natinfFrequentChipsEl = document.getElementById("natinfFrequentChips");
  const natinfPreviewEl = document.getElementById("natinfPreview");
  const inDescriptionEl = document.getElementById("inDescription");
  const inDateOuvertureEl = document.getElementById("inDateOuverture");
  const inDateClotureEl = document.getElementById("inDateCloture");
  const inDateTransmissionEl = document.getElementById("inDateTransmission");
  const inStatutEl = document.getElementById("inStatut");
  const inEcheanceNoteEl = document.getElementById("inEcheanceNote");
  const inNumParquetEl = document.getElementById("inNumParquet");
  const inNumParquetCompEl = document.getElementById("inNumParquetComp");
  const inTribunalEl = document.getElementById("inTribunal");
  const inOrientationEl = document.getElementById("inOrientation");
  const inDateAudienceEl = document.getElementById("inDateAudience");
  const inOrientationDetailsEl = document.getElementById("inOrientationDetails");
  const inDecisionAudienceEl = document.getElementById("inDecisionAudience");

  const inEvtDateEl = document.getElementById("inEvtDate");
  const inEvtTypeEl = document.getElementById("inEvtType");
  const inEvtCommentEl = document.getElementById("inEvtComment");
  const btnAddEventEl = document.getElementById("btnAddEvent");
  const btnDeleteProcEl = document.getElementById("btnDeleteProc");
  const btnSaveProcEl = document.getElementById("btnSaveProc");

  const deleteBackdropEl = document.getElementById("regDeleteBackdrop");
  const deleteMsgEl = document.getElementById("regDeleteMsg");
  const deleteErrEl = document.getElementById("regDeleteErr");
  const btnConfirmDeleteProcEl = document.getElementById("btnConfirmDeleteProc");

  let sessionCtx = { agents: [], activeAgents: [], agentsById: {}, connectedAgent: null, isManager: false };
  let allCommunes = [];
  let communesById = {};
  let communesByKey = {};
  let allThemes = [];
  let themesById = {};
  let natinfList = [];
  let natinfByCode = {};
  let topNatinfCodes = [];
  let allEvents = [];
  let allDisplayRecords = [];
  let filteredRecords = [];

  let activeKpi = "all";
  let onlyMine = false;
  let sortKey = "Date_Ouverture";
  let sortDir = "desc";
  let editingProcId = null;
  let editingProcRef = null;
  let dateOuvertureTouched = false;
  let lastEditedRowId = null;
  let pendingAnchor = null;
  let reloadTimer = null;

  function todayIso() {
    return new Date().toISOString().slice(0, 10);
  }

  function flashField(el) {
    if (!el) return;
    const det = el.closest ? el.closest("details") : null;
    if (det) det.open = true;
    if (typeof el.scrollIntoView === "function") {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    el.focus();
    el.classList.add("reg-field-flash");
    setTimeout(() => el.classList.remove("reg-field-flash"), 1400);
  }

  function applyDensity(mode) {
    const compact = mode === "compact";
    if (regWrapEl) regWrapEl.classList.toggle("density-compact", compact);
    if (densityToggleLabelEl) densityToggleLabelEl.textContent = compact ? "Compact" : "Confortable";
    if (btnDensityToggleEl) btnDensityToggleEl.classList.toggle("active", compact);
    try {
      window.localStorage.setItem(DENSITY_KEY, compact ? "compact" : "comfortable");
    } catch (e) {
      // Stockage local indisponible
    }
  }

  (function initDensity() {
    let saved = "comfortable";
    try {
      saved = window.localStorage.getItem(DENSITY_KEY) || "comfortable";
    } catch (e) {
      saved = "comfortable";
    }
    applyDensity(saved);
  })();

  function closeAllAutocompletes() {
    [communeAcMenuEl, natinfAcMenuEl].forEach((m) => {
      if (m) m.classList.remove("open");
    });
  }

  function attachAutocomplete(inputEl, menuEl, options) {
    let matches = [];
    let activeIdx = -1;

    function closeMenu() {
      menuEl.classList.remove("open");
      activeIdx = -1;
    }

    function renderMenu() {
      matches = options.searchFn(inputEl.value);
      if (!matches.length) {
        closeMenu();
        return;
      }
      if (activeIdx >= matches.length) activeIdx = 0;
      menuEl.innerHTML = matches.map((it, idx) =>
        '<button type="button" class="reg-ac-item' + (idx === activeIdx ? " active" : "") + '" data-ac-idx="' + idx + '">' +
          options.renderItem(it) +
        "</button>"
      ).join("");
      menuEl.classList.add("open");
    }

    function pickItem(idx) {
      const it = matches[idx];
      if (!it) return;
      options.onSelect(it);
      closeMenu();
    }

    inputEl.addEventListener("input", () => {
      activeIdx = 0;
      renderMenu();
    });
    inputEl.addEventListener("focus", () => {
      if (inputEl.value.trim() || options.openOnEmptyFocus) {
        activeIdx = 0;
        renderMenu();
      }
    });
    inputEl.addEventListener("keydown", (evt) => {
      if (!menuEl.classList.contains("open")) {
        if (evt.key === "ArrowDown") {
          activeIdx = 0;
          renderMenu();
          evt.preventDefault();
        }
        return;
      }
      if (evt.key === "ArrowDown") {
        evt.preventDefault();
        activeIdx = matches.length ? (activeIdx + 1) % matches.length : -1;
        renderMenu();
      } else if (evt.key === "ArrowUp") {
        evt.preventDefault();
        activeIdx = matches.length ? (activeIdx <= 0 ? matches.length - 1 : activeIdx - 1) : -1;
        renderMenu();
      } else if (evt.key === "Enter") {
        if (matches.length) {
          evt.preventDefault();
          pickItem(activeIdx >= 0 ? activeIdx : 0);
        }
      } else if (evt.key === "Escape") {
        evt.preventDefault();
        evt.stopPropagation();
        closeMenu();
      }
    });
    menuEl.addEventListener("mousedown", (evt) => {
      const btn = evt.target.closest("[data-ac-idx]");
      if (!btn) return;
      evt.preventDefault();
      pickItem(Number(btn.getAttribute("data-ac-idx")));
    });
    inputEl.addEventListener("blur", () => {
      setTimeout(closeMenu, 140);
    });
  }

  attachAutocomplete(inCommuneInputEl, communeAcMenuEl, {
    openOnEmptyFocus: false,
    searchFn: (q) => q.trim()
      ? searchReferenceItems(allCommunes, q, (c) => c.Commune + " " + (c.Code_INSEE || ""), 12)
      : [],
    renderItem: (c) => "<strong>" + escapeHtml(c.Commune) + "</strong>" +
      (c.Code_INSEE ? ' <span class="sig-mono" style="color:#64748b;">(' + escapeHtml(c.Code_INSEE) + ")</span>" : ""),
    onSelect: (c) => {
      inCommuneInputEl.value = c.Commune || "";
    },
  });

  function addNatinfCode(code) {
    const clean = String(code || "").trim();
    if (!clean) return;
    const actuels = normalizeNatinfCodesList(inCodesNatinfEl.value);
    if (!actuels.includes(clean)) {
      actuels.push(clean);
      inCodesNatinfEl.value = actuels.join("_");
    } else {
      inCodesNatinfEl.value = actuels.join("_");
    }
    refreshNatinfUi();
  }

  function removeNatinfCode(code) {
    const clean = String(code || "").trim();
    const actuels = normalizeNatinfCodesList(inCodesNatinfEl.value).filter((c) => c !== clean);
    inCodesNatinfEl.value = actuels.join("_");
    refreshNatinfUi();
  }

  attachAutocomplete(natinfQuickSearchEl, natinfAcMenuEl, {
    openOnEmptyFocus: false,
    searchFn: (q) => q.trim()
      ? searchReferenceItems(natinfList, q, (n) => n.Code_NATINF + " " + (n.Qualification || "") + " " + (n.Nature || ""), 12)
      : [],
    renderItem: (n) => '<span class="sig-mono" style="font-weight:700;">' + escapeHtml(n.Code_NATINF) + "</span> — " +
      escapeHtml((n.Qualification || n.Nature || "").slice(0, 95)),
    onSelect: (n) => {
      addNatinfCode(n.Code_NATINF);
      natinfQuickSearchEl.value = "";
    },
  });

  function renderFrequentNatinfChips() {
    const selected = new Set(normalizeNatinfCodesList(inCodesNatinfEl.value));
    if (!topNatinfCodes.length) {
      natinfFrequentChipsEl.innerHTML = '<span style="font-size:11px;color:#64748b;">Aucun historique NATINF disponible.</span>';
      return;
    }
    natinfFrequentChipsEl.innerHTML = topNatinfCodes.map((entry) => {
      const ref = natinfByCode[entry.code];
      const title = ref ? (entry.code + " — " + (ref.Qualification || ref.Nature || "") + " (" + entry.count + " dossiers)") : entry.code;
      const isSel = selected.has(entry.code);
      return '<button type="button" class="reg-chip-freq' + (isSel ? " selected" : "") +
        '" data-freq-natinf="' + escapeHtml(entry.code) + '" title="' + escapeHtml(title) + '">' +
        escapeHtml(entry.code) + "</button>";
    }).join("");
  }

  function refreshNatinfUi() {
    const codes = normalizeNatinfCodesList(inCodesNatinfEl.value);
    if (!codes.length) {
      natinfSelectedChipsEl.classList.add("hidden");
      natinfSelectedChipsEl.innerHTML = "";
      natinfPreviewEl.classList.add("hidden");
      natinfPreviewEl.textContent = "";
      renderFrequentNatinfChips();
      return;
    }
    natinfSelectedChipsEl.innerHTML = codes.map((c) => {
      const ref = natinfByCode[c];
      const tip = ref ? (ref.Qualification || ref.Nature || c) : "Non référencé";
      return '<span class="reg-chip-rm" title="' + escapeHtml(tip) + '">' +
        escapeHtml(c) +
        '<button type="button" data-rm-natinf="' + escapeHtml(c) + '" aria-label="Retirer ' + escapeHtml(c) + '">' + svgIcon("x", 11) + "</button>" +
      "</span>";
    }).join("");
    natinfSelectedChipsEl.classList.remove("hidden");

    const lines = codes.map((c) => {
      const ref = natinfByCode[c];
      return ref ? (c + " — " + (ref.Qualification || ref.Nature || "")) : (c + " (non référencé)");
    });
    natinfPreviewEl.textContent = lines.join("\n");
    natinfPreviewEl.classList.remove("hidden");
    renderFrequentNatinfChips();
  }

  function showNumProcDuplicateHint(conflict, suggestedNum) {
    if (!conflict) {
      numProcDupHintEl.classList.add("hidden");
      numProcDupHintEl.innerHTML = "";
      return;
    }
    const sug = suggestedNum || computeNextProcedureNumber(allDisplayRecords, new Date().getFullYear(), CONFIG.serviceCode);
    numProcDupHintEl.innerHTML =
      "<span>Doublon détecté avec une fiche existante.</span>" +
      (sug ? '<button type="button" class="sig-btn sig-btn-sm" id="btnUseSuggestedNum">Utiliser ' + escapeHtml(sug) + "</button>" : "");
    numProcDupHintEl.classList.remove("hidden");
  }

  function updateLiveNumProcCheck() {
    const num = inNumProcEl.value.trim();
    const conflict = findProcedureNumberConflict(allDisplayRecords, num, editingProcId);
    if (!conflict) {
      showNumProcDuplicateHint(null);
      return;
    }
    const suggestion = inEstComplementEl.checked && Number(inProcedureParenteEl.value)
      ? (buildComplementPrefill(
          allDisplayRecords.find((r) => Number(r.id) === Number(inProcedureParenteEl.value)) || conflict,
          allDisplayRecords
        ) || {}).Num_Procedure
      : computeNextProcedureNumber(allDisplayRecords, new Date().getFullYear(), CONFIG.serviceCode);
    showNumProcDuplicateHint(conflict, suggestion);
  }

  function populateFilterControls() {
    const prevAnnee = fAnneeEl.value;
    const prevAgent = fAgentEl.value;
    const prevStatut = fStatutEl.value;
    const prevOrient = fOrientationEl.value;
    const prevTheme = fThemeEl.value;

    const annees = Array.from(new Set(allDisplayRecords.map((r) => r.Annee_Calcul).filter((y) => y > 0))).sort((a, b) => b - a);
    fAnneeEl.innerHTML = '<option value="">Toutes</option>' + annees.map((y) => '<option value="' + y + '">' + y + "</option>").join("");
    fAnneeEl.value = prevAnnee;

    fAgentEl.innerHTML = '<option value="">Tous</option>' + sessionCtx.agents.map((a) =>
      '<option value="' + a.id + '">' + escapeHtml(a.Nom + (a.Actif === false ? " (historique)" : "")) + "</option>"
    ).join("");
    fAgentEl.value = prevAgent;

    fStatutEl.innerHTML = '<option value="">Tous</option>' + CONFIG.statuts.map((s) => '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + "</option>").join("");
    fStatutEl.value = prevStatut;

    fOrientationEl.innerHTML = '<option value="">Toutes</option>' + CONFIG.orientations.map((o) => '<option value="' + escapeHtml(o) + '">' + escapeHtml(o) + "</option>").join("");
    fOrientationEl.value = prevOrient;

    fThemeEl.innerHTML = '<option value="">Toutes</option>' + allThemes.map((t) => '<option value="' + t.id + '">' + escapeHtml(t.Theme) + "</option>").join("");
    fThemeEl.value = prevTheme;

    inStatutEl.innerHTML = CONFIG.statuts.map((s) => '<option value="' + escapeHtml(s) + '">' + escapeHtml(s) + "</option>").join("");
    inOrientationEl.innerHTML = '<option value="">Non définie</option>' + CONFIG.orientations.map((o) => '<option value="' + escapeHtml(o) + '">' + escapeHtml(o) + "</option>").join("");
    inEvtTypeEl.innerHTML = CONFIG.typesEvenement.map((t) => '<option value="' + escapeHtml(t) + '">' + escapeHtml(t) + "</option>").join("");
  }

  function updateKpiDisplay(recordsForKpi) {
    const k = computeKpis(recordsForKpi);
    document.getElementById("kpiTotal").textContent = k.total;
    document.getElementById("kpiEncours").textContent = k.encours;
    document.getElementById("kpiApresenter").textContent = k.apresenter;
    document.getElementById("kpiTransmise").textContent = k.transmise;
    document.getElementById("kpiCompPenale").textContent = k.compPenale;
    document.getElementById("kpiTransPenale").textContent = k.transPenale;
    document.getElementById("kpiPoursuites").textContent = k.poursuites;
    document.getElementById("kpiCss").textContent = k.css;
    document.getElementById("kpiComplements").textContent = k.complements;
    document.getElementById("kpiCritiques").textContent = k.critiques;
    document.getElementById("kpiACompleter").textContent = k.aCompleter;
    document.getElementById("kpiInformatifs").textContent = k.informatifs;
  }

  function getFilterState() {
    return {
      search: fSearchEl.value,
      annee: fAnneeEl.value,
      agentId: fAgentEl.value,
      statut: fStatutEl.value,
      orientation: fOrientationEl.value,
      themeId: fThemeEl.value,
      niveauAlerte: fNiveauAlerteEl.value,
      onlyComplements: fOnlyComplementsEl.checked,
      onlyAnomalies: fOnlyAnomaliesEl.checked,
      onlyMine: onlyMine,
      connectedAgentId: sessionCtx.connectedAgent ? sessionCtx.connectedAgent.id : 0,
      kpi: activeKpi,
    };
  }

  function renderNatinfCell(r) {
    const codes = normalizeNatinfCodesList(r.Codes_NATINF);
    if (!codes.length) return '<span style="color:#94a3b8;">—</span>';
    const tip = r.Libelles_NATINF || codes.join(", ");
    const chips = codes.slice(0, 3).map((c) => '<span class="reg-natinf-chip">' + escapeHtml(c) + "</span>").join("");
    const extra = codes.length > 3 ? '<span class="reg-natinf-chip">+' + (codes.length - 3) + "</span>" : "";
    let firstQualif = "";
    if (r.Libelles_NATINF) {
      const firstLine = String(r.Libelles_NATINF).split(/\r?\n/)[0] || "";
      firstQualif = firstLine.replace(/^\d+\s*[—-]\s*/, "").trim();
    }
    return (
      '<div class="reg-natinf-list" title="' + escapeHtml(tip) + '">' + chips + extra + "</div>" +
      (firstQualif ? '<div class="reg-sub reg-sub-ellipsis" title="' + escapeHtml(firstQualif) + '">' + escapeHtml(firstQualif) + "</div>" : "")
    );
  }

  function renderTable(keepScrollAnchor) {
    const anchor = keepScrollAnchor ? (pendingAnchor || captureScrollAnchor(tableWrapEl, lastEditedRowId)) : null;
    pendingAnchor = null;

    updateKpiDisplay(allDisplayRecords);
    const filterState = getFilterState();
    const activeCount = countActiveFilters(filterState);
    if (activeCount > 0) {
      activeFiltersBadgeEl.textContent = activeCount;
      activeFiltersBadgeEl.classList.remove("hidden");
    } else {
      activeFiltersBadgeEl.classList.add("hidden");
    }

    document.querySelectorAll("#regTable thead th[data-sort]").forEach((th) => {
      th.classList.toggle("sort-active", th.getAttribute("data-sort") === sortKey);
    });

    const filtered = filterProcedures(allDisplayRecords, filterState);
    filteredRecords = sortProcedures(filtered, sortKey, sortDir);
    countLabelEl.textContent = filteredRecords.length + " / " + allDisplayRecords.length + " dossier(s)";

    if (!filteredRecords.length) {
      tableBodyEl.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#64748b;padding:24px;">Aucune procédure ne correspond aux filtres actifs.</td></tr>';
      return;
    }

    tableBodyEl.innerHTML = filteredRecords.map((r) => {
      const sel = editingProcId && Number(r.id) === Number(editingProcId) ? " selected" : "";

      let linkBadge = "";
      if (r.Est_Complement) {
        if (r.Procedure_Parente && r.Parent_Num_Proc) {
          linkBadge =
            '<button type="button" class="reg-link-chip" data-open-proc-id="' + r.Procedure_Parente +
            '" title="Ouvrir la procédure parente : ' + escapeHtml(r.Parent_Num_Proc) + '">' +
            svgIcon("link", 11) + " Complément</button>";
        } else {
          linkBadge = ' <span class="sig-badge badge-info">Complément</span>';
        }
      } else if (r.Children_Count > 0) {
        linkBadge = '<span class="reg-children-chip" title="' + r.Children_Count + ' complément(s) rattaché(s)">' +
          svgIcon("folder", 11) + " +" + r.Children_Count + "</span>";
      }

      const procHtml =
        '<div class="reg-primary"><span class="sig-mono">' + escapeHtml(r.Num_Procedure || "—") + "</span>" + linkBadge + "</div>" +
        '<div class="reg-sub">' + (r.Num_Dossier_OSCEAN ? ('OSCEAN : <span class="sig-mono">' + escapeHtml(r.Num_Dossier_OSCEAN) + "</span>") : "Sans n° OSCEAN") + "</div>";

      const lieuParts = [r.Commune_Nom || "", r.Theme_Nom || ""].filter(Boolean).join(" · ");
      const affaireHtml =
        '<div class="reg-primary">' + escapeHtml(r.Mis_En_Cause || "—") + "</div>" +
        (lieuParts ? '<div class="reg-sub reg-sub-ellipsis" title="' + escapeHtml(lieuParts) + '">' + escapeHtml(lieuParts) + "</div>" : "");

      const enqueteurHtml =
        '<div class="reg-primary">' + escapeHtml(r.Agent_Nom || "—") + "</div>" +
        (r.Co_Enqueteurs ? '<div class="reg-sub reg-sub-ellipsis" title="' + escapeHtml(r.Co_Enqueteurs) + '">Co-enq. : ' + escapeHtml(r.Co_Enqueteurs) + "</div>" : "");

      let dateSub = "";
      if (r.Date_Cloture) {
        const delai = (typeof r.Delai_Investigation_Jours === "number" && r.Delai_Investigation_Jours >= 0)
          ? " (" + r.Delai_Investigation_Jours + " j)"
          : "";
        dateSub = '<div class="reg-sub sig-date">Clôt. ' + escapeHtml(formatDateFr(r.Date_Cloture) + delai) + "</div>";
      } else if (r.Date_Transmission_Parquet) {
        dateSub = '<div class="reg-sub sig-date">Trans. ' + escapeHtml(formatDateFr(r.Date_Transmission_Parquet)) + "</div>";
      }
      const datesHtml =
        '<div class="reg-primary sig-date">' + escapeHtml(formatDateFr(r.Date_Ouverture) || "—") + "</div>" + dateSub;

      const badgesAvancement =
        '<div style="display:flex;flex-wrap:wrap;gap:4px;">' +
          renderBadge(r.Statut, CONFIG.statutPalette) +
          (r.Orientation_Parquet ? renderBadge(r.Orientation_Parquet, CONFIG.orientationPalette) : "") +
        "</div>";
      const parquetInfos = [
        r.Num_Parquet ? ("Pqt " + r.Num_Parquet) : "",
        r.Date_Audience ? ("Aud. " + formatDateFr(r.Date_Audience)) : "",
        r.Echeance_Note ? r.Echeance_Note.slice(0, 48) : "",
      ].filter(Boolean).join(" · ");
      const avancementHtml = badgesAvancement + (parquetInfos ? '<div class="reg-sub reg-sub-ellipsis" title="' + escapeHtml(parquetInfos) + '">' + escapeHtml(parquetInfos) + "</div>" : "");

      return (
        '<tr class="reg-row' + sel + '" data-row-id="' + r.id + '">' +
          "<td>" + procHtml + "</td>" +
          "<td>" + affaireHtml + "</td>" +
          "<td>" + renderNatinfCell(r) + "</td>" +
          "<td>" + enqueteurHtml + "</td>" +
          "<td>" + datesHtml + "</td>" +
          "<td>" + avancementHtml + "</td>" +
          "<td>" + renderAlertBadge(r.Niveau_Alerte_Calcul, r.Anomalies_Detectees) + "</td>" +
        "</tr>"
      );
    }).join("");

    if (anchor) {
      const applyRestore = () => restoreScrollAnchor(tableWrapEl, anchor);
      if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(applyRestore);
      } else {
        applyRestore();
      }
    }
  }

  function renderDrawerEvents(procId) {
    if (!procId) {
      drawerEventsSectionEl.classList.add("hidden");
      drawerEventsListEl.innerHTML = "";
      return;
    }
    drawerEventsSectionEl.classList.remove("hidden");
    const list = allEvents
      .filter((ev) => Number(ev.Procedure) === Number(procId))
      .sort((a, b) => (Number(b.Date_Evenement) || 0) - (Number(a.Date_Evenement) || 0) || b.id - a.id);

    if (!list.length) {
      drawerEventsListEl.innerHTML = '<div style="font-size:12px;color:#64748b;margin-bottom:8px;">Aucun événement enregistré pour cette procédure.</div>';
      return;
    }
    drawerEventsListEl.innerHTML = list.map((ev) => {
      const aut = sessionCtx.agentsById[ev.Auteur];
      return (
        '<div class="reg-evt-item">' +
          '<div style="display:flex;justify-content:space-between;gap:8px;font-weight:700;">' +
            "<span>" + escapeHtml(ev.Type_Evenement || "Note") + "</span>" +
            '<span class="sig-date" style="color:#64748b;">' + escapeHtml(formatDateFr(ev.Date_Evenement)) + (aut ? " · " + escapeHtml(aut.Nom) : "") + "</span>" +
          "</div>" +
          '<div style="margin-top:4px;white-space:pre-wrap;">' + escapeHtml(ev.Commentaire || "") + "</div>" +
        "</div>"
      );
    }).join("");
  }

  function renderDrawerAnomalies(proc) {
    const items = proc ? parseAnomaliesList(proc.Anomalies_Detectees) : [];
    if (!items.length) {
      drawerAnomaliesBoxEl.className = "reg-alert-box hidden";
      drawerAnomaliesBoxEl.innerHTML = "";
      return;
    }
    const level = computeAlertLevel(proc);
    const boxCls = level === "Critique"
      ? "alert-critique"
      : (level === "Informatif" ? "alert-informatif" : "alert-acompleter");
    const chips = items.map((it) => {
      if (it.targetFieldId) {
        return '<button type="button" class="reg-alert-jump" data-focus-field="' + escapeHtml(it.targetFieldId) + '">' +
          renderAlertBadge(it.level) + " <span>" + escapeHtml(it.label) + "</span></button>";
      }
      return '<span class="reg-alert-jump">' + renderAlertBadge(it.level) + " <span>" + escapeHtml(it.label) + "</span></span>";
    }).join("");
    drawerAnomaliesBoxEl.className = "reg-alert-box " + boxCls;
    drawerAnomaliesBoxEl.innerHTML =
      '<div style="font-weight:700;display:flex;align-items:center;gap:6px;">' +
        svgIcon(level === "Critique" ? "alert-circle" : (level === "Informatif" ? "info" : "alert-triangle"), 15) +
        "<span>Points de contrôle qualité (" + escapeHtml(level) + ")</span>" +
      "</div>" +
      '<div class="reg-alert-items">' + chips + "</div>";
  }

  function openDrawer(proc, complementPrefill) {
    editingProcId = proc ? proc.id : null;
    editingProcRef = proc || null;
    closeAllAutocompletes();
    showBanner(drawerErrEl, null);
    drawerQuickNoticeEl.classList.add("hidden");
    drawerQuickNoticeEl.textContent = "";
    renderDrawerAnomalies(proc);

    const defaultAgentId = (sessionCtx.connectedAgent && sessionCtx.connectedAgent.Actif !== false)
      ? sessionCtx.connectedAgent.id
      : 0;
    inAgentEl.innerHTML = buildSelectOptionsWithHistorical(
      sessionCtx.agents,
      proc ? proc.Agent_Enqueteur : defaultAgentId,
      (a) => a.Nom,
      "Sélectionner un agent..."
    );
    inThemeEl.innerHTML = buildSelectOptionsWithHistorical(
      allThemes,
      proc ? proc.Theme_PDC : (complementPrefill ? complementPrefill.Theme_PDC : 0),
      (t) => t.Theme,
      "Aucune thématique"
    );

    const parentChoices = allDisplayRecords
      .filter((r) => !proc || Number(r.id) !== Number(proc.id))
      .sort((a, b) => String(a.Num_Procedure || "").localeCompare(String(b.Num_Procedure || ""), "fr"));
    const parentSelectedId = proc ? proc.Procedure_Parente : (complementPrefill ? complementPrefill.Procedure_Parente : 0);
    inProcedureParenteEl.innerHTML = '<option value="">Aucune</option>' + parentChoices.map((p) => {
      const sel = Number(parentSelectedId) === Number(p.id) ? " selected" : "";
      return '<option value="' + p.id + '"' + sel + ">" + escapeHtml(p.Num_Procedure || ("#" + p.id)) + "</option>";
    }).join("");

    if (proc) {
      drawerTitleEl.textContent = proc.Num_Procedure || ("Procédure #" + proc.id);
      drawerSubEl.textContent = proc.Source_Maj || ("Fiche #" + proc.id);
      drawerStatusBadgeEl.innerHTML = renderBadge(proc.Statut || "En cours d'enquête", CONFIG.statutPalette);
      drawerAlertBadgeEl.innerHTML = renderAlertBadge(proc.Niveau_Alerte_Calcul || computeAlertLevel(proc), proc.Anomalies_Detectees);
      if (proc.Est_Complement && proc.Procedure_Parente && proc.Parent_Num_Proc) {
        drawerParentLinkEl.setAttribute("data-open-proc-id", String(proc.Procedure_Parente));
        drawerParentLinkEl.innerHTML = svgIcon("link", 12) + " Parente : " + escapeHtml(proc.Parent_Num_Proc);
        drawerParentLinkEl.classList.remove("hidden");
      } else {
        drawerParentLinkEl.classList.add("hidden");
        drawerParentLinkEl.removeAttribute("data-open-proc-id");
      }

      btnNewComplementEl.classList.remove("hidden");
      drawerQuickActionsEl.classList.remove("hidden");
      osceanPasteDetailsEl.classList.add("hidden");

      secDetailsTerrainEl.open = Boolean(
        proc.Est_Complement || proc.Co_Enqueteurs || proc.Partie_Civile || proc.Localisation_Objet || proc.Theme_PDC
      );
      secDetailsParquetEl.open = Boolean(
        proc.Statut !== "En cours d'enquête" ||
        proc.Date_Cloture ||
        proc.Date_Transmission_Parquet ||
        proc.Num_Parquet ||
        proc.Num_Parquet_Complementaire ||
        proc.Orientation_Parquet ||
        proc.Date_Audience ||
        proc.Echeance_Note ||
        /cl[oô]ture|parquet/i.test(proc.Anomalies_Detectees || "")
      );

      inNumProcEl.value = proc.Num_Procedure || "";
      inNumOsceanEl.value = proc.Num_Dossier_OSCEAN || "";
      inCoEnqueteursEl.value = proc.Co_Enqueteurs || "";
      inEstComplementEl.checked = proc.Est_Complement === true;
      inMisEnCauseEl.value = proc.Mis_En_Cause || "";
      inPartieCivileEl.value = proc.Partie_Civile || "";
      inCommuneInputEl.value = proc.Commune_Nom || "";
      inLocalisationObjetEl.value = proc.Localisation_Objet || "";
      inCodesNatinfEl.value = proc.Codes_NATINF || "";
      inDescriptionEl.value = proc.Description || "";
      inDateOuvertureEl.value = toDateInputValue(proc.Date_Ouverture);
      dateOuvertureTouched = true;
      inDateClotureEl.value = toDateInputValue(proc.Date_Cloture);
      inDateTransmissionEl.value = toDateInputValue(proc.Date_Transmission_Parquet);
      inStatutEl.value = proc.Statut || "En cours d'enquête";
      inEcheanceNoteEl.value = proc.Echeance_Note || "";
      inNumParquetEl.value = proc.Num_Parquet || "";
      inNumParquetCompEl.value = proc.Num_Parquet_Complementaire || "";
      inTribunalEl.value = proc.Tribunal || CONFIG.tribunalDefaut;
      inOrientationEl.value = proc.Orientation_Parquet || "";
      inDateAudienceEl.value = toDateInputValue(proc.Date_Audience);
      inOrientationDetailsEl.value = proc.Orientation_Details || "";
      inDecisionAudienceEl.value = proc.Decision_Audience || "";
      btnDeleteProcEl.classList.toggle("hidden", !sessionCtx.isManager);
      inEvtDateEl.value = todayIso();
      inEvtCommentEl.value = "";
      renderDrawerEvents(proc.id);
    } else if (complementPrefill) {
      drawerTitleEl.textContent = "Nouveau complément d'enquête";
      drawerSubEl.textContent = "Rattaché à la procédure mère " + (complementPrefill.Parent_Num_Proc || "");
      drawerStatusBadgeEl.innerHTML = renderBadge("En cours d'enquête", CONFIG.statutPalette);
      drawerAlertBadgeEl.innerHTML = "";
      if (complementPrefill.Procedure_Parente && complementPrefill.Parent_Num_Proc) {
        drawerParentLinkEl.setAttribute("data-open-proc-id", String(complementPrefill.Procedure_Parente));
        drawerParentLinkEl.innerHTML = svgIcon("link", 12) + " Parente : " + escapeHtml(complementPrefill.Parent_Num_Proc);
        drawerParentLinkEl.classList.remove("hidden");
      } else {
        drawerParentLinkEl.classList.add("hidden");
      }

      btnNewComplementEl.classList.add("hidden");
      drawerQuickActionsEl.classList.add("hidden");
      osceanPasteDetailsEl.classList.add("hidden");

      secDetailsTerrainEl.open = true;
      secDetailsParquetEl.open = Boolean(complementPrefill.Num_Parquet);

      inNumProcEl.value = complementPrefill.Num_Procedure || "";
      inNumOsceanEl.value = complementPrefill.Num_Dossier_OSCEAN || "";
      inCoEnqueteursEl.value = "";
      inEstComplementEl.checked = true;
      inMisEnCauseEl.value = complementPrefill.Mis_En_Cause || "";
      inPartieCivileEl.value = "";
      inCommuneInputEl.value = complementPrefill.Commune_Nom || "";
      inLocalisationObjetEl.value = "";
      inCodesNatinfEl.value = complementPrefill.Codes_NATINF || "";
      inDescriptionEl.value = "";
      inDateOuvertureEl.value = todayIso();
      dateOuvertureTouched = false;
      inDateClotureEl.value = "";
      inDateTransmissionEl.value = "";
      inStatutEl.value = "En cours d'enquête";
      inEcheanceNoteEl.value = "";
      inNumParquetEl.value = complementPrefill.Num_Parquet || "";
      inNumParquetCompEl.value = "";
      inTribunalEl.value = complementPrefill.Tribunal || CONFIG.tribunalDefaut;
      inOrientationEl.value = "";
      inDateAudienceEl.value = "";
      inOrientationDetailsEl.value = "";
      inDecisionAudienceEl.value = "";
      btnDeleteProcEl.classList.add("hidden");
      renderDrawerEvents(null);
    } else {
      drawerTitleEl.textContent = "Nouvelle procédure";
      drawerSubEl.textContent = "Saisie express — retour de terrain";
      drawerStatusBadgeEl.innerHTML = renderBadge("En cours d'enquête", CONFIG.statutPalette);
      drawerAlertBadgeEl.innerHTML = "";
      drawerParentLinkEl.classList.add("hidden");
      drawerParentLinkEl.removeAttribute("data-open-proc-id");

      btnNewComplementEl.classList.add("hidden");
      drawerQuickActionsEl.classList.add("hidden");
      osceanPasteDetailsEl.classList.remove("hidden");
      osceanPasteDetailsEl.open = false;
      inOsceanPasteEl.value = "";
      osceanPasteSummaryEl.textContent = "";

      secDetailsTerrainEl.open = false;
      secDetailsParquetEl.open = false;

      inNumProcEl.value = computeNextProcedureNumber(allDisplayRecords, new Date().getFullYear(), CONFIG.serviceCode);
      inNumOsceanEl.value = "";
      inCoEnqueteursEl.value = "";
      inEstComplementEl.checked = false;
      inMisEnCauseEl.value = "";
      inPartieCivileEl.value = "";
      inCommuneInputEl.value = "";
      inLocalisationObjetEl.value = "";
      inCodesNatinfEl.value = "";
      inDescriptionEl.value = "";
      inDateOuvertureEl.value = todayIso();
      dateOuvertureTouched = false;
      inDateClotureEl.value = "";
      inDateTransmissionEl.value = "";
      inStatutEl.value = "En cours d'enquête";
      inEcheanceNoteEl.value = "";
      inNumParquetEl.value = "";
      inNumParquetCompEl.value = "";
      inTribunalEl.value = CONFIG.tribunalDefaut;
      inOrientationEl.value = "";
      inDateAudienceEl.value = "";
      inOrientationDetailsEl.value = "";
      inDecisionAudienceEl.value = "";
      btnDeleteProcEl.classList.add("hidden");
      renderDrawerEvents(null);
    }

    updateLiveNumProcCheck();
    refreshNatinfUi();
    drawerBackdropEl.classList.add("open");
    if (drawerBodyEl) drawerBodyEl.scrollTop = 0;
    if (proc || complementPrefill) {
      inNumProcEl.focus();
    } else {
      inMisEnCauseEl.focus();
    }
  }

  function closeDrawer() {
    closeAllAutocompletes();
    drawerBackdropEl.classList.remove("open");
    editingProcId = null;
    editingProcRef = null;
  }

  async function refreshAll(preserveAnchor) {
    sessionCtx = await loadSessionContext();
    renderSessionRoleBadge(sessionBadgeEl, sessionCtx);
    if (btnOnlyMineEl) {
      btnOnlyMineEl.classList.toggle("hidden", !sessionCtx.connectedAgent);
    }

    const [rawProcs, rawCommunes, rawThemes, rawNatinf, rawEvents] = await Promise.all([
      grist.docApi.fetchTable("Procedures"),
      grist.docApi.fetchTable("Referentiel_Communes"),
      grist.docApi.fetchTable("Referentiel_Themes"),
      grist.docApi.fetchTable("Referentiel_NATINF"),
      grist.docApi.fetchTable("Evenements_Suivi"),
    ]);

    allCommunes = tableToRows(rawCommunes).filter((c) => c && c.Commune)
      .sort((a, b) => String(a.Commune).localeCompare(String(b.Commune), "fr"));
    communesById = {};
    communesByKey = {};
    for (const c of allCommunes) {
      communesById[c.id] = c;
      communesByKey[normalizeText(c.Commune)] = c;
    }

    allThemes = tableToRows(rawThemes).filter((t) => t && t.Theme)
      .sort((a, b) => String(a.Theme).localeCompare(String(b.Theme), "fr"));
    themesById = {};
    for (const t of allThemes) themesById[t.id] = t;

    natinfList = [];
    natinfByCode = {};
    for (const n of tableToRows(rawNatinf)) {
      if (n && n.Code_NATINF) {
        const code = String(n.Code_NATINF).trim();
        natinfByCode[code] = n;
        natinfList.push(Object.assign({}, n, { Code_NATINF: code }));
      }
    }

    allEvents = tableToRows(rawEvents);
    allDisplayRecords = buildDisplayRecords(tableToRows(rawProcs), {
      agentsById: sessionCtx.agentsById,
      communesById,
      themesById,
    });
    topNatinfCodes = computeTopNatinfCodes(allDisplayRecords, 8);

    populateFilterControls();
    renderTable(Boolean(preserveAnchor));
  }

  drawerFormEl.addEventListener("submit", async (evt) => {
    evt.preventDefault();
    showBanner(drawerErrEl, null);

    const numProc = inNumProcEl.value.trim();
    const agentId = Number(inAgentEl.value) || 0;
    if (!numProc) {
      showBanner(drawerErrEl, "Le numéro de procédure est obligatoire.", "err");
      flashField(inNumProcEl);
      return;
    }
    if (!agentId) {
      showBanner(drawerErrEl, "Veuillez sélectionner un agent enquêteur.", "err");
      flashField(inAgentEl);
      return;
    }

    const communeTxt = inCommuneInputEl.value.trim();
    let communeId = 0;
    if (communeTxt) {
      const comMatch = communesByKey[normalizeText(communeTxt)];
      if (!comMatch) {
        showBanner(drawerErrEl, "Commune introuvable dans le référentiel : sélectionnez une commune proposée ou videz le champ.", "err");
        flashField(inCommuneInputEl);
        return;
      }
      communeId = comMatch.id;
    }

    const codesClean = normalizeNatinfCodesList(inCodesNatinfEl.value).join("_");
    inCodesNatinfEl.value = codesClean;

    const fields = {
      Num_Procedure: numProc,
      Num_Dossier_OSCEAN: inNumOsceanEl.value.trim(),
      Agent_Enqueteur: agentId,
      Co_Enqueteurs: inCoEnqueteursEl.value.trim(),
      Est_Complement: Boolean(inEstComplementEl.checked),
      Procedure_Parente: Number(inProcedureParenteEl.value) || 0,
      Mis_En_Cause: inMisEnCauseEl.value.trim(),
      Partie_Civile: inPartieCivileEl.value.trim(),
      Commune: communeId,
      Theme_PDC: Number(inThemeEl.value) || 0,
      Localisation_Objet: inLocalisationObjetEl.value.trim(),
      Codes_NATINF: codesClean,
      Description: inDescriptionEl.value.trim(),
      Date_Ouverture: parseDateToTs(inDateOuvertureEl.value),
      Date_Cloture: parseDateToTs(inDateClotureEl.value),
      Date_Transmission_Parquet: parseDateToTs(inDateTransmissionEl.value),
      Statut: inStatutEl.value,
      Echeance_Note: inEcheanceNoteEl.value.trim(),
      Num_Parquet: inNumParquetEl.value.trim(),
      Num_Parquet_Complementaire: inNumParquetCompEl.value.trim(),
      Tribunal: inTribunalEl.value.trim() || CONFIG.tribunalDefaut,
      Orientation_Parquet: inOrientationEl.value,
      Date_Audience: parseDateToTs(inDateAudienceEl.value),
      Orientation_Details: inOrientationDetailsEl.value.trim(),
      Decision_Audience: inDecisionAudienceEl.value.trim(),
      Source_Maj: "Interface Grist " + todayIso(),
    };

    lastEditedRowId = editingProcId;
    pendingAnchor = captureScrollAnchor(tableWrapEl, editingProcId);
    btnSaveProcEl.disabled = true;
    try {
      let freshProcs = allDisplayRecords;
      try {
        const rawFresh = await grist.docApi.fetchTable("Procedures");
        freshProcs = tableToRows(rawFresh);
      } catch (e) {
        freshProcs = allDisplayRecords;
      }
      const conflict = findProcedureNumberConflict(freshProcs, numProc, editingProcId);
      if (conflict) {
        const parentId = Number(inProcedureParenteEl.value) || 0;
        const suggestion = (inEstComplementEl.checked && parentId)
          ? (buildComplementPrefill(
              freshProcs.find((p) => Number(p.id) === parentId) || conflict,
              freshProcs
            ) || {}).Num_Procedure
          : computeNextProcedureNumber(freshProcs, new Date().getFullYear());
        showNumProcDuplicateHint(conflict, suggestion);
        showBanner(
          drawerErrEl,
          "Numéro déjà attribué : « " + numProc + " » existe dans le registre. Suggestion libre : " + (suggestion || "vérifier") + ".",
          "err"
        );
        flashField(inNumProcEl);
        return;
      }

      if (editingProcId) {
        await grist.docApi.applyUserActions([["UpdateRecord", "Procedures", editingProcId, fields]]);
        showBanner(bannerEl, "Procédure mise à jour : " + numProc + ".", "ok");
      } else {
        const res = await grist.docApi.applyUserActions([["AddRecord", "Procedures", null, fields]]);
        const newId = res && res.retValues && res.retValues[0];
        if (newId) lastEditedRowId = newId;
        showBanner(bannerEl, "Procédure créée : " + numProc + ".", "ok");
      }
      closeDrawer();
      await refreshAll(true);
    } catch (err) {
      showBanner(drawerErrEl, formatGristError(err), "err");
    } finally {
      btnSaveProcEl.disabled = false;
    }
  });

  btnAddEventEl.addEventListener("click", async () => {
    if (!editingProcId) return;
    const comment = inEvtCommentEl.value.trim();
    if (!comment) {
      showBanner(drawerErrEl, "Saisissez un commentaire avant d'ajouter au journal.", "warn");
      return;
    }
    btnAddEventEl.disabled = true;
    try {
      await grist.docApi.applyUserActions([[
        "AddRecord",
        "Evenements_Suivi",
        null,
        {
          Procedure: editingProcId,
          Date_Evenement: parseDateToTs(inEvtDateEl.value) || parseDateToTs(todayIso()),
          Type_Evenement: inEvtTypeEl.value,
          Auteur: (sessionCtx.connectedAgent && sessionCtx.connectedAgent.id) || 0,
          Commentaire: comment,
        },
      ]]);
      inEvtCommentEl.value = "";
      const rawEvents = await grist.docApi.fetchTable("Evenements_Suivi");
      allEvents = tableToRows(rawEvents);
      renderDrawerEvents(editingProcId);
      showBanner(bannerEl, "Événement ajouté au journal de suivi.", "ok");
    } catch (err) {
      showBanner(drawerErrEl, formatGristError(err), "err");
    } finally {
      btnAddEventEl.disabled = false;
    }
  });

  btnDeleteProcEl.addEventListener("click", () => {
    if (!sessionCtx.isManager || !editingProcId) return;
    const proc = allDisplayRecords.find((r) => Number(r.id) === Number(editingProcId));
    deleteMsgEl.textContent = "Supprimer définitivement la procédure « " + ((proc && proc.Num_Procedure) || editingProcId) + " » et son journal de suivi ?";
    showBanner(deleteErrEl, null);
    deleteBackdropEl.classList.add("open");
  });

  btnConfirmDeleteProcEl.addEventListener("click", async () => {
    if (!sessionCtx.isManager || !editingProcId) return;
    btnConfirmDeleteProcEl.disabled = true;
    pendingAnchor = captureScrollAnchor(tableWrapEl, null);
    try {
      const evtIds = allEvents.filter((ev) => Number(ev.Procedure) === Number(editingProcId)).map((ev) => ev.id);
      const actions = evtIds.map((eid) => ["RemoveRecord", "Evenements_Suivi", eid]);
      actions.push(["RemoveRecord", "Procedures", editingProcId]);
      await grist.docApi.applyUserActions(actions);
      deleteBackdropEl.classList.remove("open");
      closeDrawer();
      showBanner(bannerEl, "Procédure supprimée.", "ok");
      await refreshAll(true);
    } catch (err) {
      showBanner(deleteErrEl, formatGristError(err), "err");
    } finally {
      btnConfirmDeleteProcEl.disabled = false;
    }
  });

  btnNewComplementEl.addEventListener("click", () => {
    if (!editingProcRef) return;
    const prefill = buildComplementPrefill(editingProcRef, allDisplayRecords);
    if (prefill) openDrawer(null, prefill);
  });

  drawerQuickActionsEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest("[data-quick-action]");
    if (!btn) return;
    const action = btn.getAttribute("data-quick-action");
    const today = todayIso();
    let focusTarget = inStatutEl;
    let noticeMsg = "";

    secDetailsParquetEl.open = true;
    if (action === "apresenter") {
      inStatutEl.value = "À présenter / À transmettre";
      focusTarget = inEcheanceNoteEl;
      noticeMsg = "Statut positionné sur « À présenter / À transmettre ». Vérifiez puis cliquez sur Enregistrer.";
    } else if (action === "cloturer") {
      if (!inDateClotureEl.value) inDateClotureEl.value = today;
      inStatutEl.value = "Clôturée";
      focusTarget = inDateClotureEl;
      noticeMsg = "Date de clôture et statut pré-remplis sans sauvegarde automatique. Vérifiez puis cliquez sur Enregistrer.";
    } else if (action === "transmettre") {
      if (!inDateClotureEl.value) inDateClotureEl.value = today;
      if (!inDateTransmissionEl.value) inDateTransmissionEl.value = today;
      inStatutEl.value = "Transmise parquet";
      focusTarget = inNumParquetEl;
      noticeMsg = "Transmission parquet pré-remplie (sans enregistrement automatique). Renseignez le n° parquet si connu puis cliquez sur Enregistrer.";
    } else if (action === "suite") {
      inStatutEl.value = "Suite connue";
      focusTarget = inOrientationEl;
      noticeMsg = "Statut positionné sur « Suite connue ». Choisissez l'orientation puis cliquez sur Enregistrer.";
    }

    drawerStatusBadgeEl.innerHTML = renderBadge(inStatutEl.value, CONFIG.statutPalette);
    drawerQuickNoticeEl.textContent = noticeMsg;
    drawerQuickNoticeEl.classList.remove("hidden");
    flashField(focusTarget);
  });

  btnAnalyzeOsceanEl.addEventListener("click", () => {
    const parsed = parseOsceanTextBlock(inOsceanPasteEl.value, allCommunes, natinfByCode);
    const detected = [];
    if (parsed.numOscean) {
      if (!inNumOsceanEl.value.trim()) inNumOsceanEl.value = parsed.numOscean;
      detected.push("OSCEAN " + parsed.numOscean);
    }
    if (parsed.dateOuverture) {
      if (!dateOuvertureTouched) inDateOuvertureEl.value = parsed.dateOuverture;
      detected.push("Date " + formatDateFr(parsed.dateOuverture));
    }
    if (parsed.communeNom) {
      if (!inCommuneInputEl.value.trim()) inCommuneInputEl.value = parsed.communeNom;
      detected.push("Commune " + parsed.communeNom);
    }
    if (parsed.codesNatinf.length) {
      const merged = normalizeNatinfCodesList([inCodesNatinfEl.value, parsed.codesNatinf.join("_")].filter(Boolean).join("_"));
      inCodesNatinfEl.value = merged.join("_");
      refreshNatinfUi();
      detected.push("NATINF " + parsed.codesNatinf.join(", "));
    }
    osceanPasteSummaryEl.textContent = detected.length
      ? ("Détecté (champs existants conservés) : " + detected.join(" · "))
      : "Aucun numéro OSCEAN, date, commune ou code NATINF reconnu dans ce texte.";
  });

  btnAddNatinfEl.addEventListener("click", () => {
    const raw = natinfQuickSearchEl.value.trim();
    const m = raw.match(/^(\d+)/);
    if (m) {
      addNatinfCode(m[1]);
      natinfQuickSearchEl.value = "";
      return;
    }
    const found = searchReferenceItems(
      natinfList,
      raw,
      (n) => n.Code_NATINF + " " + (n.Qualification || "") + " " + (n.Nature || ""),
      1
    );
    if (found.length) {
      addNatinfCode(found[0].Code_NATINF);
      natinfQuickSearchEl.value = "";
    }
  });

  natinfSelectedChipsEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest("[data-rm-natinf]");
    if (btn) removeNatinfCode(btn.getAttribute("data-rm-natinf"));
  });

  natinfFrequentChipsEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest("[data-freq-natinf]");
    if (!btn) return;
    const code = btn.getAttribute("data-freq-natinf");
    const actuels = normalizeNatinfCodesList(inCodesNatinfEl.value);
    if (actuels.includes(code)) {
      removeNatinfCode(code);
    } else {
      addNatinfCode(code);
    }
  });

  inCodesNatinfEl.addEventListener("input", refreshNatinfUi);
  inDateOuvertureEl.addEventListener("input", () => { dateOuvertureTouched = true; });
  inDateOuvertureEl.addEventListener("change", () => { dateOuvertureTouched = true; });
  inNumProcEl.addEventListener("input", updateLiveNumProcCheck);
  numProcDupHintEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest("#btnUseSuggestedNum");
    if (!btn) return;
    const m = btn.textContent.match(/Utiliser\s+(.+)$/);
    if (m) {
      inNumProcEl.value = m[1].trim();
      updateLiveNumProcCheck();
      inNumProcEl.focus();
    }
  });

  drawerAnomaliesBoxEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest("[data-focus-field]");
    if (!btn) return;
    const fid = btn.getAttribute("data-focus-field");
    const target = fid ? document.getElementById(fid) : null;
    flashField(target);
  });

  drawerParentLinkEl.addEventListener("click", () => {
    const pid = Number(drawerParentLinkEl.getAttribute("data-open-proc-id")) || 0;
    const parent = pid ? allDisplayRecords.find((r) => Number(r.id) === pid) : null;
    if (parent) {
      lastEditedRowId = pid;
      openDrawer(parent);
    }
  });

  tableBodyEl.addEventListener("click", (evt) => {
    const linkBtn = evt.target.closest("[data-open-proc-id]");
    if (linkBtn) {
      evt.stopPropagation();
      const targetId = Number(linkBtn.getAttribute("data-open-proc-id")) || 0;
      const targetProc = targetId ? allDisplayRecords.find((r) => Number(r.id) === targetId) : null;
      if (targetProc) {
        lastEditedRowId = targetId;
        openDrawer(targetProc);
      }
      return;
    }
    const tr = evt.target.closest("tr[data-row-id]");
    if (!tr) return;
    const id = Number(tr.getAttribute("data-row-id"));
    const proc = allDisplayRecords.find((r) => Number(r.id) === id);
    if (proc) {
      lastEditedRowId = id;
      openDrawer(proc);
    }
  });

  document.querySelectorAll("#regTable thead th[data-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.getAttribute("data-sort");
      if (sortKey === key) {
        sortDir = sortDir === "asc" ? "desc" : "asc";
      } else {
        sortKey = key;
        sortDir = "asc";
      }
      renderTable(false);
    });
  });

  kpiBarEl.addEventListener("click", (evt) => {
    const btn = evt.target.closest(".reg-kpi-pill");
    if (!btn) return;
    const kpi = btn.getAttribute("data-kpi") || "all";
    activeKpi = (activeKpi === kpi && kpi !== "all") ? "all" : kpi;
    kpiBarEl.querySelectorAll(".reg-kpi-pill").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-kpi") === activeKpi);
    });
    renderTable(false);
  });

  [fSearchEl, fAnneeEl, fAgentEl, fStatutEl, fOrientationEl, fThemeEl, fNiveauAlerteEl, fOnlyComplementsEl, fOnlyAnomaliesEl].forEach((el) => {
    el.addEventListener(el.type === "search" ? "input" : "change", () => renderTable(false));
  });

  if (btnOnlyMineEl) {
    btnOnlyMineEl.addEventListener("click", () => {
      onlyMine = !onlyMine;
      btnOnlyMineEl.classList.toggle("active", onlyMine);
      renderTable(false);
    });
  }

  if (btnDensityToggleEl) {
    btnDensityToggleEl.addEventListener("click", () => {
      const isCompact = regWrapEl && regWrapEl.classList.contains("density-compact");
      applyDensity(isCompact ? "comfortable" : "compact");
    });
  }

  document.getElementById("btnResetFilters").addEventListener("click", () => {
    fSearchEl.value = "";
    fAnneeEl.value = "";
    fAgentEl.value = "";
    fStatutEl.value = "";
    fOrientationEl.value = "";
    fThemeEl.value = "";
    fNiveauAlerteEl.value = "";
    fOnlyComplementsEl.checked = false;
    fOnlyAnomaliesEl.checked = false;
    onlyMine = false;
    if (btnOnlyMineEl) btnOnlyMineEl.classList.remove("active");
    activeKpi = "all";
    kpiBarEl.querySelectorAll(".reg-kpi-pill").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-kpi") === "all");
    });
    renderTable(false);
  });

  document.addEventListener("keydown", (evt) => {
    const tag = evt.target && evt.target.tagName ? evt.target.tagName.toUpperCase() : "";
    const inEditable = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (evt.target && evt.target.isContentEditable);
    const drawerOpen = drawerBackdropEl.classList.contains("open");
    const deleteOpen = deleteBackdropEl.classList.contains("open");

    if (evt.key === "Escape") {
      if ((communeAcMenuEl && communeAcMenuEl.classList.contains("open")) || (natinfAcMenuEl && natinfAcMenuEl.classList.contains("open"))) {
        evt.preventDefault();
        closeAllAutocompletes();
        return;
      }
      if (deleteOpen) {
        evt.preventDefault();
        deleteBackdropEl.classList.remove("open");
        return;
      }
      if (drawerOpen) {
        evt.preventDefault();
        closeDrawer();
      }
      return;
    }

    if ((evt.ctrlKey || evt.metaKey) && evt.key === "Enter" && drawerOpen && !deleteOpen) {
      evt.preventDefault();
      if (typeof drawerFormEl.requestSubmit === "function") {
        drawerFormEl.requestSubmit();
      } else {
        btnSaveProcEl.click();
      }
      return;
    }

    if (!inEditable && !drawerOpen && !deleteOpen && !evt.ctrlKey && !evt.altKey && !evt.metaKey) {
      if (evt.key === "/") {
        evt.preventDefault();
        fSearchEl.focus();
      } else if (evt.key === "n" || evt.key === "N") {
        evt.preventDefault();
        openDrawer(null);
      }
    }
  });

  document.getElementById("btnNewProc").addEventListener("click", () => openDrawer(null));
  document.getElementById("btnCloseDrawer").addEventListener("click", closeDrawer);
  document.getElementById("btnCancelDrawer").addEventListener("click", closeDrawer);
  document.getElementById("btnCancelDeleteProc").addEventListener("click", () => deleteBackdropEl.classList.remove("open"));
  document.getElementById("btnRefresh").addEventListener("click", () => refreshAll(true));

  document.getElementById("btnExportCsv").addEventListener("click", () => {
    const exp = buildFullExportRows(filteredRecords);
    const today = todayIso();
    downloadCsv(CONFIG.csvPrefix + "_procedures_" + today + ".csv", exp.headers, exp.rows);
  });

  document.getElementById("btnExportParquet").addEventListener("click", () => {
    const exp = buildParquetExportRows(filteredRecords);
    const today = todayIso();
    downloadCsv(CONFIG.csvPrefix + "_export_parquet_" + today + ".csv", exp.headers, exp.rows);
  });

  grist.onRecords(() => {
    pendingAnchor = pendingAnchor || captureScrollAnchor(tableWrapEl, lastEditedRowId);
    clearTimeout(reloadTimer);
    reloadTimer = setTimeout(() => {
      refreshAll(true).catch((err) => showBanner(bannerEl, formatGristError(err), "err"));
    }, 150);
  });

  refreshAll(false).catch((err) => showBanner(bannerEl, formatGristError(err), "err"));
})();
""".replace("__CFG_JSON__", cfg_json)

    return {
        "_html": envelopper_document_html("Registre des procédures", body_html, extra_css=REGISTRE_CSS),
        "_js": COMMON_JS_HELPERS + "\n" + js_pure + "\n" + js_app,
    }
