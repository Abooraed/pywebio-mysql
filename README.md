# Migration PyWebIO → Flask + MySQL

Projet initial sur la branche `flask-migration`. La branche `master` n'est pas modifiée.

## Fonctionnalités initiales
- Authentification par session Flask-Login.
- Mots de passe hachés (Werkzeug), rôles `admin` et `user`.
- Protection CSRF (Flask-WTF).
- Formulaires d'intervention et tableau de bord avec recherche.
- MySQL 8.4 via Docker Compose.

## Démarrage Docker
1. Copier `.env.example` vers `.env`.
2. Modifier les mots de passe et générer un `SECRET_KEY` aléatoire.
3. Vérifier que `DATABASE_URL` utilise exactement le même utilisateur/mot de passe que `MYSQL_USER` et `MYSQL_PASSWORD`.
4. Lancer :
   ```bash
   docker compose up -d --build
   docker compose exec web flask --app app init-db
   docker compose exec web flask --app app create-admin
   ```
5. Ouvrir http://localhost:5000 et se connecter avec le compte administrateur créé.

## Exécution locale
Créer un environnement virtuel, installer `requirements.txt`, renseigner `DATABASE_URL` dans `.env`, puis :
```bash
flask --app app init-db
flask --app app create-admin
flask --app app run
```

## Migration des anciennes données
La base historique `erstc` n'est jamais modifiée par cette application. Avant migration :
1. Faire une sauvegarde : `mysqldump -u root -p erstc formulairee > formulairee-backup.sql`.
2. Examiner le schéma réel : `SHOW CREATE TABLE erstc.formulairee;`.
3. Vérifier le nombre et un échantillon de lignes.
4. Définir ensuite un mapping explicite vers le nouveau modèle. Le schéma source n'étant pas encore confirmé, aucune migration automatique n'est lancée.

## À adapter avant production
- Confirmer les colonnes exactes de l'ancien `formulairee` et mapper les champs dans `models.py`.
- Ajouter migrations de schéma (Flask-Migrate/Alembic), tests, pagination et journal d'audit.
- Configurer HTTPS derrière un reverse proxy, sauvegardes MySQL et limitation des tentatives de connexion.
- Ne jamais committer `.env`. Les identifiants par défaut de développement ne doivent pas être utilisés en production.
