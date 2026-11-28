# 🌿 Terre d'Artisans – Cloudification d'une PME e-business

Mini-projet **Cloud Computing** : migration d'une boutique en ligne artisanale tunisienne
(savons, huiles essentielles, cosmétiques naturels) vers une **architecture microservices conteneurisée avec Docker**.

---

## 📌 Contexte

La PME fonctionnait sur un **serveur unique** avec une base **MySQL locale**, des **sauvegardes manuelles**
et **aucune supervision**. Cette architecture présentait plusieurs limites :

| Problème | Conséquence |
|---|---|
| Serveur unique | Point de défaillance unique : si le serveur tombe, tout s'arrête |
| Base de données locale | Risque de perte de données |
| Sauvegardes manuelles | Oublis possibles, pas de reprise fiable |
| Aucune supervision | Pannes détectées par les clients, pas par l'équipe |
| Pas de scalabilité | Le site plante lors des pics de trafic |

**Solution proposée** : découper l'application en **microservices indépendants**, chacun dans son propre conteneur Docker,
orchestrés avec **Docker Compose**.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([👤 Client<br/>Navigateur]) -->|http://localhost:8080| F

    subgraph Docker["🐳 Réseau Docker : pme_net"]
        F["🌐 Frontend<br/>Nginx<br/>port 8080"]
        C["📦 Catalogue<br/>Flask<br/>port 5001"]
        O["🛒 Commandes<br/>Flask<br/>port 5002"]
        N["✉️ Notifications<br/>Flask<br/>port 5003"]

        F -->|/api/catalogue| C
        F -->|/api/commandes| O
        F -->|/api/notifications| N
        O -->|GET /products/id| C
        O -->|POST /notify| N

        C --- DB1[(SQLite<br/>catalogue_data)]
        O --- DB2[(SQLite<br/>commandes_data)]
        N --- DB3[(SQLite<br/>notifications_data)]
    end
```

### Principe de fonctionnement

Quand un client clique sur **Commander** :

1. Le **frontend** envoie la commande au service **Commandes**.
2. **Commandes** interroge **Catalogue** pour vérifier le produit et récupérer son prix.
3. **Commandes** enregistre la commande dans sa propre base.
4. **Commandes** appelle **Notifications**, qui enregistre et envoie la confirmation au client.

Chaque service possède **sa propre base de données** : aucun point de défaillance partagé.

---

## 🧩 Les services

| Service | Rôle | Technologie | Port local | Persistance |
|---|---|---|---|---|
| **frontend** | Interface web de la boutique, reverse proxy vers les API | Nginx | `8080` | – |
| **catalogue** | Gestion des produits (liste, détail, ajout) | Python / Flask | `5001` | SQLite (volume `catalogue_data`) |
| **commandes** | Création et consultation des commandes | Python / Flask | `5002` | SQLite (volume `commandes_data`) |
| **notifications** | Envoi et historique des notifications | Python / Flask | `5003` | SQLite (volume `notifications_data`) |

### Endpoints des API

**Catalogue**
| Méthode | Route | Description |
|---|---|---|
| `GET` | `/products` | Liste de tous les produits |
| `GET` | `/products/<id>` | Détail d'un produit |
| `POST` | `/products` | Ajouter un produit |
| `GET` | `/health` | État du service |

**Commandes**
| Méthode | Route | Description |
|---|---|---|
| POST | /orders | Créer une commande (appelle Catalogue puis Notifications) |
| GET | /orders | Liste des commandes |
| PUT | /orders/<id>/cancel | Annuler une commande (notifie le client) |
| GET | /health | État du service |

**Notifications**
| Méthode | Route | Description |
|---|---|---|
| `POST` | `/notify` | Enregistrer et envoyer une notification |
| `GET` | `/notifications` | Historique des notifications |
| `GET` | `/health` | État du service |

---

## 🚀 Lancer le projet

### Prérequis
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et démarré (avec WSL 2 sous Windows)
- [Git](https://git-scm.com/)

### Installation

```bash
git clone https://github.com/eya2006/mini-projet-cloud-pme.git
cd mini-projet-cloud-pme
```

### Démarrage

```bash
docker compose up -d --build
```

Vérifier que les 4 conteneurs tournent :

```bash
docker ps
```

Puis ouvrir l'interface : **http://localhost:8080**

### Arrêt

```bash
docker compose down
```

Pour supprimer aussi les données (volumes) :

```bash
docker compose down -v
```

---

## 🧪 Tester l'application

### Depuis l'interface web
1. Ouvrir http://localhost:8080
2. Saisir une adresse email
3. Cliquer sur **Commander** sous un produit
4. Vérifier la commande dans le tableau **Commandes** et la confirmation dans **Notifications envoyées**

Les trois voyants en haut de page indiquent l'état de chaque microservice (vert = en ligne).

### En ligne de commande (PowerShell)

```powershell
# Lister les produits
Invoke-RestMethod http://localhost:5001/products

