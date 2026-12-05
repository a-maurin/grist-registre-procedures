# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Socle CSS, icônes SVG, JS et constructeurs HTML communs aux widgets du registre des procédures."""

import html
import json

from configurer_colonnes import (
    CHOIX_NIVEAU_ALERTE,
    CHOIX_ORIENTATION,
    CHOIX_ROLE,
    CHOIX_STATUT,
    CHOIX_TYPE_EVENEMENT,
    OPTIONS_NIVEAU_ALERTE,
    OPTIONS_ORIENTATION,
    OPTIONS_ROLE,
    OPTIONS_STATUT,
)

CUSTOM_WIDGET_BUILDER_URL = "https://gristlabs.github.io/grist-widget/custom-widget-builder/index.html"
GRIST_PLUGIN_API_URL = "https://docs.getgrist.com/grist-plugin-api.js"

SVG_ICONS = {
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><path d="M9 12h6"></path><path d="M9 16h4"></path>',
    "chart": '<path d="M3 3v18h18"></path><path d="M7 15v-4"></path><path d="M12 15V7"></path><path d="M17 15v-7"></path>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path>',
    "help": '<circle cx="12" cy="12" r="10"></circle><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path><path d="M12 17h.01"></path>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>',
    "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle>',
    "refresh": '<path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path><path d="M16 16h5v5"></path>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"></path><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"></path><path d="M7 21h10"></path><path d="M12 3v18"></path><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"></path>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line>',
    "search": '<circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line>',
    "filter": '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"></polygon>',
    "reset": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path>',
    "alert-circle": '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line>',
    "info": '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line>',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline>',
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>',
    "clock": '<circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline>',
    "printer": '<polyline points="6 9 6 2 18 2 18 9"></polyline><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect x="6" y="14" width="12" height="8"></rect>',
    "trash": '<polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>',
    "x": '<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line>',
    "edit": '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>',
    "density": '<line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="18" x2="21" y2="18"></line>',
    "folder": '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"></path>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line>',
    "chevron-down": '<polyline points="6 9 12 15 18 9"></polyline>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>',
    "check": '<polyline points="20 6 9 17 4 12"></polyline>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>',
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>',
    "keyboard": '<rect x="2" y="6" width="20" height="12" rx="2" ry="2"></rect><path d="M6 10h.01"></path><path d="M10 10h.01"></path><path d="M14 10h.01"></path><path d="M18 10h.01"></path><path d="M8 14h8"></path>',
}


def svg_icon(name, size=15):
    """Retourne un élément SVG inline cohérent pour l'interface serveur."""
    inner = SVG_ICONS.get(name, "")
    return (
        f'<svg class="sig-ico" width="{int(size)}" height="{int(size)}" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{inner}</svg>'
    )


