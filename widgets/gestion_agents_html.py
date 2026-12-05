# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML « 👥 Gestion des agents »."""

import html
import json

from config import CSV_PREFIX, EMAIL_PLACEHOLDER, SERVICE_NOM
from widgets.commun import (
    CHOIX_ROLE,
    COMMON_JS_HELPERS,
    OPTIONS_ROLE,
    envelopper_document_html,
    svg_icon,
)

GESTION_AGENTS_CSS = """
.ga-notice {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  background: var(--sig-primary-soft);
  border: 1px solid #b8d4ee;
  color: #0d3c63;
  border-radius: 9px;
  padding: 10px 12px;
  margin-bottom: 10px;
  font-size: 12.5px;
}
.ga-restricted {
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
.ga-row-self td {
  background: #f0f7ff;
}
.ga-row-inactif td {
  color: #64748b;
  background: #f8fafc;
}
#gaTableBody td {
  overflow-wrap: anywhere;
}
"""


def generer_widget_gestion_agents():
    """Retourne {_html, _js} pour le widget d'administration de Referentiel_Agents."""
    service_echappe = html.escape(SERVICE_NOM)
    email_placeholder_echappe = html.escape(EMAIL_PLACEHOLDER)
    body_html = f"""  <div class="sig-wrap">
    <div class="sig-header no-print">
      <div class="sig-title-row">
        <span class="sig-title-icon">{svg_icon("users", 18)}</span>
        <div>
          <h1 class="sig-title">Gestion des agents</h1>
          <p class="sig-subtitle">Annuaire du {service_echappe} (table Referentiel_Agents) utilisé pour le suivi des enquêtes et les droits d'accès.</p>
        </div>
        <span class="sig-badge badge-info sig-num" id="gaCountBadge">0 agents</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;">
        <span class="sig-role-badge sig-role-agent" id="gaSessionBadge">Vérification...</span>
        <button type="button" class="sig-btn" id="btnGaRefresh">{svg_icon("refresh", 14)} Actualiser</button>
        <button type="button" class="sig-btn hidden" id="btnGaExportCsv">{svg_icon("download", 14)} Exporter annuaire CSV</button>
        <button type="button" class="sig-btn sig-btn-primary hidden" id="btnGaAdd">{svg_icon("plus", 14)} Ajouter un agent</button>
      </div>
    </div>

    <div id="gaRestricted" class="ga-restricted hidden no-print">
      {svg_icon("alert-triangle", 22)}
      <span>Accès réservé aux gestionnaires du service.</span>
    </div>

    <div id="gaBanner" class="sig-banner no-print" role="status"></div>

    <div id="gaMainApp" class="hidden">
      <div class="ga-notice no-print">
        {svg_icon("shield", 16)}
        <div><strong>Rôles et partage Grist :</strong> le service distingue deux rôles métier configurables ici : <strong>Gestionnaire</strong> (pleins pouvoirs, suppression définitive, accès à la synthèse et au pilotage, et gestion de l'annuaire) et <strong>Agent</strong> (consultation, création et mise à jour des procédures du service sans suppression). Pour qu'un agent accède au classeur via ProConnect, invitez son courriel avec le rôle <strong>Éditeur</strong> dans le menu <em>Partager</em> de Grist.</div>
      </div>

      <div class="sig-toolbar no-print">
        <input type="search" class="sig-input" id="gaSearchInput" style="flex:1 1 260px;" placeholder="Rechercher par nom, nom Excel, courriel ou trigramme...">
        <select class="sig-select" id="gaRoleFilter" style="flex:0 1 180px;" aria-label="Filtrer par rôle">
          <option value="">Tous les rôles</option>
          <option value="Gestionnaire">Gestionnaire</option>
          <option value="Agent">Agent</option>
        </select>
        <label style="display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:600;color:#334155;">
          <input type="checkbox" id="gaOnlyActif"> Actifs uniquement
        </label>
        <span id="gaVisibleCount" class="sig-num" style="font-size:12px;font-weight:700;color:#475569;">0 affiché(s)</span>
      </div>

      <div class="sig-table-wrap">
        <table class="sig-table">
          <thead>
            <tr>
              <th>Nom</th>
              <th>Nom Excel / OSCEAN</th>
              <th>Trigramme</th>
              <th>Rôle</th>
              <th>Statut</th>
              <th>Courriel professionnel</th>
              <th>Procédures liées</th>
              <th class="no-print">Actions</th>
            </tr>
          </thead>
          <tbody id="gaTableBody">
            <tr><td colspan="8" style="text-align:center;color:#64748b;padding:20px;">Chargement de l'annuaire...</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <div id="gaModalBackdrop" class="sig-modal-backdrop no-print" role="dialog" aria-modal="true" aria-labelledby="gaModalTitle">
    <div class="sig-modal">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <h2 id="gaModalTitle" style="margin:0;font-size:16px;">Ajouter un agent</h2>
        <button type="button" class="sig-btn sig-btn-sm" id="btnGaCloseModal">{svg_icon("x", 14)} Fermer</button>
      </div>
      <div id="gaModalErr" class="sig-banner" role="alert"></div>
      <form id="gaModalForm" novalidate>
        <div class="sig-grid-2">
          <div class="sig-field">
            <label for="gaInputNom">Nom et prénom *</label>
            <input type="text" id="gaInputNom" required placeholder="Prénom NOM">
          </div>
          <div class="sig-field">
            <label for="gaInputNomExcel">Nom Excel / OSCEAN</label>
            <input type="text" id="gaInputNomExcel" placeholder="NOM Prénom (optionnel)">
          </div>
        </div>
        <div class="sig-grid-2">
          <div class="sig-field">
            <label for="gaInputEmail">Courriel professionnel</label>
            <input type="email" id="gaInputEmail" placeholder="{email_placeholder_echappe}">
          </div>
          <div class="sig-field">
            <label for="gaInputTrigramme">Trigramme</label>
            <input type="text" id="gaInputTrigramme" maxlength="10" placeholder="Auto si vide">
          </div>
        </div>
        <div class="sig-grid-2">
          <div class="sig-field">
            <label for="gaInputRole">Rôle dans le registre *</label>
            <select id="gaInputRole" required>
              <option value="Agent">Agent</option>
              <option value="Gestionnaire">Gestionnaire</option>
            </select>
          </div>
          <div class="sig-field">
            <label for="gaInputActif">Statut de l'agent</label>
            <label style="display:flex;align-items:center;gap:6px;padding-top:7px;font-weight:500;">
              <input type="checkbox" id="gaInputActif" checked> Agent actif (proposé dans les nouvelles saisies)
            </label>
          </div>
        </div>
        <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:12px;">
          <button type="button" class="sig-btn" id="btnGaCancelModal">Annuler</button>
          <button type="submit" class="sig-btn sig-btn-primary" id="btnGaSaveModal">Enregistrer</button>
        </div>
      </form>
    </div>
  </div>

  <div id="gaDeleteBackdrop" class="sig-modal-backdrop no-print" role="dialog" aria-modal="true" aria-labelledby="gaDeleteTitle">
    <div class="sig-modal" style="max-width:460px;">
      <h2 id="gaDeleteTitle" style="margin:0 0 8px;font-size:16px;color:#991b1b;">Confirmer la suppression</h2>
      <p id="gaDeleteMessage" style="margin:0 0 12px;color:#334155;"></p>
      <div id="gaDeleteErr" class="sig-banner" role="alert"></div>
      <div style="display:flex;justify-content:flex-end;gap:8px;">
        <button type="button" class="sig-btn" id="btnGaCancelDelete">Annuler</button>
        <button type="button" class="sig-btn sig-btn-danger" id="btnGaConfirmDelete">Supprimer définitivement</button>
      </div>
    </div>
  </div>"""

    cfg_json = json.dumps(
        {
            "docTitle": "Gestion des agents",
            "rolesDisponibles": CHOIX_ROLE,
            "rolePalette": OPTIONS_ROLE["choiceOptions"],
            "csvPrefix": CSV_PREFIX,
        },
        ensure_ascii=False,
    )

    js_pure = r"""
function canChangeManagerStatus(agents, targetId, nextRole, nextActif) {
  const list = Array.isArray(agents) ? agents : [];
  const activeManagers = list.filter(
    (a) => a && a.Role === "Gestionnaire" && a.Actif !== false
  );
  const target = list.find((a) => a && a.id === targetId);
  if (!target) {
    return { allowed: true, reason: "" };
  }
  const wasActiveManager = target.Role === "Gestionnaire" && target.Actif !== false;
  const staysActiveManager = nextRole === "Gestionnaire" && nextActif !== false;
  if (wasActiveManager && !staysActiveManager && activeManagers.length <= 1) {
    return {
      allowed: false,
      reason: "Action refusée : il doit toujours rester au moins un gestionnaire actif dans le service.",
    };
  }
  return { allowed: true, reason: "" };
}

function suggestTrigramme(nom) {
  const parts = String(nom || "").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "";
  if (parts.length === 1) return parts[0].slice(0, 3).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1].slice(0, 2)).toUpperCase();
}
"""

    js_app = r"""
(function () {
  if (typeof document === "undefined" || typeof grist === "undefined") return;
  const CONFIG = __CFG_JSON__;
  grist.ready({ requiredAccess: "full" });

  const countBadgeEl = document.getElementById("gaCountBadge");
  const sessionBadgeEl = document.getElementById("gaSessionBadge");
  const btnRefreshEl = document.getElementById("btnGaRefresh");
  const btnExportCsvEl = document.getElementById("btnGaExportCsv");
  const btnAddEl = document.getElementById("btnGaAdd");
  const restrictedEl = document.getElementById("gaRestricted");
  const bannerEl = document.getElementById("gaBanner");
  const mainAppEl = document.getElementById("gaMainApp");
  const searchInputEl = document.getElementById("gaSearchInput");
  const roleFilterEl = document.getElementById("gaRoleFilter");
  const onlyActifEl = document.getElementById("gaOnlyActif");
  const visibleCountEl = document.getElementById("gaVisibleCount");
  const tableBodyEl = document.getElementById("gaTableBody");

  const modalBackdropEl = document.getElementById("gaModalBackdrop");
  const modalTitleEl = document.getElementById("gaModalTitle");
  const modalErrEl = document.getElementById("gaModalErr");
  const modalFormEl = document.getElementById("gaModalForm");
  const inputNomEl = document.getElementById("gaInputNom");
  const inputNomExcelEl = document.getElementById("gaInputNomExcel");
  const inputEmailEl = document.getElementById("gaInputEmail");
  const inputTrigrammeEl = document.getElementById("gaInputTrigramme");
  const inputRoleEl = document.getElementById("gaInputRole");
  const inputActifEl = document.getElementById("gaInputActif");
  const btnCloseModalEl = document.getElementById("btnGaCloseModal");
  const btnCancelModalEl = document.getElementById("btnGaCancelModal");
  const btnSaveModalEl = document.getElementById("btnGaSaveModal");

  const deleteBackdropEl = document.getElementById("gaDeleteBackdrop");
  const deleteMessageEl = document.getElementById("gaDeleteMessage");
  const deleteErrEl = document.getElementById("gaDeleteErr");
  const btnCancelDeleteEl = document.getElementById("btnGaCancelDelete");
  const btnConfirmDeleteEl = document.getElementById("btnGaConfirmDelete");

  let sessionCtx = { agents: [], activeAgents: [], agentsById: {}, connectedAgent: null, isManager: false };
  let procCountByAgent = {};
  let editingAgentId = null;
  let deletingAgent = null;
  let reloadTimer = null;

  function isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }

  function getFilteredAgents() {
    const q = normalizeText(searchInputEl.value);
    const roleFilter = roleFilterEl.value;
    const onlyActif = onlyActifEl.checked;
    return sessionCtx.agents.filter((ag) => {
      const role = ag.Role === "Gestionnaire" ? "Gestionnaire" : "Agent";
      if (roleFilter && role !== roleFilter) return false;
      if (onlyActif && ag.Actif === false) return false;
      if (!q) return true;
      return normalizeText([ag.Nom, ag.Nom_Excel, ag.Email, ag.Trigramme, role].join(" ")).includes(q);
    });
  }

  function renderTable() {
    const filtered = getFilteredAgents();
    countBadgeEl.textContent = sessionCtx.agents.length + " agents";
    visibleCountEl.textContent = filtered.length + " / " + sessionCtx.agents.length + " affiché(s)";

    if (!filtered.length) {
      tableBodyEl.innerHTML = '<tr><td colspan="8" style="text-align:center;color:#64748b;padding:20px;">Aucun agent ne correspond aux critères.</td></tr>';
      return;
    }

    const connectedId = sessionCtx.connectedAgent ? sessionCtx.connectedAgent.id : null;
    tableBodyEl.innerHTML = filtered.map((ag) => {
      const isSelf = ag.Est_Connecte === true || ag.id === connectedId;
      const isActif = ag.Actif !== false;
      const role = ag.Role === "Gestionnaire" ? "Gestionnaire" : "Agent";
      const nbProcs = procCountByAgent[ag.id] || 0;
      const guard = canChangeManagerStatus(sessionCtx.agents, ag.id, "Agent", false);
      const canDelete = nbProcs === 0 && !isSelf && guard.allowed;
      const rowCls = isSelf ? "ga-row-self" : (isActif ? "" : "ga-row-inactif");
      const deleteTitle = isSelf
        ? "Impossible de supprimer votre propre fiche."
        : (nbProcs > 0
          ? "Suppression bloquée : " + nbProcs + " procédure(s) liée(s)."
          : (!guard.allowed ? guard.reason : "Supprimer cette fiche agent"));

      return (
        '<tr class="' + rowCls + '">' +
          "<td><strong>" + escapeHtml(ag.Nom || "") + "</strong>" +
            (isSelf ? ' <span class="sig-badge badge-info">Vous</span>' : "") + "</td>" +
          "<td>" + escapeHtml(ag.Nom_Excel || "—") + "</td>" +
          "<td>" + (ag.Trigramme ? '<span class="sig-badge badge-neutral sig-mono">' + escapeHtml(ag.Trigramme) + "</span>" : "—") + "</td>" +
          "<td>" + renderBadge(role, CONFIG.rolePalette) + "</td>" +
          "<td>" + (isActif ? '<span class="sig-badge badge-ok">Actif</span>' : '<span class="sig-badge badge-neutral">Historique</span>') + "</td>" +
          "<td>" + escapeHtml(ag.Email || "—") + "</td>" +
          '<td class="sig-num">' + nbProcs + " procédure(s)</td>" +
          '<td class="no-print"><div style="display:flex;gap:6px;">' +
            '<button type="button" class="sig-btn sig-btn-sm" data-edit-agent="' + ag.id + '">' + svgIcon("edit", 13) + " Modifier</button>" +
            '<button type="button" class="sig-btn sig-btn-sm sig-btn-danger" data-del-agent="' + ag.id + '"' +
              (canDelete ? "" : " disabled") + ' title="' + escapeHtml(deleteTitle) + '">' + svgIcon("trash", 13) + " Supprimer</button>" +
          "</div></td>" +
        "</tr>"
      );
    }).join("");
  }

  function openEditModal(agent) {
    editingAgentId = agent ? agent.id : null;
    modalTitleEl.textContent = agent ? ("Modifier : " + (agent.Nom || "")) : "Ajouter un agent";
    inputNomEl.value = agent ? (agent.Nom || "") : "";
    inputNomExcelEl.value = agent ? (agent.Nom_Excel || "") : "";
    inputEmailEl.value = agent ? (agent.Email || "") : "";
    inputTrigrammeEl.value = agent ? (agent.Trigramme || "") : "";
    inputRoleEl.value = agent && agent.Role === "Gestionnaire" ? "Gestionnaire" : "Agent";
    inputActifEl.checked = agent ? (agent.Actif !== false) : true;
    showBanner(modalErrEl, null);
    modalBackdropEl.classList.add("open");
    inputNomEl.focus();
  }

  function closeEditModal() {
    modalBackdropEl.classList.remove("open");
    editingAgentId = null;
  }

  async function refreshAll() {
    sessionCtx = await loadSessionContext();
    if (!sessionCtx.isManager) {
      sessionBadgeEl.className = "sig-badge badge-warn";
      sessionBadgeEl.innerHTML = svgIcon("alert-triangle", 13) + "<span>Accès restreint</span>";
      mainAppEl.classList.add("hidden");
      btnAddEl.classList.add("hidden");
      btnExportCsvEl.classList.add("hidden");
      restrictedEl.classList.remove("hidden");
      return;
    }

    restrictedEl.classList.add("hidden");
    mainAppEl.classList.remove("hidden");
    btnAddEl.classList.remove("hidden");
    btnExportCsvEl.classList.remove("hidden");
    renderSessionRoleBadge(sessionBadgeEl, sessionCtx);

    const rawProcs = await grist.docApi.fetchTable("Procedures");
    const procs = tableToRows(rawProcs);
    procCountByAgent = {};
    for (const p of procs) {
      if (p.Agent_Enqueteur) {
        procCountByAgent[p.Agent_Enqueteur] = (procCountByAgent[p.Agent_Enqueteur] || 0) + 1;
      }
    }
    renderTable();
  }

  modalFormEl.addEventListener("submit", async (evt) => {
    evt.preventDefault();
    showBanner(modalErrEl, null);

    const nom = inputNomEl.value.trim();
    const nomExcel = inputNomExcelEl.value.trim();
    const email = inputEmailEl.value.trim().toLowerCase();
    const trigramme = (inputTrigrammeEl.value.trim() || suggestTrigramme(nom)).toUpperCase();
    const role = inputRoleEl.value === "Gestionnaire" ? "Gestionnaire" : "Agent";
    const actif = Boolean(inputActifEl.checked);

    if (!nom) {
      showBanner(modalErrEl, "Le nom et prénom est obligatoire.", "err");
      return;
    }
    if (actif && !email) {
      showBanner(modalErrEl, "Le courriel professionnel est requis pour un agent actif.", "err");
      return;
    }
    if (email && !isValidEmail(email)) {
      showBanner(modalErrEl, "Format de courriel invalide.", "err");
      return;
    }
    const duplicate = sessionCtx.agents.find(
      (a) => a.Email && email && a.Email.trim().toLowerCase() === email && a.id !== editingAgentId
    );
    if (duplicate) {
      showBanner(modalErrEl, "Ce courriel existe déjà pour " + duplicate.Nom + ".", "err");
      return;
    }
    if (editingAgentId) {
      const check = canChangeManagerStatus(sessionCtx.agents, editingAgentId, role, actif);
      if (!check.allowed) {
        showBanner(modalErrEl, check.reason, "err");
        return;
      }
    }

    btnSaveModalEl.disabled = true;
    try {
      const fields = {
        Nom: nom,
        Nom_Excel: nomExcel,
        Email: email,
        Trigramme: trigramme,
        Role: role,
        Actif: actif,
      };
      if (editingAgentId) {
        await grist.docApi.applyUserActions([["UpdateRecord", "Referentiel_Agents", editingAgentId, fields]]);
        showBanner(bannerEl, "Fiche agent mise à jour : " + nom + ".", "ok");
      } else {
        await grist.docApi.applyUserActions([["AddRecord", "Referentiel_Agents", null, fields]]);
        showBanner(bannerEl, "Agent ajouté : " + nom + ". Pensez à l'inviter en Éditeur dans le menu Partager de Grist.", "ok");
      }
      closeEditModal();
      await refreshAll();
    } catch (err) {
      showBanner(modalErrEl, formatGristError(err), "err");
    } finally {
      btnSaveModalEl.disabled = false;
    }
  });

  tableBodyEl.addEventListener("click", (evt) => {
    const editBtn = evt.target.closest("[data-edit-agent]");
    if (editBtn) {
      const id = Number(editBtn.getAttribute("data-edit-agent"));
      const ag = sessionCtx.agentsById[id];
      if (ag) openEditModal(ag);
      return;
    }
    const delBtn = evt.target.closest("[data-del-agent]");
    if (delBtn && !delBtn.disabled) {
      const id = Number(delBtn.getAttribute("data-del-agent"));
      const ag = sessionCtx.agentsById[id];
      if (!ag) return;
      deletingAgent = ag;
      deleteMessageEl.textContent = "Confirmer la suppression définitive de « " + ag.Nom + " » ?";
      showBanner(deleteErrEl, null);
      deleteBackdropEl.classList.add("open");
    }
  });

  btnConfirmDeleteEl.addEventListener("click", async () => {
    if (!deletingAgent) return;
    const guard = canChangeManagerStatus(sessionCtx.agents, deletingAgent.id, "Agent", false);
    if (!guard.allowed) {
      showBanner(deleteErrEl, guard.reason, "err");
      return;
    }
    btnConfirmDeleteEl.disabled = true;
    try {
      await grist.docApi.applyUserActions([["RemoveRecord", "Referentiel_Agents", deletingAgent.id]]);
      showBanner(bannerEl, "Fiche supprimée : " + deletingAgent.Nom + ".", "ok");
      deleteBackdropEl.classList.remove("open");
      deletingAgent = null;
      await refreshAll();
    } catch (err) {
      showBanner(deleteErrEl, formatGristError(err), "err");
    } finally {
      btnConfirmDeleteEl.disabled = false;
    }
  });

  btnAddEl.addEventListener("click", () => openEditModal(null));
  btnCloseModalEl.addEventListener("click", closeEditModal);
  btnCancelModalEl.addEventListener("click", closeEditModal);
  btnCancelDeleteEl.addEventListener("click", () => {
    deleteBackdropEl.classList.remove("open");
    deletingAgent = null;
  });
  btnRefreshEl.addEventListener("click", refreshAll);
  searchInputEl.addEventListener("input", renderTable);
  roleFilterEl.addEventListener("change", renderTable);
  onlyActifEl.addEventListener("change", renderTable);
  btnExportCsvEl.addEventListener("click", () => {
    const filtered = getFilteredAgents();
    const headers = ["Nom", "Nom_Excel", "Trigramme", "Role", "Actif", "Email", "Procedures_liees"];
    const rows = filtered.map((ag) => [
      ag.Nom || "",
      ag.Nom_Excel || "",
      ag.Trigramme || "",
      ag.Role || "Agent",
      ag.Actif === false ? "Non" : "Oui",
      ag.Email || "",
      procCountByAgent[ag.id] || 0,
    ]);
    const today = new Date().toISOString().slice(0, 10);
    downloadCsv(CONFIG.csvPrefix + "_agents_" + today + ".csv", headers, rows);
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
        "_html": envelopper_document_html("Gestion des agents", body_html, extra_css=GESTION_AGENTS_CSS),
        "_js": COMMON_JS_HELPERS + "\n" + js_pure + "\n" + js_app,
    }
