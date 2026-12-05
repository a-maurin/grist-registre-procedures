# Registre des procédures judiciaires pour Grist

Solution complète de suivi des procédures judiciaires déployée sur [Grist](https://www.getgrist.com/) et compatible avec La Suite numérique, dotée de quatre interfaces web autonomes sans manipulation directe des tables brutes.

## Besoin métier et périmètre

Les agents d'un service instruisent des procédures judiciaires suivies depuis leur ouverture jusqu'aux suites données par le parquet et aux décisions d'audience. Ce classeur centralise le registre des procédures, les compléments d'enquête, les qualifications NATINF, la localisation communale, le journal chronologique des retours parquet et les indicateurs de pilotage.

Le périmètre de ce document couvre exclusivement les procédures judiciaires (les procédures administratives restent hors périmètre). L'outil s'adapte à tout service et à tout département (métropole et outre-mer) grâce à une configuration centralisée : code de numérotation du service, tribunal par défaut, départements couverts pour le chargement automatique des communes via `geo.api.gouv.fr`, annuaire initial et jeu de démonstration optionnel.

## Architecture technique

### Les sept tables du modèle

Le classeur Grist repose sur sept tables créées automatiquement par script :

- `Referentiel_Agents` : annuaire des agents du service (`Nom`, `Nom_Excel`, `Email`, `Trigramme`, `Role` avec choix `Agent` ou `Gestionnaire`, `Actif` pour distinguer les agents actifs des anciens agents conservés pour l'historique, et `Est_Connecte`).
- `Referentiel_NATINF` : nomenclature des infractions (`Code_NATINF`, `Nature`, `Qualification`, `Texte_Infraction`, `Texte_Reprimant`, `Code_NATAFF`, `Libelle_NATAFF`, `Version`), peuplée depuis [referentiels/natinf.json](referentiels/natinf.json).
- `Referentiel_Themes` : thématiques du plan de contrôle (`Theme`, `Domaine`, `Plan_Controle`, `Actif`), peuplées depuis [referentiels/themes.json](referentiels/themes.json).
- `Referentiel_Communes` : référentiel communal (`Commune`, `Code_INSEE`, `Departement`, `Longitude`, `Latitude`), peuplé automatiquement pour les départements configurés via l'API Géo de l'État (`geo.api.gouv.fr`).
- `Procedures` : registre principal contenant les clés de rapprochement (`Id_Source_Excel`, `Num_Dossier_OSCEAN`, `Num_Procedure`), les liens hiérarchiques (`Est_Complement`, `Procedure_Parente`, `Procedures_Jointes`), les références parquet (`Num_Parquet`, `Num_Parquet_Complementaire`, `Tribunal`), les acteurs et la localisation, les codes NATINF avec calcul automatique (`Nb_NATINF`, `Libelles_NATINF`), les dates avec calcul d'année et de délai (`Annee_Ouverture`, `Delai_Investigation_Jours`), le statut, l'orientation parquet, l'audience et le contrôle qualité gradué (`Anomalies_Detectees`, `Niveau_Alerte` avec niveaux `Critique`, `À compléter`, `Informatif`, `OK` et délai de grâce parquet paramétrable).
- `Evenements_Suivi` : journal chronologique optionnel relié à `Procedures` (`Date_Evenement`, `Type_Evenement`, `Auteur`, `Commentaire`).
- `Acces_Gestionnaires` : table témoin réservée aux gestionnaires pour cloisonner les vues réservées aux gestionnaires (« Synthèse et pilotage » et « Gestion des agents ») et détecter le rôle en interface.

### Les quatre vues HTML autonomes

Les grilles brutes sont masquées du menu latéral. Les utilisateurs travaillent uniquement dans quatre widgets HTML, CSS et JavaScript autonomes sans dépendance externe autre que `grist-plugin-api.js` et `custom-widget-builder` :

- [widgets/registre_html.py](widgets/registre_html.py) (« 📋 Registre des procédures ») : tableau hiérarchisé avec densité commutable (`Confortable` / `Compact` mémorisée en `localStorage`), cartes indicateurs regroupées par avancement, suites et qualité (`Niveau_Alerte`), recherche rapide sans accents (`/`), filtre « Mes dossiers », filtres combinés avec compteur et réinitialisation, liens directs procédure mère et complément, ancrage de défilement après édition, tiroir latéral à saisie express en 2 niveaux (`N`), numérotation assistée paramétrable (`<SERVICE_CODE>-AAAA-PJ-NNNN`) avec double contrôle anti-collision à l'enregistrement, création de complément en 1 clic rattachée à la mère racine (`+ Complément d'enquête`), actions rapides de cycle de vie non destructives, autocomplétion clavier sans accents (communes et NATINF), 8 puces NATINF fréquents hors `99999`, collage rapide OSCEAN, frise chronologique `Evenements_Suivi`, raccourcis clavier (`/`, `N`, `Ctrl+Entrée`, `Échap`), suppression réservée aux gestionnaires et exports CSV UTF-8 avec BOM et séparateur `;` (complet et « Export Parquet »).
- [widgets/synthese_html.py](widgets/synthese_html.py) (« 📊 Synthèse et pilotage ») : vue réservée aux gestionnaires présentant les indicateurs filtrables par année, agent et thématique, le délai moyen d'investigation, les graphiques SVG avec pourcentages et infobulles, le bilan par agent, l'export CSV et l'impression A4.
- [widgets/gestion_agents_html.py](widgets/gestion_agents_html.py) (« 👥 Gestion des agents ») : administration de `Referentiel_Agents` réservée aux gestionnaires, avec pastille de rôle explicite et garde-fou empêchant de rétrograder, désactiver ou supprimer le dernier gestionnaire actif.
- [widgets/aide_legende_html.py](widgets/aide_legende_html.py) (« ❓ Aide et légende ») : page en lecture seule présentant les pastilles de statut et d'orientation, les 4 niveaux de contrôle qualité, la saisie express, les actions rapides, le collage OSCEAN et les raccourcis clavier.

Le guide détaillé d'utilisation figure dans [docs/guide_utilisateur_registre_procedures.md](docs/guide_utilisateur_registre_procedures.md).

## Modèle de sécurité et droits d'accès

Les règles ACL s'appuient sur l'attribut utilisateur `user.Agent` lié à `Referentiel_Agents.Email` et sur `Referentiel_Agents.Role`, sans aucune adresse électronique figée dans les formules :

- **Propriétaire** (`user.Access == OWNER`) : pleins pouvoirs (`+R+U+C+D`) sur toutes les tables (y compris s'il ne figure pas dans `Referentiel_Agents`) et seul habilité à modifier la structure du classeur (`-S` bloqué pour tout autre utilisateur).
- **Gestionnaire** (`user.Access == EDITOR`, fiche active avec `Referentiel_Agents.Role == "Gestionnaire"`) : pleins pouvoirs (`+R+U+C+D`) sur l'ensemble des tables, y compris la suppression définitive dans `Procedures` et `Evenements_Suivi`, la mise à jour des référentiels et l'accès à `📊 Synthèse et pilotage` et `👥 Gestion des agents`.
- **Agent** (`user.Access == EDITOR`, fiche active dans `Referentiel_Agents`) : consultation, création et modification (`+R+U+C-D`) des procédures et des événements de suivi du service, consultation en lecture seule des référentiels, sans suppression définitive ni accès à `Acces_Gestionnaires`.
- **Tiers, anonyme, compte inactif ou absent de `Referentiel_Agents`** : accès totalement bloqué (`-R-U-C-D`).

Avant toute application de règles, [configurer_droits.py](configurer_droits.py) enregistre une sauvegarde JSON horodatée dans `sauvegardes_acl/` (dossier exclu de Git). Pour restaurer une sauvegarde :

```bash
python3 configurer_droits.py --restaurer sauvegardes_acl/acl_AAAAMMJJ_HHMMSS.json
```

## Installation et déploiement clé en main

L'installation de Python et l'exécution du script de déploiement ne concernent **que la personne qui initialise le classeur une première fois**. Une fois le document créé dans Grist, aucun agent ni gestionnaire n'a besoin d'installer Python ou d'utiliser GitHub : tout le monde accède au registre directement depuis son navigateur web.

<details>
<summary>Parcours rapide (si vous utilisez déjà Git et Python)</summary>

```bash
git clone https://github.com/a-maurin/grist-registre-procedures.git
cd grist-registre-procedures
python3 -m pip install --user -r requirements.txt
cp config_local.example.py config_local.py
# Renseignez GRIST_API_URL, GRIST_API_KEY, DOC_ID et vos paramètres de service dans config_local.py
python3 deployer_registre.py
```

Les variables `GRIST_API_URL` et `GRIST_API_KEY` peuvent aussi être fournies via un fichier `.env` ou des variables d'environnement. Si vous laissez `DOC_ID` sur son marqueur par défaut, renseignez `ORG_ID`, `WORKSPACE_NAME` et `DOC_NAME` pour que le script crée le document automatiquement. Options disponibles : `--skip-acl`, `--sans-communes` (mode hors ligne sans appel à `geo.api.gouv.fr`), `--sans-demo`.

</details>

### Prérequis

Sur votre instance Grist (ou La Suite numérique), la personne qui déploie doit disposer du rôle `Propriétaire` sur le document cible et générer sa clé API personnelle. L'instance Grist doit autoriser les widgets personnalisés (`custom-widget-builder`).

Sur le poste utilisé pour le déploiement initial, Python 3.10 ou supérieur suffit (aucun droit administrateur n'est indispensable sous Windows).

### Déploiement pas à pas sur un document Grist vierge

#### Étape 1 : télécharger les fichiers du projet (sans utiliser Git)

Sur cette page GitHub, cliquez en haut à droite sur le bouton vert `<> Code`, puis sélectionnez `Download ZIP`. Enregistrez l'archive sur votre ordinateur.

Faites un clic droit sur le fichier ZIP téléchargé puis choisissez **Extraire tout...** (sous Windows) vers un dossier simple, par exemple `C:\grist-registre-procedures`. Ouvrez ensuite le dossier extrait et vérifiez que vous voyez bien le fichier `deployer_registre.py` directement à l'intérieur : GitHub crée parfois un dossier imbriqué `grist-registre-procedures-main\grist-registre-procedures-main\`, et c'est dans le dossier contenant `deployer_registre.py` que vous travaillerez.

#### Étape 2 : installer Python (poste de déploiement uniquement)

Téléchargez Python 3.10 ou supérieur depuis [python.org/downloads](https://www.python.org/downloads/) puis lancez l'installeur.

Sur le tout premier écran de l'assistant Windows, **cochez la case `Add python.exe to PATH`** en bas de la fenêtre. Si votre poste professionnel est verrouillé sans droits administrateur, **décochez la case `Use admin privileges when installing py.exe`**, puis cliquez sur `Install Now`.

#### Étape 3 : créer un document Grist vierge et relever trois informations

Connectez-vous à votre instance Grist, cliquez sur *Ajouter nouveau* puis sur *Créer un document vide*, et donnez-lui un nom (par exemple « Registre des procédures »). Vous en êtes automatiquement `Propriétaire`.

Relevez les deux premières informations dans la barre d'adresse de votre navigateur en suivant cet exemple :

```text
https://grist.numerique.gouv.fr/o/mon-service/AbCdEf123456/Registre-des-procedures
\_____________________________/               \__________/
     Adresse de l'instance                       DOC_ID
  (ajoutez /api à la fin)
```

Dans cet exemple fictif, `GRIST_API_URL` vaut `"https://grist.numerique.gouv.fr/api"` (toujours avec `/api` à la fin) et `DOC_ID` vaut `"AbCdEf123456"`. L'identifiant `DOC_ID` figure aussi dans le menu *Paramètres du document* de Grist.

Récupérez ensuite votre clé API personnelle (`GRIST_API_KEY`) : cliquez sur votre icône de profil en haut à droite de Grist, ouvrez *Paramètres du profil*, descendez jusqu'à la section *Clé API*, cliquez sur *Créer* si aucune clé n'existe encore, puis copiez la suite de caractères affichée.

#### Étape 4 : préparer le fichier `config_local.py`

Dans le dossier qui contient `deployer_registre.py`, faites une copie du fichier [config_local.example.py](config_local.example.py) et renommez cette copie exactement en `config_local.py`.

Attention au piège fréquent sous Windows : si les extensions de fichiers sont masquées, le Bloc-notes ou l'Explorateur peuvent créer un fichier nommé `config_local.py.txt` sans afficher le `.txt`. Dans l'Explorateur Windows, ouvrez *Affichage* → *Afficher* → cochez *Extensions de noms de fichiers* (ou *Affichage* → *Extensions de noms de fichiers* sous Windows 10) pour vous assurer que le nom se termine bien par `.py`.

Ouvrez `config_local.py` avec le Bloc-notes (clic droit → *Ouvrir avec* → *Bloc-notes*) et adaptez les valeurs entre guillemets :

1. **Connexion et document cible** : renseignez `GRIST_API_URL`, `GRIST_API_KEY` et `DOC_ID` avec les trois valeurs relevées à l'étape 3 (vous pouvez aussi copier l'adresse complète du classeur dans `DOC_URL`).
2. **Identité du service et territoire** : adaptez `SERVICE_NOM`, `SERVICE_CODE` (préfixe de numérotation, par exemple `"SD01"`), `CSV_PREFIX`, `TRIBUNAL_DEFAUT` et `DEPARTEMENTS` (liste de chaînes, par exemple `["01"]` ou `["2A", "2B"]` ou `["971"]`).
3. **Équipe initiale et données de démonstration** : remplacez les fiches fictives de `AGENTS_INITIAUX` par les membres de votre équipe, renseignez `EMAILS_PROPRIETAIRES` et `EMAILS_GESTIONNAIRES`, puis passez `INSERER_DONNEES_DEMO` à `False` si vous souhaitez démarrer sur un registre entièrement vierge.

Enregistrez le fichier en encodage UTF-8. Ne partagez jamais et ne transmettez jamais votre fichier `config_local.py` : il contient votre clé API personnelle et reste ignoré par Git.

#### Étape 5 : installer la dépendance requise et lancer le déploiement

Ouvrez une fenêtre de commandes directement dans le dossier contenant `deployer_registre.py`. Sous Windows, cliquez dans la barre d'adresse tout en haut de l'Explorateur de fichiers, tapez `cmd` puis appuyez sur `Entrée`. Sous macOS ou Linux, ouvrez le Terminal et placez-vous dans le dossier avec `cd <chemin_du_dossier>`.

Installez d'abord la dépendance Python nécessaire (`requests`) :

```bash
python -m pip install --user -r requirements.txt
```

Sur Debian ou Ubuntu récents (Python 3.12+, erreur `externally-managed-environment`), créez et activez un environnement virtuel isolé avant l'installation :

```bash
python3 -m venv ~/.venvs/grist-registre
source ~/.venvs/grist-registre/bin/activate
python -m pip install -r requirements.txt
```

Lancez ensuite le script de déploiement :

```bash
python deployer_registre.py
```

Utilisez `py deployer_registre.py` (Windows) ou `python3 deployer_registre.py` (macOS ou Linux) selon la commande qui a fonctionné juste avant. Les six étapes `[1/6]` à `[6/6]` défilent jusqu'au message `Déploiement terminé avec succès sur le document ...`.

En cas de coupure réseau ou de blocage proxy vers `geo.api.gouv.fr`, l'installation des tables, des référentiels NATINF et thématiques, des vues et des droits continue sans bloquer. Vous pourrez relancer le chargement des communes plus tard avec `python3 peupler_referentiels.py` (ou lancer `python3 deployer_registre.py --sans-communes`).

#### Étape 6 : partager le document dans Grist

Actualisez l'onglet de votre document dans Grist : les quatre pages apparaissent dans le menu de gauche. Partagez enfin le document avec les membres de votre équipe en leur attribuant le rôle `Éditeur` (en réservant le rôle Grist `Propriétaire` aux seuls administrateurs du schéma). Les droits de gestionnaire sont ensuite pilotés directement dans Grist via la page « 👥 Gestion des agents ».

### Redéploiement des widgets HTML

Après toute modification d'un module dans `widgets/`, redéployez uniquement les quatre vues et le masquage des grilles brutes sans toucher aux données ni aux droits :

```bash
python3 configurer_vues.py
```

## Tests automatisés hors ligne

La suite de tests unitaires s'exécute entièrement hors ligne à partir de la configuration exemple (sans aucun appel réseau réel) :

```bash
GRIST_USE_EXAMPLE_CONFIG=1 python3 -m pytest tests/ -m "not integration" -v
```

Elle couvre le schéma Grist, l'évaluation des formules paramétrées et des règles ACL, l'API Géo mockée, le déploiement idempotent sur deux exécutions consécutives contre un serveur Grist simulé, les quatre widgets HTML/JS (y compris exécution dans Chrome headless lorsqu'il est installé sur le poste) ainsi que la conformité de licence et l'absence de toute mention locale.

## Auteur et licence

Auteur initial : **Aguirre MAURIN** (`aguirre.maurin@ofb.gouv.fr`) — 2026.

Ce projet est distribué sous licence **GNU General Public License v3.0 ou ultérieure (`GPL-3.0-or-later`)**, assortie d'une **clause additionnelle explicite au titre de la section 7(b)** imposant la préservation des mentions raisonnables de droit d'auteur et d'attribution dans le code source, la documentation et le pied de page de l'interface « Aide et légende ».

Consultez [LICENSE](LICENSE) pour le texte intégral non modifié de la GNU GPL v3 et [NOTICE](NOTICE) pour les mentions d'attribution et la formulation complète de la clause additionnelle section 7(b).