BASE_CSS = """
:root {
  --sig-bg: #f3f5f8;
  --sig-surface: #ffffff;
  --sig-surface-2: #f8fafc;
  --sig-border: #dce3ec;
  --sig-border-strong: #c5d0de;
  --sig-text: #0f172a;
  --sig-muted: #526277;
  --sig-primary: #134e7e;
  --sig-primary-hover: #0d3c63;
  --sig-primary-soft: #eaf2fa;
  --sig-danger: #b91c1c;
  --sig-danger-bg: #fef2f2;
  --sig-danger-border: #fecaca;
  --sig-warn: #92400e;
  --sig-warn-bg: #fffbeb;
  --sig-warn-border: #fde68a;
  --sig-ok: #166534;
  --sig-ok-bg: #f0fdf4;
  --sig-ok-border: #bbf7d0;
  --sig-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
  --sig-radius: 10px;
  --sig-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--sig-bg);
  color: var(--sig-text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
  -webkit-font-smoothing: antialiased;
}
.sig-ico {
  display: inline-block;
  vertical-align: middle;
  flex-shrink: 0;
}
.sig-num, .sig-date {
  font-variant-numeric: tabular-nums;
}
.sig-mono {
  font-family: var(--sig-mono);
  font-variant-numeric: tabular-nums;
}
.sig-wrap {
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: 12px 14px 20px;
}
.sig-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: var(--sig-radius);
  box-shadow: var(--sig-shadow);
  padding: 12px 16px;
  margin-bottom: 10px;
}
.sig-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.sig-title-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: var(--sig-primary-soft);
  color: var(--sig-primary);
  border: 1px solid #cde0f2;
  flex-shrink: 0;
}
.sig-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--sig-text);
}
.sig-subtitle {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--sig-muted);
}
.sig-card {
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: var(--sig-radius);
  box-shadow: var(--sig-shadow);
  padding: 14px 16px;
  margin-bottom: 10px;
}
.sig-card h2 {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 700;
  color: var(--sig-text);
}
.sig-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.sig-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.sig-grid-2 > *, .sig-grid-3 > * { min-width: 0; }
@media (max-width: 900px) {
  .sig-grid-2, .sig-grid-3 { grid-template-columns: 1fr; }
}
.sig-toolbar, .sig-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: var(--sig-radius);
  box-shadow: var(--sig-shadow);
  padding: 9px 12px;
  margin-bottom: 10px;
}
.sig-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  border: 1px solid rgba(15, 23, 42, 0.08);
  white-space: nowrap;
  line-height: 1.35;
}
.badge-info { background: #eaf2fa; color: #0d3c63; border-color: #b8d4ee; }
.badge-warn { background: #fffbeb; color: #92400e; border-color: #fde68a; }
.badge-danger { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
.badge-neutral { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }
.badge-critique { background: #ffe3e3; color: #c92a2a; border-color: #ffa8a8; font-weight: 700; }
.badge-acompleter { background: #fff3bf; color: #8f4f00; border-color: #ffe066; font-weight: 700; }
.badge-informatif { background: #f1f5f9; color: #475569; border-color: #cbd5e1; font-weight: 600; }
.badge-ok { background: #ecfdf5; color: #15803d; border-color: #bbf7d0; font-weight: 600; }
.sig-role-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
  border: 1px solid var(--sig-border);
}
.sig-role-manager {
  background: #eaf2fa;
  color: #0d3c63;
  border-color: #b8d4ee;
}
.sig-role-agent {
  background: #f1f5f9;
  color: #334155;
  border-color: #cbd5e1;
}
.sig-field {
  margin-bottom: 10px;
}
.sig-field label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
}
.sig-input, .sig-select, .sig-textarea,
.sig-field input, .sig-field select, .sig-field textarea {
  width: 100%;
  padding: 7px 9px;
  border: 1px solid var(--sig-border-strong);
  border-radius: 7px;
  font-family: inherit;
  font-size: 12.5px;
  background: var(--sig-surface);
  color: var(--sig-text);
  transition: border-color 120ms ease, box-shadow 120ms ease;
}
.sig-field input[type="checkbox"] {
  width: auto;
  margin-right: 6px;
}
.sig-field input:focus, .sig-field select:focus, .sig-field textarea:focus,
.sig-input:focus, .sig-select:focus {
  outline: none;
  border-color: var(--sig-primary);
  box-shadow: 0 0 0 3px rgba(19, 78, 126, 0.14);
}
.sig-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  border: 1px solid var(--sig-border-strong);
  background: var(--sig-surface);
  color: #1e293b;
  border-radius: 7px;
  padding: 6px 11px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
  white-space: nowrap;
  transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease, box-shadow 120ms ease;
}
.sig-btn:hover { background: #f1f5f9; border-color: #94a3b8; }
.sig-btn:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px rgba(19, 78, 126, 0.2);
}
.sig-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.sig-btn-primary {
  background: var(--sig-primary);
  border-color: var(--sig-primary);
  color: #ffffff;
}
.sig-btn-primary:hover { background: var(--sig-primary-hover); border-color: var(--sig-primary-hover); }
.sig-btn-danger {
  background: var(--sig-danger-bg);
  border-color: var(--sig-danger-border);
  color: var(--sig-danger);
}
.sig-btn-danger:hover { background: #fee2e2; border-color: #fca5a5; }
.sig-btn-sm {
  padding: 4px 8px;
  font-size: 11.5px;
  border-radius: 6px;
}
.sig-btn-toggle.active {
  background: var(--sig-primary-soft);
  border-color: var(--sig-primary);
  color: var(--sig-primary);
}
.sig-banner {
  display: none;
  border-radius: 8px;
  padding: 9px 12px;
  margin-bottom: 10px;
  font-size: 12.5px;
  font-weight: 600;
}
.sig-banner-ok { background: var(--sig-ok-bg); border: 1px solid var(--sig-ok-border); color: var(--sig-ok); }
.sig-banner-warn { background: var(--sig-warn-bg); border: 1px solid var(--sig-warn-border); color: var(--sig-warn); }
.sig-banner-err { background: var(--sig-danger-bg); border: 1px solid var(--sig-danger-border); color: #991b1b; }
.sig-table-wrap {
  background: var(--sig-surface);
  border: 1px solid var(--sig-border);
  border-radius: var(--sig-radius);
  box-shadow: var(--sig-shadow);
  max-width: 100%;
  overflow: auto;
}
.sig-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  font-variant-numeric: tabular-nums;
}
.sig-table th {
  text-align: left;
  padding: 9px 10px;
  background: #f6f8fb;
  border-bottom: 1px solid var(--sig-border);
  color: #475569;
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.02em;
  white-space: nowrap;
}
.sig-table th.sig-th-sort { cursor: pointer; user-select: none; }
.sig-table th.sig-th-sort:hover { color: var(--sig-primary); }
.sig-table td {
  padding: 8px 10px;
  border-bottom: 1px solid #eef2f6;
  vertical-align: top;
  overflow-wrap: break-word;
}
.sig-modal-backdrop {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  backdrop-filter: blur(1px);
  z-index: 1000;
  align-items: center;
  justify-content: center;
  padding: 16px;
}
.sig-modal-backdrop.open { display: flex; }
.sig-modal {
  background: var(--sig-surface);
  border-radius: 12px;
  border: 1px solid var(--sig-border);
  box-shadow: 0 20px 45px rgba(15, 23, 42, 0.2);
  max-width: 640px;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  padding: 18px 20px;
}
.hidden { display: none !important; }
"""

