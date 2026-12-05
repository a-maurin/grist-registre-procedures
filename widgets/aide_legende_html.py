# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML en lecture seule « ❓ Aide et légende »."""

import html

from config import SERVICE_CODE, SERVICE_NOM
from configurer_colonnes import (
    CHOIX_NIVEAU_ALERTE,
    DELAI_GRACE_PARQUET_JOURS,
    OPTIONS_NIVEAU_ALERTE,
)
from widgets.commun import (
    CHOIX_ORIENTATION,
    CHOIX_STATUT,
    OPTIONS_ORIENTATION,
    OPTIONS_STATUT,
    envelopper_document_html,
    svg_icon,
)

AIDE_CSS = """
.aide-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 10px;
}
.aide-item {
  background: var(--sig-surface-2);
  border: 1px solid var(--sig-border);
  border-radius: 8px;
  padding: 10px 12px;
}
.aide-item p {
  margin: 6px 0 0;
  font-size: 12px;
  color: #475569;
}
.aide-code {
  display: inline-block;
  padding: 1px 6px;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  font-family: var(--sig-mono);
  font-size: 11.5px;
}
.aide-footer {
  margin-top: 8px;
  text-align: center;
  font-size: 11.5px;
  color: #64748b;
}
"""

DESCRIPTIONS_STATUTS = {
    "En cours d'enquête": "Investigations ou rédaction en cours au sein du service.",
    "À présenter / À transmettre": "Procédure finalisée ou proche du terme, prévue pour réunion de traitement ou envoi prochain.",
    "Clôturée": "Date de clôture renseignée sans transmission au parquet enregistrée à ce stade.",
    "Transmise parquet": "Procédure transmise au parquet (date ou mention de transmission renseignée), en attente d'orientation.",
    "Suite connue": "Une orientation parquet ou décision judiciaire est connue et renseignée.",
    "Dessaisie / Transférée": "Dossier transmis à un autre service enquêteur (gendarmerie, autre entité).",
}


def _descriptions_niveaux_alerte(service_code):
    return {
        "Critique": f"Anomalie bloquante à corriger : doublon de n° de procédure, préfixe hors {service_code}, date de clôture antérieure à l'ouverture ou code NATINF inexistant.",
        "À compléter": f"Information attendue : n° OSCEAN manquant hors dossier en cours, ou n° parquet manquant plus de {DELAI_GRACE_PARQUET_JOURS} jours après transmission (hors dessaisissement et compléments héritant du parent).",
        "Informatif": "Signalement sans urgence : n° OSCEAN à renseigner sur un dossier en cours d'enquête, ou code sentinelle historique 99999.",
        "OK": "Aucun point de contrôle en attente sur la fiche.",
    }


def _rendre_pastille(libelle, options_dict):
    opt = options_dict.get(libelle, {})
    bg = html.escape(opt.get("fillColor", "#f1f5f9"))
    fg = html.escape(opt.get("textColor", "#334155"))
    return f'<span class="sig-badge" style="background:{bg};color:{fg};">{html.escape(libelle)}</span>'


