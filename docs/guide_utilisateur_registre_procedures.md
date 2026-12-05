# Guide d'utilisation du registre des procédures judiciaires

Ce guide présente l'utilisation quotidienne du classeur Grist « Registre des procédures » pour les agents enquêteurs et les gestionnaires du service.

## Prise en main et rôles

L'accès s'effectue directement depuis le navigateur web, sans manipulation des tables brutes. Quatre pages composent l'interface :

- **📋 Registre des procédures** : consultation, recherche, création et mise à jour des fiches et des événements de suivi.
- **📊 Synthèse et pilotage** : indicateurs d'activité, graphiques et bilan par agent (réservée aux gestionnaires).
- **👥 Gestion des agents** : administration de l'annuaire et des rôles métier (réservée aux gestionnaires).
- **❓ Aide et légende** : rappel des statuts, orientations parquet, niveaux de contrôle qualité et raccourcis clavier.

Les agents créent et mettent à jour les procédures du service mais ne peuvent pas les supprimer définitivement. Seuls les gestionnaires disposent de la suppression définitive et des vues de pilotage et d'administration.

## Saisie et suivi des procédures

### Créer une nouvelle procédure

Cliquez sur **Nouvelle procédure** (ou appuyez sur la touche `N` hors champ de saisie). Le tiroir s'ouvre en mode saisie express avec deux niveaux : les champs essentiels de retour de terrain sont immédiatement accessibles, le numéro `<SERVICE_CODE>-AAAA-PJ-NNNN` suivant est pré-calculé et un double contrôle empêche toute collision de numéro lors de l'enregistrement.

La zone **Coller un texte OSCEAN** permet d'extraire automatiquement un numéro OSCEAN, une date, des codes NATINF et une commune sans écraser les champs déjà renseignés. Les huit codes NATINF les plus utilisés dans le service (hors code sentinelle `99999`) sont proposés en un clic sous forme de puces.

### Créer un complément d'enquête

Depuis une fiche existante, cliquez sur **+ Complément d'enquête**. Le nouveau dossier est automatiquement rattaché à la procédure mère racine, son numéro est incrémenté sous la forme `...-Complément-N` et les informations communes (mis en cause, commune, juridiction, codes NATINF, numéro parquet) sont reprises.

### Suivi du cycle de vie et journal des événements

Les boutons d'actions rapides dans le tiroir pré-remplissent le statut et la date du jour (clôture, transmission au parquet, suite connue) sans enregistrer automatiquement, afin de laisser le contrôle final à l'utilisateur avant de cliquer sur **Enregistrer** (`Ctrl+Entrée`). Le bloc chronologique en bas du tiroir permet d'enregistrer des événements datés (retours parquet, réunions, audiences).

## Contrôle qualité gradué et exports

Chaque fiche est évaluée automatiquement selon quatre niveaux :

- **Critique** : doublon de numéro de procédure, préfixe ne correspondant pas au code service configuré, date de clôture antérieure à la date d'ouverture, ou code NATINF absent du référentiel.
- **À compléter** : numéro OSCEAN manquant hors procédure en cours d'enquête, ou numéro parquet manquant au-delà du délai de grâce paramétré après transmission (hors dessaisissement et compléments héritant du parent).
- **Informatif** : numéro OSCEAN à renseigner sur une procédure en cours d'enquête, ou code sentinelle `99999`.
- **OK** : aucun point de contrôle en attente.

Les boutons **Export CSV** et **Export Parquet** génèrent un fichier CSV encodé en UTF-8 avec BOM et séparateur `;`, directement ouvrable dans LibreOffice Calc ou Excel sur le périmètre filtré à l'écran.

## Administration des agents (gestionnaires)

Dans la page **👥 Gestion des agents**, les gestionnaires peuvent ajouter un nouvel arrivant, modifier un trigramme ou promouvoir un agent au rôle **Gestionnaire**. Un garde-fou empêche de rétrograder, désactiver ou supprimer le dernier gestionnaire actif du service. Chaque nouvel agent actif doit également être invité dans le menu *Partager* de Grist avec le rôle **Éditeur**.
