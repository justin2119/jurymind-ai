# JuryMind AI

JuryMind AI est une plateforme d'évaluation de jury en temps réel. Elle transcrit l'audio en direct des sessions de jury, produit des synthèses générées par IA et fournit à chaque membre du jury une grille de notation structurée pour l'évaluation des candidats. Le système est conçu pour fonctionner sur un réseau local et continuer à fonctionner en cas de perte de connexion, en synchronisant l'état une fois les appareils reconnectés.

## Table des matières

- [Vue d'ensemble de l'architecture](#vue-densemble-de-larchitecture)
- [Fonctionnalités principales](#fonctionnalités-principales)
- [Stack technique](#stack-technique)
- [Structure du projet](#structure-du-projet)
- [Démarrage](#démarrage)
- [Configuration](#configuration)
- [Synchronisation réseau local hors ligne](#synchronisation-réseau-local-hors-ligne)
- [Tests](#tests)
- [Feuille de route](#feuille-de-route)
- [Contribuer](#contribuer)
- [Licence](#licence)

## Vue d'ensemble de l'architecture

JuryMind AI se compose de trois applications qui collaborent et d'une couche de données partagée.

| Composant | Technologie | Rôle |
|---|---|---|
| Service backend | Python, FastAPI, WebSockets | Orchestration des sessions, ingestion audio, reconnaissance vocale (STT) et diffusion en continu des réponses LLM, persistance des notes, points de terminaison de synchronisation |
| Tableau de bord desktop | Electron, React 19, TypeScript, pnpm | Interface de contrôle du président du jury : configuration de la session, transcription en direct, synthèses IA, vue d'ensemble des candidats, rapports finaux |
| Client mobile | Flutter, Riverpod | Interface de notation des membres du jury : fiches candidats, grille de notation, envoi et file d'attente hors ligne |
| Couche de données | SQLite (local), Supabase (synchronisation et sauvegarde dans le cloud) | Stockage durable des sessions, transcriptions, synthèses et notes |

### Flux de données général

1. Le président du jury démarre une session depuis le tableau de bord desktop. Le backend ouvre un canal WebSocket pour cette session.
2. L'audio du microphone est transmis du client desktop au backend par courts segments.
3. Le backend transmet l'audio au moteur STT configuré et renvoie les segments de transcription partiels et finaux via le WebSocket.
4. Les segments de transcription finaux sont ajoutés à la session et transmis au LLM par fenêtres glissantes. La réponse du LLM est renvoyée en continu au tableau de bord sous forme de synthèse en direct.
5. Les membres du jury se connectent depuis l'application Flutter via le réseau local (ou par le relais cloud lorsqu'il est disponible) et soumettent leurs notes pour la liste de candidats de la session.
6. Les notes sont d'abord enregistrées localement, puis réconciliées avec le backend et Supabase dès que la connexion est disponible.
7. Le tableau de bord desktop agrège les notes dans une vue classée et exporte le rapport de session.

### Backend (FastAPI)

- Points de terminaison REST pour les sessions, les candidats, les grilles de notation et les rapports.
- Points de terminaison WebSocket pour les événements de transcription en direct, les jetons de synthèse LLM en direct et les mises à jour de présence et de signal de vie.
- Fournisseurs STT et LLM interchangeables derrière une interface commune, pouvant être remplacés par configuration.
- Des tâches en arrière-plan gèrent le découpage des transcriptions, la planification des synthèses et la réconciliation de la synchronisation.
- Les modèles Pydantic valident toutes les données entrantes.

### Tableau de bord desktop (Electron et React 19)

- Développé avec React 19 et TypeScript, et packagé sous forme d'application Electron.
- Géré avec les espaces de travail pnpm.
- Vues en temps réel alimentées par des abonnements WebSocket : transcription en direct, synthèse IA glissante et progression des notes par candidat.
- Pont IPC local pour la capture du microphone et l'accès sécurisé aux identifiants stockés.

### Client mobile (Flutter et Riverpod)

- Application Flutter destinée aux membres du jury, ciblant Android et iOS.
- Gestion d'état avec les fournisseurs Riverpod, comprenant des fournisseurs distincts pour l'état de la session, les données des candidats et la file d'attente hors ligne.
- Interface de grille de notation avec des règles de validation définies par le modèle de session.
- Persistance hors ligne en priorité, avec un magasin SQLite local et une file d'envoi qui renvoie automatiquement les soumissions.

## Fonctionnalités principales

### Transcription audio en direct et synthèse par IA

- Reconnaissance vocale continue avec segments de transcription partiels et finaux.
- Segments de transcription attribués à chaque intervenant lorsque le fournisseur STT prend en charge la diarisation.
- Synthèses glissantes des délibérations, mises à jour à mesure que de nouveaux segments finaux arrivent.
- Sections de synthèse pour les arguments clés, les préoccupations soulevées et les questions en suspens, par candidat.
- L'historique complet des transcriptions et des synthèses est conservé avec la session à des fins d'audit.

### Grille de notation

- Les modèles de notation définissent les critères, les pondérations, les plages d'échelle et les commentaires obligatoires.
- Les totaux pondérés sont calculés côté backend afin que chaque client affiche des résultats identiques.
- Les membres du jury peuvent modifier leurs notes jusqu'à ce que le président verrouille la session.
- Chaque note enregistre le juré qui l'a soumise, l'horodatage et l'appareil d'origine.

### Gestion des sessions

- Créer, configurer, démarrer, mettre en pause, reprendre et clôturer des sessions.
- Associer à chaque session des candidats, des membres du jury et un modèle de notation.
- Accès basé sur les rôles : le président contrôle le cycle de vie de la session, les jurés soumettent des notes et les observateurs disposent de vues en lecture seule.
- Les transitions d'état de session sont journalisées pour assurer la traçabilité.

### Évaluation des candidats

- Profils de candidats avec documents justificatifs et notes.
- Comparaison côte à côte des notes et des points saillants des synthèses.
- Vue de classement mise à jour au fur et à mesure de la soumission et de la réconciliation des notes.
- Rapports exportables dans des formats structurés pour la tenue de registres.

### Synchronisation réseau local hors ligne

- Les notes mobiles sont écrites dans un magasin local avant tout appel réseau.
- Une file d'envoi suit les écritures en attente et les renvoie avec un délai exponentiel.
- Le tableau de bord desktop découvre le backend sur le réseau local et se synchronise dès qu'il est joignable.
- La gestion des conflits utilise des numéros de version par note. Le dernier écrivain l'emporte uniquement pour les métadonnées hors notation. Les soumissions de notes sont en ajout seul et ne sont jamais écrasées silencieusement.

## Stack technique

- Backend : Python 3.11+, FastAPI, Uvicorn, Pydantic, WebSockets
- STT et LLM : adaptateurs de fournisseurs interchangeables (configurés via des variables d'environnement)
- Desktop : Electron, React 19, TypeScript, Vite, pnpm
- Mobile : Flutter (Dart), Riverpod, stockage local SQLite
- Données : SQLite pour la persistance locale, Supabase (PostgreSQL) pour la synchronisation et la sauvegarde dans le cloud
- Outillage : Git, GitHub, pytest, Vitest, Flutter test

## Structure du projet

```text
jurymind-ai/
├── backend/                    # Service FastAPI
│   ├── app/
│   │   ├── api/                # Routeurs REST
│   │   ├── ws/                 # Points de terminaison WebSocket
│   │   ├── core/               # configuration, journalisation, sécurité
│   │   ├── models/             # Schémas Pydantic et modèles ORM
│   │   ├── services/
│   │   │   ├── stt/            # adaptateurs de reconnaissance vocale
│   │   │   ├── llm/            # adaptateurs de diffusion LLM
│   │   │   ├── scoring/        # calcul des notes pondérées
│   │   │   └── sync/           # réconciliation et gestion de la file d'envoi
│   │   └── main.py
│   ├── tests/
│   ├── pyproject.toml
│   └── .env.example
├── desktop/                    # Tableau de bord Electron + React 19
│   ├── electron/               # processus principal et preload
│   ├── src/
│   │   ├── components/
│   │   ├── features/           # session, transcription, synthèse, classement
│   │   ├── hooks/
│   │   └── lib/
│   ├── package.json
│   ├── pnpm-lock.yaml
│   └── tsconfig.json
├── mobile/                     # Client Flutter pour les jurés
│   ├── lib/
│   │   ├── core/
│   │   ├── features/           # sessions, candidats, notation, file d'envoi
│   │   └── main.dart
│   ├── test/
│   ├── setup_usb_reverse.ps1   # liaison USB (adb reverse) pour Windows
│   └── pubspec.yaml
├── docs/                       # notes d'architecture et schémas
├── README.md
└── LICENSE
```

## Démarrage

### Prérequis

- Git
- Python 3.11 ou version ultérieure
- Node.js 20 ou version ultérieure et pnpm 9 ou version ultérieure
- SDK Flutter (canal stable) avec une chaîne d'outils Android ou iOS configurée
- Un projet Supabase (facultatif pour un fonctionnement purement local)
- Accès à un fournisseur STT et à un fournisseur LLM, avec des clés API

### 1. Cloner le dépôt

```bash
git clone https://github.com/justin2119/jurymind-ai.git
cd jurymind-ai
```

### 2. Installation du backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env       # puis renseignez les clés des fournisseurs et les paramètres de base de données
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

La documentation de l'API est disponible à l'adresse `http://localhost:8000/docs`. L'écoute sur `0.0.0.0` permet aux appareils mobiles du même réseau d'atteindre le backend.

### 3. Installation du tableau de bord desktop

```bash
cd desktop
pnpm install
cp .env.example .env       # définissez BACKEND_URL, par exemple http://192.168.1.20:8000
pnpm dev                   # démarre Vite et Electron en mode développement
```

Pour produire une version distribuable :

```bash
pnpm build
pnpm package
```

### 4. Installation du client mobile

```bash
cd mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://192.168.1.20:8000
```

Remplacez l'adresse d'exemple par l'adresse IP locale de la machine qui exécute le backend.

#### Connecter le téléphone au serveur sans recompiler

L'adresse du serveur peut être changée directement dans l'application, sans nouvelle compilation :

1. Sur l'écran « Rejoindre la session », touchez la ligne « Adresse du serveur : ... ».
2. Saisissez l'adresse du PC qui exécute le backend, par exemple `http://192.168.1.20:8000`.
3. Touchez « Enregistrer ». L'adresse est conservée sur le téléphone et utilisée à la prochaine ouverture.
4. Touchez « Par défaut » pour revenir à l'adresse de compilation.

Trois modes de connexion sont possibles :

| Mode | Adresse à saisir dans l'application | Quand l'utiliser |
|---|---|---|
| Wi-Fi (même réseau) | `http://<IP du PC>:8000` | Le PC et le téléphone sont sur le même réseau. Trouvez l'IP du PC avec `ipconfig` (carte Wi-Fi, « Adresse IPv4 »). |
| USB (adb reverse) | `http://127.0.0.1:8000` | Le téléphone est branché au PC par câble USB. Aucune configuration réseau n'est nécessaire. |
| Émulateur Android | `http://10.0.2.2:8000` | L'émulateur Android accède à la machine hôte par cette adresse. |

#### Liaison USB en une commande (adb reverse)

Le script `mobile/setup_usb_reverse.ps1` redirige le port 8000 du téléphone vers le PC par USB. Le téléphone doit avoir le débogage USB activé et la clé RSA du PC acceptée, et `adb` doit être dans le PATH (Android platform-tools).

Depuis la racine du dépôt, dans PowerShell :

```powershell
powershell -ExecutionPolicy Bypass -File mobile\setup_usb_reverse.ps1
```

Pour un autre port : ajoutez `-Port 9000`. Puis, dans l'application, utilisez `http://127.0.0.1:8000`.

La même liaison peut être créée à la main :

```bash
adb reverse tcp:8000 tcp:8000
adb reverse --list    # vérifie la liaison active
adb reverse --remove tcp:8000   # supprime la liaison
```

La liaison est perdue lorsque le téléphone est débranché ou que le serveur adb redémarre : relancez le script.

### 5. Base de données

Pour le développement local, SQLite est créé automatiquement au premier lancement, à l'emplacement défini par `DATABASE_URL`. Pour activer la synchronisation dans le cloud, définissez `SUPABASE_URL` et `SUPABASE_SERVICE_KEY` dans l'environnement du backend, puis appliquez les migrations :

```bash
cd backend
alembic upgrade head
```

## Configuration

Principales variables d'environnement du backend (voir `backend/.env.example`) :

| Variable | Rôle |
|---|---|
| `DATABASE_URL` | Chaîne de connexion SQLite ou PostgreSQL |
| `SUPABASE_URL` | URL du projet Supabase pour la synchronisation cloud (facultatif) |
| `SUPABASE_SERVICE_KEY` | Clé Supabase côté serveur (ne jamais la diffuser aux clients) |
| `STT_PROVIDER` | Nom de l'adaptateur de reconnaissance vocale à utiliser |
| `STT_API_KEY` | Identifiant du fournisseur STT |
| `LLM_PROVIDER` | Nom de l'adaptateur LLM utilisé pour les synthèses |
| `LLM_API_KEY` | Identifiant du fournisseur LLM |
| `SUMMARY_WINDOW_SECONDS` | Durée de la fenêtre glissante utilisée pour les synthèses |
| `JWT_SECRET` | Secret de signature des jetons de session et d'appareil |

L'application desktop lit `BACKEND_URL`. L'application mobile lit `API_BASE_URL` au moment de la compilation, via `--dart-define` ; cette valeur sert de défaut et l'adresse peut ensuite être modifiée sur le téléphone (voir « Connecter le téléphone au serveur sans recompiler »).

## Synchronisation réseau local hors ligne

1. Les membres du jury soumettent leurs notes sur le client Flutter. Chaque note est enregistrée dans le magasin SQLite local avec un UUID généré par le client et un numéro de séquence croissant par appareil.
2. Le worker de la file d'envoi tente de transmettre les notes en attente au backend. Si le backend est injoignable, le worker attend puis réessaie.
3. Le backend dédoublonne par UUID, de sorte que les soumissions renvoyées sont idempotentes.
4. Le tableau de bord desktop reçoit les notes acceptées via le WebSocket et met à jour la vue de classement.
5. Lorsque la synchronisation cloud est configurée, le backend envoie les enregistrements acceptés à Supabase par lots et enregistre un curseur de synchronisation afin qu'aucun enregistrement ne soit ignoré après un redémarrage.

Cette conception permet au jury de continuer à noter pendant une panne réseau, sans qu'aucune note soumise ne soit perdue ou dupliquée au retour de la connexion.

## Tests

```bash
# Backend
cd backend && pytest

# Desktop
cd desktop && pnpm test

# Mobile
cd mobile && flutter test
```

## Feuille de route

- Tableaux de bord multi-sessions pour les jurys simultanés
- Adaptateurs supplémentaires pour les fournisseurs STT et LLM
- Rapports de session exportables au format PDF
- Journal d'audit signé pour les transitions de session et les modifications de notes
- Revue d'accessibilité de la grille de notation

## Contribuer

1. Créez une branche de fonctionnalité à partir de `main`.
2. Limitez les modifications à un seul composant lorsque cela est possible.
3. Ajoutez ou mettez à jour les tests pour les changements de comportement.
4. Ouvrez une pull request avec une description claire et des captures d'écran pour les changements d'interface.

## Licence

Ce projet ne déclare pas encore de licence. Ajoutez un fichier `LICENSE` avant toute distribution du logiciel.
