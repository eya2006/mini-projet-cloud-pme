# Mini-projet Cloud Computing – PME e-business (Terre d'Artisans)

Architecture microservices conteneurisée avec Docker Compose.

| Service | Rôle | Port local |
|---|---|---|
| frontend (Nginx) | Interface web de la boutique | 8080 |
| catalogue (Flask + SQLite) | Gestion des produits | 5001 |
| commandes (Flask + SQLite) | Gestion des commandes | 5002 |
| notifications (Flask + SQLite) | Envoi / historique des notifications | 5003 |

## Lancer le projet
```
docker compose up -d --build
```
Puis ouvrir http://localhost:8080

## Arrêter
```
docker compose down
```
