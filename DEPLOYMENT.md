# Guide de déploiement - PDF Mass Edit

Ce guide vous explique comment déployer l'application PDF Mass Edit avec Docker, sur Coolify, ou localement.

## Déploiement avec Docker

### Prérequis
- Docker installé sur votre système
- Docker Compose (optionnel, pour le test local)

### Option 1: Docker seul

```bash
# 1. Construire l'image
docker build -t pdf-mass-edit .

# 2. Lancer le conteneur
docker run -d \
  --name pdf-mass-edit \
  -p 5001:5001 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/temp_output:/app/temp_output \
  -v $(pwd)/output:/app/output \
  pdf-mass-edit

# 3. Accéder à l'application
# Ouvrir http://localhost:5001
```

### Option 2: Docker Compose

```bash
# 1. Lancer l'application
docker-compose up -d

# 2. Voir les logs
docker-compose logs -f

# 3. Arrêter l'application
docker-compose down

# 4. Accéder à l'application
# Ouvrir http://localhost:5001
```

### Commandes utiles

```bash
# Voir les logs du conteneur
docker logs pdf-mass-edit -f

# Redémarrer le conteneur
docker restart pdf-mass-edit

# Arrêter le conteneur
docker stop pdf-mass-edit

# Supprimer le conteneur
docker rm pdf-mass-edit

# Supprimer l'image
docker rmi pdf-mass-edit
```

## Déploiement sur Coolify

Coolify est une plateforme d'hébergement self-hosted qui facilite le déploiement d'applications Docker.

### Étape 1: Préparer votre dépôt Git

1. Initialisez un dépôt Git si ce n'est pas déjà fait:
```bash
git init
git add .
git commit -m "Initial commit"
```

2. Poussez votre code sur GitHub, GitLab ou un autre service Git:
```bash
git remote add origin <votre-url-git>
git push -u origin main
```

### Étape 2: Créer une nouvelle application dans Coolify

1. Connectez-vous à votre instance Coolify
2. Cliquez sur **"New Resource"** → **"Application"**
3. Sélectionnez votre source Git (GitHub, GitLab, etc.)
4. Choisissez le dépôt **pdf-mass-edit**
5. Sélectionnez la branche **main** (ou votre branche principale)

### Étape 3: Configuration de l'application

Dans les paramètres de l'application Coolify:

**Build Settings:**
- Build Pack: `Dockerfile`
- Dockerfile Location: `./Dockerfile`

**Port Settings:**
- Port: `5001`

**Environment Variables:**
```
FLASK_APP=app.py
PYTHONUNBUFFERED=1
PORT=5001
```

**Volumes (optionnel pour persistance):**
```
/app/uploads
/app/temp_output
/app/output
```

### Étape 4: Déployer

1. Cliquez sur **"Deploy"**
2. Attendez la fin du build et du déploiement
3. Une fois déployé, Coolify vous fournira une URL pour accéder à votre application

### Étape 5: Configuration du domaine personnalisé (optionnel)

1. Dans les paramètres de l'application, allez à **"Domains"**
2. Ajoutez votre domaine personnalisé
3. Coolify configurera automatiquement SSL avec Let's Encrypt

## Configuration pour la production

### Variables d'environnement recommandées

```bash
# Flask
FLASK_APP=app.py
FLASK_ENV=production
SECRET_KEY=<votre-clé-secrète-aléatoire>

# Application
PORT=5001
MAX_CONTENT_LENGTH=52428800  # 50MB en bytes

# Gunicorn
GUNICORN_WORKERS=4
GUNICORN_TIMEOUT=120
```

### Générer une clé secrète

```bash
python -c 'import os; print(os.urandom(24).hex())'
```

### Limites recommandées

Dans `app.py`, ajustez selon vos besoins:
```python
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB
```

## Mise à l'échelle

### Augmenter le nombre de workers Gunicorn

Modifiez le `Dockerfile`:
```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "8", "--timeout", "180", "app:app"]
```

Formule recommandée: `workers = (2 * CPU_cores) + 1`

