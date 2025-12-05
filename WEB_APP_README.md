# PDF Mass Edit - Application Web

Interface web interactive pour ajouter automatiquement des noms à vos PDFs avec sélection visuelle de la zone de texte.

## Fonctionnalités

- Upload de PDF template et liste de noms via interface web
- **Sélection interactive de la bounding box** avec la souris
- Visualisation du PDF avec PDF.js
- Configuration visuelle de tous les paramètres:
  - Position et taille de la zone de texte
  - Police et taille
  - Centrage horizontal/vertical
  - Bordure de debug
- **Aperçu en temps réel** avant génération
- Génération de tous les PDFs en un clic
- **Téléchargement automatique en ZIP** de tous les fichiers générés

## Installation

### 1. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 2. Lancer l'application

```bash
python app.py
```

L'application sera accessible à l'adresse: http://localhost:5000

## Utilisation

### Étape 1: Télécharger les fichiers

1. Cliquez sur "PDF Template" et sélectionnez votre fichier PDF
2. Cliquez sur "Liste de noms" et sélectionnez votre fichier (.txt, .json, .csv)
3. Cliquez sur "Télécharger les fichiers"

### Étape 2: Définir la zone de texte

Deux méthodes possibles:

#### Méthode 1: Drag & Drop avec la souris
1. Le PDF s'affiche dans le visualiseur
2. Cliquez et glissez sur le PDF pour dessiner une zone rectangulaire
3. La zone bleue représente où le texte sera placé
4. Les valeurs X, Y, Largeur et Hauteur se mettent à jour automatiquement

#### Méthode 2: Saisie manuelle
1. Entrez directement les valeurs dans les champs:
   - **X**: Position horizontale (du bord gauche)
   - **Y**: Position verticale (du bord bas)
   - **Largeur**: Largeur de la zone
   - **Hauteur**: Hauteur de la zone
2. La zone de sélection se met à jour automatiquement sur le PDF

### Étape 3: Configurer les paramètres

**Police:**
- Choisissez la police (Helvetica, Times, Courier, etc.)
- Définissez la taille maximale (sera réduite automatiquement si nécessaire)

**Alignement:**
- ☑ Centrer horizontalement: Centre le texte dans la largeur de la zone
- ☑ Centrer verticalement: Centre le texte dans la hauteur de la zone
- ☐ Afficher la bordure: Active une bordure pour débugger le positionnement

### Étape 4: Aperçu

1. Cliquez sur **"Aperçu"** pour voir le résultat avec le premier nom
2. Vérifiez que la position et la taille sont correctes
3. Ajustez si nécessaire
4. Fermez l'aperçu

### Étape 5: Générer les PDFs

1. Cliquez sur **"Générer tous les PDFs"**
2. Une barre de progression s'affiche
3. Attendez la fin de la génération

### Étape 6: Télécharger

1. Cliquez sur **"Télécharger le ZIP"**
2. Un fichier `pdfs_generated.zip` contenant tous les PDFs sera téléchargé
3. Extrayez le ZIP pour accéder à vos fichiers

### Recommencer

Cliquez sur **"Recommencer"** pour nettoyer la session et commencer un nouveau projet.

## Système de coordonnées PDF

Important à comprendre pour le positionnement:

- **Origine (0, 0)**: Coin inférieur gauche de la page
- **Axe X**: Horizontal, augmente vers la droite
- **Axe Y**: Vertical, augmente vers le haut

### Exemples de positions (page A4: 595 x 842 points)

| Position | X | Y |
|----------|---|---|
| Coin inférieur gauche | 0 | 0 |
| Coin inférieur droit | 595 | 0 |
| Coin supérieur gauche | 0 | 842 |
| Coin supérieur droit | 595 | 842 |
| Centre de la page | 297.5 | 421 |
| En haut au centre | 297.5 | 700 |
| En bas au centre | 297.5 | 100 |