PRINT_CSS = """
@media print {
  @page { margin: 12mm; }
  html, body {
    background: #ffffff !important;
    color: #000000 !important;
  }
  .no-print,
  .sig-toolbar,
  .sig-filters,
  .sig-modal-backdrop,
  button.no-print {
    display: none !important;
  }
  html, body, .sig-wrap, .sig-table-wrap {
    overflow: visible !important;
    height: auto !important;
    max-height: none !important;
    width: 100% !important;
    max-width: none !important;
    padding: 0 !important;
    margin: 0 !important;
  }
  .sig-card, .print-avoid-break {
    break-inside: avoid;
    page-break-inside: avoid;
    box-shadow: none !important;
  }
}
"""

_COMMON_JS_TEMPLATE = r"""
const SVG_ICONS_MAP = __SVG_ICONS_JSON__;

function svgIcon(name, size) {
  const s = size || 15;
  const inner = SVG_ICONS_MAP[name] || "";
  return '<svg class="sig-ico" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + inner + "</svg>";
}

function tableToRows(tableData) {
  if (!tableData || !Array.isArray(tableData.id)) return [];
  const keys = Object.keys(tableData);
  const rows = [];
  for (let i = 0; i < tableData.id.length; i++) {
    const row = {};
    for (const k of keys) {
      row[k] = tableData[k][i];
    }
    rows.push(row);
  }
  return rows;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#x27;");
}

function normalizeText(str) {
  return String(str ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

function formatDateFr(val) {
  if (val === null || val === undefined || val === "") return "";
  if (typeof val === "string" && /^\d{4}-\d{2}-\d{2}$/.test(val.trim())) {
    const p = val.trim().split("-");
    return p[2] + "/" + p[1] + "/" + p[0];
  }
  const num = Number(val);
  if (!Number.isFinite(num)) return String(val);
  const d = new Date(num * 1000);
  if (Number.isNaN(d.getTime())) return String(val);
  const dd = String(d.getUTCDate()).padStart(2, "0");
  const mm = String(d.getUTCMonth() + 1).padStart(2, "0");
  const yyyy = d.getUTCFullYear();
  return dd + "/" + mm + "/" + yyyy;
}

function toDateInputValue(val) {
  if (val === null || val === undefined || val === "") return "";
  if (typeof val === "string" && /^\d{4}-\d{2}-\d{2}/.test(val.trim())) {
    return val.trim().slice(0, 10);
  }
  const num = Number(val);
  if (!Number.isFinite(num)) return "";
  const d = new Date(num * 1000);
  if (Number.isNaN(d.getTime())) return "";
  const dd = String(d.getUTCDate()).padStart(2, "0");
  const mm = String(d.getUTCMonth() + 1).padStart(2, "0");
  return d.getUTCFullYear() + "-" + mm + "-" + dd;
}

function parseDateToTs(str) {
  if (!str) return null;
  const parts = String(str).trim().split("-").map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return null;
  const ms = Date.UTC(parts[0], parts[1] - 1, parts[2], 0, 0, 0);
  return Math.floor(ms / 1000);
}

function formatGristError(err) {
  const raw = (err && (err.message || String(err))) || "Erreur inconnue";
  if (raw.includes("Access") || raw.includes("Blocked") || raw.includes("403")) {
    return "Opération refusée par les règles d'accès Grist (" + raw + ").";
  }
  return "Échec de l'opération : " + raw;
}

function showBanner(el, msg, kind) {
  if (!el) return;
  if (!msg) {
    el.style.display = "none";
    el.textContent = "";
    el.className = "sig-banner";
    return;
  }
  const cls = kind === "err" ? "sig-banner-err" : (kind === "warn" ? "sig-banner-warn" : "sig-banner-ok");
  el.className = "sig-banner " + cls;
  el.textContent = msg;
  el.style.display = "block";
}

function computeAlertLevel(record) {
  const niv = record && typeof record.Niveau_Alerte === "string" ? record.Niveau_Alerte.trim() : "";
  if (niv === "Critique" || niv === "À compléter" || niv === "Informatif" || niv === "OK") {
    return niv;
  }
  const anom = String((record && record.Anomalies_Detectees) || "").trim();
  if (!anom) return "OK";
  if (anom.includes("[Critique]")) return "Critique";
  if (anom.includes("[À compléter]")) return "À compléter";
  if (anom.includes("[Informatif]")) return "Informatif";
  return "À compléter";
}

function parseAnomaliesList(anomaliesStr) {
  const raw = String(anomaliesStr || "").trim();
  if (!raw) return [];
  return raw
    .split(/\s*\|\s*/)
    .map((s) => s.trim())
    .filter(Boolean)
    .map((item) => {
      let level = "À compléter";
      let label = item;
      const m = item.match(/^\[(Critique|À compléter|Informatif)\]\s*(.+)$/);
      if (m) {
        level = m[1];
        label = m[2].trim();
      }
      let targetFieldId = "";
      if (/doublon|pr[eé]fixe/i.test(label)) {
        targetFieldId = "inNumProc";
      } else if (/oscean/i.test(label)) {
        targetFieldId = "inNumOscean";
      } else if (/cl[oô]ture|ouverture/i.test(label)) {
        targetFieldId = "inDateCloture";
      } else if (/natinf/i.test(label)) {
        targetFieldId = "inCodesNatinf";
      } else if (/parquet/i.test(label)) {
        targetFieldId = "inNumParquet";
      }
      return { level, label, raw: item, targetFieldId };
    });
}

function renderAlertBadge(level, tooltip) {
  const niv = level || "OK";
  const tip = tooltip ? ' title="' + escapeHtml(tooltip) + '"' : "";
  if (niv === "Critique") {
    return '<span class="sig-badge badge-critique"' + tip + ">" + svgIcon("alert-circle", 12) + " Critique</span>";
  }
  if (niv === "À compléter") {
    return '<span class="sig-badge badge-acompleter"' + tip + ">" + svgIcon("alert-triangle", 12) + " À compléter</span>";
  }
  if (niv === "Informatif") {
    return '<span class="sig-badge badge-informatif"' + tip + ">" + svgIcon("info", 12) + " Info</span>";
  }
  return '<span class="sig-badge badge-ok"' + tip + ">" + svgIcon("check-circle", 12) + " OK</span>";
}

function renderSessionRoleBadge(el, sessionCtx) {
  if (!el) return;
  const isMgr = Boolean(sessionCtx && sessionCtx.isManager);
  const roleLabel = isMgr ? "Gestionnaire" : "Agent";
  const nom = sessionCtx && sessionCtx.connectedAgent && sessionCtx.connectedAgent.Nom
    ? sessionCtx.connectedAgent.Nom + " · " + roleLabel
    : roleLabel;
  el.className = "sig-role-badge " + (isMgr ? "sig-role-manager" : "sig-role-agent");
  el.innerHTML = svgIcon(isMgr ? "shield" : "user", 13) + "<span>" + escapeHtml(nom) + "</span>";
}

async function loadSessionContext() {
  let agents = [];
  let connectedAgent = null;
  const agentsById = {};
  const agentsByNom = {};
  try {
    const rawAgents = await grist.docApi.fetchTable("Referentiel_Agents");
    agents = tableToRows(rawAgents).filter((r) => r && r.Nom);
    agents.sort((a, b) => String(a.Nom).localeCompare(String(b.Nom), "fr"));
    for (const a of agents) {
      agentsById[a.id] = a;
      agentsByNom[a.Nom] = a;
      if (a.Est_Connecte === true) {
        connectedAgent = {
          id: a.id,
          Nom: a.Nom,
          Email: a.Email || "",
          Trigramme: a.Trigramme || "",
          Role: a.Role || "Agent",
          Actif: a.Actif !== false,
        };
      }
    }
  } catch (e) {
    // Repli silencieux si Referentiel_Agents est inaccessible
  }

  let isManager = false;
  try {
    const rawGes = await grist.docApi.fetchTable("Acces_Gestionnaires");
    const gesRows = tableToRows(rawGes);
    isManager = gesRows.length > 0 && gesRows.some((r) => typeof r.Titre === "string" && r.Titre.length > 0);
  } catch (e) {
    isManager = false;
  }

  const activeAgents = agents.filter((a) => a.Actif !== false);
  return { agents, activeAgents, agentsById, agentsByNom, connectedAgent, isManager };
}

function buildCsvUtf8Bom(headers, rows) {
  const esc = (val) => {
    const s = String(val ?? "");
    if (/[;"\r\n]/.test(s)) {
      return '"' + s.replace(/"/g, '""') + '"';
    }
    return s;
  };
  const lines = [headers.map(esc).join(";")];
  for (const row of rows || []) {
    lines.push(row.map(esc).join(";"));
  }
  return "\uFEFF" + lines.join("\r\n");
}

function downloadCsv(filename, headers, rows) {
  const csv = buildCsvUtf8Bom(headers, rows);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function renderBadge(label, paletteMap, fallbackBg, fallbackFg) {
  if (!label) return '<span style="color:#94a3b8;">—</span>';
  const entry = (paletteMap && paletteMap[label]) || null;
  const bg = (entry && entry.fillColor) || fallbackBg || "#f1f5f9";
  const fg = (entry && entry.textColor) || fallbackFg || "#334155";
  return '<span class="sig-badge" style="background:' + escapeHtml(bg) + ';color:' + escapeHtml(fg) + ';">' + escapeHtml(label) + "</span>";
}
"""

COMMON_JS_HELPERS = _COMMON_JS_TEMPLATE.replace(
    "__SVG_ICONS_JSON__",
    json.dumps(SVG_ICONS, ensure_ascii=False),
)


def envelopper_document_html(titre, body_html, extra_css=""):
    """Assemble un document HTML5 autonome prêt pour Custom Widget Builder."""
    titre_safe = html.escape(titre)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{titre_safe}</title>\n"
        f'  <script src="{GRIST_PLUGIN_API_URL}"></script>\n'
        f"  <style>{BASE_CSS}\n{PRINT_CSS}\n{extra_css}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>"
    )


def construire_options_custom_widget(widget_spec, access="full"):
    """Construit la chaîne JSON de _grist_Views_section.options pour Custom Widget Builder."""
    return json.dumps(
        {
            "customView": json.dumps(
                {
                    "mode": "url",
                    "url": CUSTOM_WIDGET_BUILDER_URL,
                    "access": access,
                    "widgetOptions": {
                        "_html": widget_spec["_html"],
                        "_js": widget_spec["_js"],
                    },
                },
                ensure_ascii=False,
            )
        },
        ensure_ascii=False,
    )