### Augmenter le timeout

Pour les PDFs volumineux ou beaucoup de noms:
```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "4", "--timeout", "300", "app:app"]
```

## Monitoring et Logs

### Voir les logs en temps réel (Docker)

```bash
docker logs pdf-mass-edit -f
```

### Voir les logs (Docker Compose)

```bash
docker-compose logs -f
```

### Dans Coolify

Les logs sont disponibles directement dans l'interface Coolify sous l'onglet **"Logs"**.

## Sauvegarde et Restauration

### Sauvegarder les données

```bash
# Sauvegarder les uploads
tar -czf backup-uploads.tar.gz uploads/

# Sauvegarder les outputs
tar -czf backup-outputs.tar.gz temp_output/ output/
```

### Restaurer les données

```bash
# Restaurer les uploads
tar -xzf backup-uploads.tar.gz

# Restaurer les outputs
tar -xzf backup-outputs.tar.gz
```

## Sécurité

### Recommandations

1. **Utilisez HTTPS en production** (Coolify le configure automatiquement)
2. **Limitez la taille des uploads** dans `app.py`
3. **Nettoyez régulièrement les fichiers temporaires**
4. **Utilisez une clé secrète forte** pour les sessions Flask
5. **Configurez un pare-feu** si vous hébergez vous-même

### Script de nettoyage automatique

Créez un cron job pour nettoyer les anciens fichiers:

```bash
# Nettoyer les fichiers de plus de 24h
find /app/uploads -type f -mtime +1 -delete
find /app/temp_output -type f -mtime +1 -delete
find /app/output -type f -mtime +1 -delete
```

## Dépannage

### Le conteneur ne démarre pas

```bash
# Vérifier les logs
docker logs pdf-mass-edit

# Vérifier que le port n'est pas déjà utilisé
lsof -i :5001
```

### Erreur "Permission denied" sur les volumes

```bash
# Donner les bonnes permissions
chmod -R 755 uploads temp_output output
```

### L'application est lente

1. Augmentez le nombre de workers Gunicorn
2. Augmentez les ressources allouées au conteneur
3. Vérifiez l'espace disque disponible

### Coolify: Build échoue

1. Vérifiez que tous les fichiers sont commités dans Git
2. Vérifiez que le `Dockerfile` est à la racine du projet
3. Consultez les logs de build dans Coolify

## Support et Ressources

### Documentation
- [Docker Documentation](https://docs.docker.com/)
- [Coolify Documentation](https://coolify.io/docs)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Gunicorn Documentation](https://docs.gunicorn.org/)

### Fichiers importants
- `Dockerfile` - Configuration de l'image Docker
- `docker-compose.yml` - Configuration Docker Compose
- `.dockerignore` - Fichiers exclus du build
- `requirements.txt` - Dépendances Python

## Checklist de déploiement

- [ ] Le code est dans un dépôt Git
- [ ] Les secrets sont configurés via variables d'environnement
- [ ] Les volumes sont configurés pour la persistance
- [ ] SSL/HTTPS est activé
- [ ] Les logs sont accessibles
- [ ] Un système de backup est en place
- [ ] Les limites de ressources sont configurées
- [ ] Le monitoring est en place
- [ ] La documentation est à jour

## Mise à jour de l'application

### Sur Coolify

1. Poussez vos modifications sur Git:
```bash
git add .
git commit -m "Update application"
git push
```

2. Dans Coolify, cliquez sur **"Redeploy"**
3. L'application sera automatiquement reconstruite et redéployée

### Avec Docker

```bash
# 1. Arrêter le conteneur
docker stop pdf-mass-edit

# 2. Reconstruire l'image
docker build -t pdf-mass-edit .

# 3. Supprimer l'ancien conteneur
docker rm pdf-mass-edit

# 4. Relancer avec la nouvelle image
docker run -d --name pdf-mass-edit -p 5001:5001 pdf-mass-edit
```

### Avec Docker Compose

```bash
# Reconstruire et relancer
docker-compose up -d --build
```