## Formats de fichiers supportés

### Liste de noms

**Fichier texte (.txt):**
```
Jean Dupont
Marie Martin
Pierre Dubois
```

**Fichier JSON simple (.json):**
```json
["Jean Dupont", "Marie Martin", "Pierre Dubois"]
```

**Fichier JSON avec positions personnalisées (.json):**
```json
[
  {
    "name": "Jean Dupont",
    "x": 100,
    "y": 300,
    "bbox": [300, 60],
    "center_h": true,
    "center_v": true
  }
]
```

**Fichier CSV (.csv):**
```csv
Jean Dupont
Marie Martin
Pierre Dubois
```

## Fonctionnement de la bounding box

La bounding box ajuste automatiquement la taille de la police pour que le texte tienne dans la zone définie.

### Comportement

1. **Texte court**: Utilise la taille de police définie
2. **Texte long**: Réduit automatiquement la taille de police
3. **Taille minimale**: Ne descend pas en dessous de 4 points
4. **Centrage**: Option pour centrer le texte dans la zone

### Cas d'usage idéaux

- **Certificats**: Noms de longueurs variables dans une zone fixe
- **Badges**: Contraintes d'espace strictes
- **Formulaires**: Champs de taille limitée
- **Étiquettes**: Format standardisé

## Architecture technique

### Backend (Flask)
- **app.py**: Serveur Flask avec API REST
- **add_names_to_pdf.py**: Module de génération de PDFs

### Frontend
- **HTML**: Interface utilisateur responsive
- **CSS**: Design moderne avec animations
- **JavaScript**: Interaction utilisateur et appels API
- **PDF.js**: Visualisation des PDFs dans le navigateur

### API Endpoints

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/` | GET | Page d'accueil |
| `/api/upload` | POST | Upload des fichiers |
| `/api/pdf/<session_id>` | GET | Récupère le PDF uploadé |
| `/api/preview` | POST | Génère un aperçu |
| `/api/process` | POST | Génère tous les PDFs |
| `/api/download` | GET | Télécharge le ZIP |
| `/api/cleanup` | POST | Nettoie la session |

## Structure des dossiers

```
pdf-mass-edit/
├── app.py                    # Application Flask
├── add_names_to_pdf.py       # Module de génération
├── requirements.txt          # Dépendances Python
├── templates/
│   └── index.html           # Interface web
├── static/
│   ├── css/
│   │   └── style.css        # Styles
│   └── js/
│       └── app.js           # Logique frontend
├── uploads/                 # Fichiers uploadés (créé auto)
└── temp_output/            # PDFs générés (créé auto)
```

## Configuration

### Limites

Dans `app.py`:
```python
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
```

### Dossiers

```python
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'temp_output'
```

## Sécurité

- Validation des extensions de fichiers
- Noms de fichiers sécurisés avec `secure_filename()`
- Sessions uniques par utilisateur avec UUID
- Limite de taille des uploads (16MB)
- Nettoyage automatique des fichiers temporaires

## Dépannage

### Le PDF ne s'affiche pas
- Vérifiez que le fichier est un PDF valide
- Vérifiez la console du navigateur pour les erreurs

### La bounding box ne s'affiche pas
- Rafraîchissez la page
- Vérifiez que vous avez bien cliqué et glissé sur le PDF

### Les PDFs générés sont incorrects
- Utilisez l'aperçu pour vérifier le positionnement
- Activez "Afficher la bordure" pour débugger
- Vérifiez les coordonnées X, Y

### Erreur lors du téléchargement
- Vérifiez que tous les PDFs ont été générés
- Vérifiez l'espace disque disponible

## Mode développement

Pour activer le mode debug:

```python
app.run(debug=True, host='0.0.0.0', port=5000)
```

## Production

Pour un déploiement en production, utilisez un serveur WSGI comme Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Licence

Ce projet est fourni tel quel, libre d'utilisation.