def generer_widget_aide_legende():
    """Retourne {_html, _js} pour la page en lecture seule d'aide et légende."""
    service_echappe = html.escape(SERVICE_NOM)
    code_echappe = html.escape(SERVICE_CODE)
    descriptions_alertes = _descriptions_niveaux_alerte(SERVICE_CODE)

    cartes_statuts = "\n".join(
        f"""        <div class="aide-item">
          {_rendre_pastille(st, OPTIONS_STATUT["choiceOptions"])}
          <p>{html.escape(DESCRIPTIONS_STATUTS.get(st, ""))}</p>
        </div>"""
        for st in CHOIX_STATUT
    )

    pastilles_orientations = " ".join(
        _rendre_pastille(ori, OPTIONS_ORIENTATION["choiceOptions"])
        for ori in CHOIX_ORIENTATION
    )

    cartes_alertes = "\n".join(
        f"""        <div class="aide-item">
          {_rendre_pastille(niv, OPTIONS_NIVEAU_ALERTE["choiceOptions"])}
          <p>{html.escape(descriptions_alertes.get(niv, ""))}</p>
        </div>"""
        for niv in CHOIX_NIVEAU_ALERTE
    )

    body_html = f"""  <div class="sig-wrap">
    <div class="sig-header">
      <div class="sig-title-row">
        <span class="sig-title-icon">{svg_icon("help", 18)}</span>
        <div>
          <h1 class="sig-title">Aide et légende</h1>
          <p class="sig-subtitle">Mode d'emploi du registre des procédures judiciaires ({service_echappe}).</p>
        </div>
      </div>
      <span class="sig-badge badge-info">{svg_icon("info", 13)} Lecture seule</span>
    </div>

    <div class="sig-card">
      <h2>{svg_icon("filter", 15)} 1. Signification des statuts</h2>
      <div class="aide-grid">
{cartes_statuts}
      </div>
    </div>

    <div class="sig-card">
      <h2>{svg_icon("scale", 15)} 2. Orientations parquet et suites judiciaires</h2>
      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
        {pastilles_orientations}
      </div>
      <p style="margin:0;color:#475569;">Le champ <strong>Détails de l'orientation</strong> conserve les précisions complémentaires (stage, montant, juridiction ou mention issue d'un ancien suivi).</p>
    </div>

    <div class="sig-grid-2">
      <div class="sig-card">
        <h2>{svg_icon("link", 15)} 3. Numérotation et compléments d'enquête</h2>
        <p style="margin:0 0 8px;color:#334155;">Utilisez le format <span class="aide-code">{code_echappe}-AAAA-PJ-NNNN</span> pour les nouvelles procédures (les anciens numéros <span class="aide-code">OF...</span>, <span class="aide-code">AF...</span> et <span class="aide-code">ON...</span> restent conservés pour l'historique).</p>
        <p style="margin:0;color:#334155;">Pour un complément d'enquête (<span class="aide-code">...-Complément-1</span>), cochez <strong>Complément d'enquête</strong> et sélectionnez la <strong>Procédure parente</strong>. Les pastilles de lien permettent d'ouvrir directement la procédure mère depuis le tableau ou le tiroir.</p>
      </div>

      <div class="sig-card">
        <h2>{svg_icon("clipboard", 15)} 4. Confort de navigation et journal de suivi</h2>
        <p style="margin:0 0 8px;color:#334155;">Le bouton <strong>Mes dossiers</strong> filtre vos procédures en un clic et le basculeur <strong>Confortable / Compact</strong> mémorise votre densité d'affichage.</p>
        <p style="margin:0;color:#334155;">Séparez plusieurs codes NATINF par un tiret bas sans espace (exemple : <span class="aide-code">10415_10417</span>). Le bloc 4 du tiroir enregistre les retours parquet datés dans la frise chronologique.</p>
      </div>
    </div>

    <div class="sig-card">
      <h2>{svg_icon("zap", 15)} 5. Saisie express, compléments et raccourcis</h2>
      <div class="aide-grid">
        <div class="aide-item">
          <strong>Saisie express en 2 niveaux</strong>
          <p>À la création, seuls les champs de retour de terrain sont ouverts, avec le prochain n° <span class="aide-code">{code_echappe}-AAAA-PJ-NNNN</span> libre, votre nom et la date du jour pré-remplis. Un double contrôle anti-collision vérifie l'unicité au clic sur <strong>Enregistrer</strong>.</p>
        </div>
        <div class="aide-item">
          <strong>Complément en 1 clic et actions rapides</strong>
          <p>Le bouton <strong>+ Complément d'enquête</strong> rattache toujours le nouveau dossier à la procédure mère racine et incrémente <span class="aide-code">-Complément-N</span>. Les actions rapides pré-remplissent statut et date du jour sans enregistrer automatiquement.</p>
        </div>
        <div class="aide-item">
          <strong>Collage OSCEAN et NATINF fréquents</strong>
          <p>La zone <strong>Coller un texte OSCEAN</strong> détecte n° OSCEAN, date, codes NATINF et commune sans écraser vos champs déjà saisis. Les 8 codes NATINF les plus fréquents (hors <span class="aide-code">99999</span>) sont proposés en un clic.</p>
        </div>
        <div class="aide-item">
          <strong>Raccourcis clavier</strong>
          <p><span class="aide-code">/</span> recherche rapide · <span class="aide-code">N</span> nouvelle procédure (hors saisie) · <span class="aide-code">Ctrl+Entrée</span> enregistrer la fiche · <span class="aide-code">Échap</span> fermer la liste d'autocomplétion ou le tiroir.</p>
        </div>
      </div>
    </div>

    <div class="sig-card">
      <h2>{svg_icon("alert-circle", 15)} 6. Niveaux de contrôle qualité</h2>
      <div class="aide-grid">
{cartes_alertes}
      </div>
    </div>

    <div class="sig-card">
      <h2>{svg_icon("shield", 15)} 7. Export Parquet et droits d'accès</h2>
      <p style="margin:0 0 8px;color:#334155;">Le bouton <strong>Export Parquet</strong> génère un fichier CSV (UTF-8 avec BOM, séparateur <span class="aide-code">;</span>) directement ouvrable dans Excel ou LibreOffice sur les dossiers filtrés.</p>
      <p style="margin:0;color:#334155;">Les <strong>Agents</strong> peuvent consulter, créer et modifier les fiches du service. La suppression définitive, la vue <strong>Synthèse et pilotage</strong> et l'administration de l'annuaire sont réservées aux <strong>Gestionnaires</strong>.</p>
    </div>

    <footer class="aide-footer">Registre des procédures — Aguirre MAURIN — Licence GNU GPL v3</footer>
  </div>"""

    return {
        "_html": envelopper_document_html("Aide et légende", body_html, extra_css=AIDE_CSS),
        "_js": 'if (typeof grist !== "undefined") { grist.ready({ requiredAccess: "read table" }); }',
    }
