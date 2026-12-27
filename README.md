<div align="center">

# AdPilot AI

**Du brief produit à une campagne Meta en pause, avec validation humaine.**

Prototype personnel de **Yassine El Barni** · Élève ingénieur ILISI, FST Mohammedia

[Voir la démonstration](demo/AdPilot-Demonstration.mp4) · [Validation Meta](docs/validation-meta.md) · [Installation](#installation)

![Python](https://img.shields.io/badge/Python-FastAPI-009688?style=flat-square)
![React](https://img.shields.io/badge/React-Vite-61DAFB?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-Historique-003B57?style=flat-square)
![Meta](https://img.shields.io/badge/Meta-Sandbox%20PAUSED-0866FF?style=flat-square)

</div>

## Le projet

AdPilot AI explore l'automatisation de la préparation de campagnes publicitaires : structurer un brief, préparer des variantes de texte, vérifier les paramètres, obtenir une validation humaine et créer une **campagne parente en pause** via la Meta Marketing API.

Une création a été confirmée dans un compte Sandbox autorisé, puis vérifiée par lecture API : `status=PAUSED` et `effective_status=PAUSED`. Le parcours est montré dans la **[vidéo de 1 min 20 s](demo/AdPilot-Demonstration.mp4)**.

**La vidéo utilise des textes déterministes sans modèle IA exécuté.** Les connecteurs OpenRouter et Ollama sont implémentés ; ils nécessitent une configuration distincte. Aucune performance publicitaire n'est revendiquée.

![Campagne Meta et statut vérifié dans l'historique](docs/campaign-preview.png)

## Fonctionnalités

| Étape | Comportement |
| --- | --- |
| Brief | Produit, objectif, audience souhaitée, zone, budget et durée |
| Plan | Stratégie, placements, KPI et deux variantes de texte modifiables |
| Aperçu | Prévisualisation textuelle des variantes |
| Brouillons Meta | Préparation locale des objets campagne, Ad Set et création ; signalement des champs manquants |
| Validation | Confirmation humaine obligatoire avant enregistrement ou création |
| Simulation | Historique SQLite et dossier JSON avec objets locaux liés |
| Connexion Meta | Création de la campagne parente en `PAUSED`, sans budget réel envoyé |
| Vérification | Lecture du statut Meta et actualisation depuis l'historique |
| Doublons | Réservation SQLite, vérification des campagnes existantes et absence de relance automatique après une réponse incertaine |

### Périmètre actuel

- Aucun Ad Set, Ad Creative ou annonce n'est publié par ce prototype.
- Aucun mécanisme d'activation, de paiement ou de diffusion n'est proposé.
- Le budget en DH du brief reste prévisionnel ; il n'est pas appliqué au compte Meta. La devise du compte doit être vérifiée séparément.
- Le ciblage en langage naturel n'est pas automatiquement converti en ciblage Meta.
- Les brouillons d'Ad Set concernent l'objectif trafic. Les catégories publicitaires spéciales ne sont pas prises en charge pour la création réelle.
- L'application est un prototype local, pas un service de production avec authentification multi-utilisateur.

## Architecture

```mermaid
flowchart LR
    U[Utilisateur] --> UI[React / Vite]
    UI --> API[FastAPI]
    API --> GEN[Démo ou connecteur LLM]
    GEN --> VAL[Pydantic / validation du plan]
    VAL --> UI
    UI --> HUMAN[Validation humaine]
    HUMAN --> API
    API --> DB[(SQLite)]
    API -->|Mode Meta explicite| META[Meta Marketing API]
    META --> PAUSED[Campagne parente PAUSED]
    PAUSED --> VERIFY[Lecture du statut]
    VERIFY --> UI
```

## Installation

Prérequis : Python **3.10+**, Node.js **20.19+ ou 22.12+**, npm et Bash. Le script de démarrage est prévu pour Linux.

```bash
git clone https://github.com/yassineelbarni-u/AdPilot-AI.git
cd AdPilot-AI
bash start.sh
```

Le script crée `.env` à partir de `.env.example`, installe les dépendances et lance les deux services.

- Interface : **http://localhost:5173**
- Documentation API : **http://localhost:8000/docs**
- Arrêt : `Ctrl+C`

Par défaut, `.env.example` sélectionne le mode `demo`, utilisable sans clé. Pour une installation manuelle :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cp .env.example .env
npm ci --prefix frontend
```

Puis, dans deux terminaux :

```bash
.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000 --env-file .env
```

```bash
npm run dev --prefix frontend -- --host 127.0.0.1
```

## Configurer la génération

| Fournisseur | Configuration | Provenance des textes |
| --- | --- | --- |
| `demo` | Aucune clé | Règles déterministes, sans IA |
| `openrouter_free` | Clé personnelle `LLM_API_KEY` | Appel à `openrouter/free`, sortie JSON validée |
| `ollama` | Service local et modèle installé | Appel au modèle local configuré |
| `openai_compatible` | URL, modèle et clé | API compatible choisie par l'utilisateur |

### OpenRouter

Créer une clé personnelle sur [OpenRouter](https://openrouter.ai/settings/keys), puis renseigner **uniquement le fichier local `.env`** :

```dotenv
AI_PROVIDER=openrouter_free
LLM_API_KEY=
```

Ajouter la clé après `=`, redémarrer le backend et décocher **Mode démonstration sans IA**. Le routeur gratuit peut être limité ou indisponible ; le modèle exact peut varier. Le brief est envoyé à ce fournisseur externe. Une erreur ne sera pas présentée comme une génération réussie.

### Ollama

Installer [Ollama](https://docs.ollama.com/), démarrer le service et télécharger un modèle :

```bash
ollama pull qwen2.5:3b
```

```dotenv
AI_PROVIDER=ollama
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
```

Le backend vérifie la disponibilité du service et du modèle. Pour une autre API compatible, configurer `AI_PROVIDER=openai_compatible`, `LLM_BASE_URL`, `LLM_MODEL` et `LLM_API_KEY` ; des frais peuvent s'appliquer selon le fournisseur.

## Connecter Meta

Le mode Meta nécessite un compte autorisé, une application Meta et un jeton disposant des droits nécessaires, notamment `ads_management`. Les permissions du jeton et l'affectation de l'utilisateur au compte doivent toutes deux être valides.

Dans `.env` :

```dotenv
META_ENABLE=true
META_API_VERSION=v27.0
META_AD_ACCOUNT_ID=
META_ACCESS_TOKEN=
```

Renseigner ses propres accès, puis redémarrer le backend. Dans l'interface : générer le plan, choisir **Meta : campagne parente en pause**, confirmer les données et cliquer sur **Créer la campagne PAUSED**. L'historique permet ensuite de **vérifier le statut auprès de Meta**.

Le payload envoie explicitement `is_adset_budget_sharing_enabled=false`, `special_ad_categories=[]` et `status=PAUSED`. Aucun budget de campagne n'est envoyé. Le fichier de simulation exporté reste pédagogique et n'est pas directement importable dans Meta.

Référence : [Meta — Campaign](https://developers.facebook.com/docs/marketing-api/reference/adcampaigngroup/).

## API principale

| Méthode | Route | Usage |
| --- | --- | --- |
| GET | `/api/config` | Configuration publique, sans secrets |
| POST | `/api/generate` | Plan via le fournisseur configuré |
| POST | `/api/generate?demo=true` | Exemple déterministe explicite |
| POST | `/api/meta/draft` | Brouillons locaux sans appel Meta |
| GET / POST | `/api/campaigns` | Historique / enregistrement ou création |
| POST | `/api/campaigns/{id}/verify` | Nouvelle lecture du statut Meta |
| GET | `/api/campaigns/{id}/simulation` | Dossier local de simulation |

## Vérification

```bash
.venv/bin/python -m unittest discover -s backend -p test_main.py -v
npm run build --prefix frontend
```

**20 tests backend réussis** lors de la validation : budgets, validation humaine, simulations, provenance IA, erreurs, doublons, pagination Meta, masquage du jeton et contrôle du statut. Les appels externes de ces tests sont simulés ; le test Sandbox réel est documenté séparément.

Le test navigateur facultatif nécessite Playwright et un navigateur installé :

```bash
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python backend/test_ui.py
```

Ce scénario attend une application lancée avec `AI_PROVIDER=demo`. Le script `backend/check_meta.py` contacte la **vraie API** et peut créer une campagne parente en pause dans le compte configuré. Il ne fait pas partie des tests unitaires.

## Organisation

```text
backend/          API, validation, connecteurs et tests
frontend/         Interface React et styles
docs/             Capture et rapport public de validation
demo/             Vidéo de démonstration
.env.example      Configuration vierge de secrets
start.sh          Démarrage local
```

## Gestion des secrets

Les clés sont lues côté backend depuis `.env`. **Aucun jeton, clé API, compte publicitaire personnel ou fichier `.env` n'est nécessaire pour cloner et essayer le mode démo.** Le dépôt exclut les configurations locales, bases SQLite, journaux, archives et environnements de développement. `.env.example` contient uniquement des valeurs vides pour les secrets.

Ne jamais mettre une clé dans le frontend, une capture d'écran, un commit ou un ticket. Les diagnostics locaux masquent le jeton configuré et ne sont pas publiés.

## Auteur

**Yassine El Barni** — FST Mohammedia, filière ILISI. Projet personnel de portfolio consacré au développement logiciel, à l'automatisation et à l'intégration d'API.

[Profil GitHub](https://github.com/yassineelbarni-u)