# Créer une commande (Commandes appelle Catalogue puis Notifications)
Invoke-RestMethod -Method Post -Uri http://localhost:5002/orders -ContentType "application/json" -Body '{"product_id":1,"quantity":2,"customer_email":"client@test.tn"}'

# Consulter les notifications
Invoke-RestMethod http://localhost:5003/notifications
```

---

## 📁 Structure du dépôt

```
mini-projet-cloud-pme/
├── catalogue/            # Microservice Catalogue
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── commandes/            # Microservice Commandes
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── notifications/        # Microservice Notifications
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/             # Interface web + reverse proxy Nginx
│   ├── index.html
│   ├── nginx.conf
│   └── Dockerfile
├── partie3-app/          # Première application dockerisée (Partie 3)
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml    # Orchestration des 4 services
└── README.md
```

---

## ⚙️ Choix techniques

| Choix | Justification |
|---|---|
| **Microservices** | Chaque fonction est isolée : une panne de Notifications n'empêche pas de consulter le catalogue. On peut renforcer uniquement le service surchargé. |
| **Docker** | Environnement identique partout (poste de développement, serveur, cloud). Déploiement reproductible. |
| **Docker Compose** | Un seul fichier et une seule commande pour démarrer toute l'architecture. |
| **Flask** | Framework Python léger, idéal pour des API REST simples. |
| **SQLite + volumes** | Une base par service, simple à déployer, données conservées après redémarrage grâce aux volumes Docker. |
| **Nginx** | Sert l'interface et joue le rôle de reverse proxy : le navigateur ne parle qu'à un seul point d'entrée. |
| **Réseau `pme_net`** | Les services communiquent entre eux par leur nom (`http://catalogue:5000`), sans exposer d'adresses IP. |

### Fonctionnalités Docker Compose mises en œuvre
- ✅ **Volumes persistants** : les données survivent à l'arrêt des conteneurs
- ✅ **Variables d'environnement** : URLs des services configurables (`CATALOGUE_URL`, `NOTIFICATIONS_URL`)
- ✅ **Réseau personnalisé** : réseau isolé `pme_net`
- ✅ **Dépendances** : `depends_on` pour l'ordre de démarrage
- ✅ **Gestion des pannes** : le service Commandes renvoie une erreur claire si Catalogue est indisponible

---

## 🗺️ Évolutions possibles

- Remplacer SQLite par **PostgreSQL** ou **MongoDB** dans un conteneur dédié
- Pipeline **CI/CD** avec GitHub Actions (build des images et tests automatiques)
- Déploiement sur un cloud public (AWS, Azure, GCP) avec un orchestrateur (Kubernetes)
- Supervision (Prometheus / Grafana) et sauvegardes automatisées

---

## 👥 Équipe

| Nom | Rôle |
|---|---|
| eya ellouze |Responsable technique / DevOps|
| baya krichen |Responsable rapport et analyse Cloud|
|med ali jedidi |Développeur backend|
|---|---|

---

## 📄 Contexte académique

Mini-projet du module **Cloud Computing** : diagnostic et stratégie Cloud d'une PME,
puis prototype d'architecture microservices avec Docker.
