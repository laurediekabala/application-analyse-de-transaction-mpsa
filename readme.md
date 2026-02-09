# 📊 ETL Pipeline - Finance Data Processing

Pipeline ETL robuste utilisant **Prefect 3.6.4** pour extraire, transformer et charger des données financières vers SQL Server.

## 🎯 Fonctionnalités

- ✅ **Extraction** de données CSV avec gestion d'erreurs
- ✅ **Transformation** multi-pivot (sexe + éducation)
- ✅ **Chargement** dans SQL Server avec clé primaire et index
- ✅ **Exécution automatique** toutes les 10 minutes
- ✅ **Notifications email** en cas de succès/erreur
- ✅ **Logging détaillé** pour la traçabilité

## 📋 Prérequis

- Python 3.11+
- SQL Server (localhost)
- Packages Python requis

## 🚀 Installation

### 1. Cloner le repository
```bash
git clone https://github.com/votre-username/pipeline.git
cd pipeline
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv
source venv/Scripts/activate  # Windows
# ou
source venv/bin/activate  # Linux/Mac
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Configurer les credentials Prefect
```bash
# Créer un bloc de credentials email
prefect block register -f prefect_email/blocks.py
```

## 📝 Configuration

Modifiez le fichier `etl_pipeline.py`:

```python
CONFIG = {
    "server": "localhost",           # Serveur SQL Server
    "database": "finance",           # Base de données
    "username": "lauredie",          # Utilisateur SQL
    "password": "lauredie",          # Mot de passe
    "driver": "ODBC Driver 17 for SQL Server",
    "email_to": "votre-email@gmail.com"
}
```

## 🏃 Exécution

### Mode unique
```bash
python etl_pipeline.py
```

### Mode orchestré (toutes les 10 minutes)
```bash
# 1. Créer le déploiement
python etl_pipeline.py

# 2. Démarrer le worker (dans un autre terminal)
prefect worker start --pool default

# 3. Vérifier les exécutions
prefect flow-run ls
```

## 📊 Structure des données

### Entrée (CSV)
```
city, year, median_rent, population_total, median_household_income, 
total_male, total_female, bachelor, master, professional
```

### Sortie (SQL Server - Table "data")
```
id (PK)    | city | year | median_rent | population_total | ... | sexe | total_sexe | education | nbr_education
1          | NYC  | 2023 | 2500        | 8000000          | ... | M    | 4000000   | bachelor  | 800000
2          | NYC  | 2023 | 2500        | 8000000          | ... | F    | 4000000   | master    | 600000
```

## 🔄 Transformations appliquées

1. **Sélection des colonnes** - Filtre les colonnes pertinentes
2. **Pivot Sexe** - Transforme `total_male` et `total_female` en lignes
3. **Pivot Éducation** - Transforme les niveaux d'études en lignes
4. **Clé primaire** - Ajoute une colonne `id` auto-incrémentée
5. **Index** - Crée un index NONCLUSTERED sur `id` pour optimisation

## 📧 Notifications Email

- ✅ **Succès**: Email envoyé à la fin du pipeline
- ❌ **Erreur**: Email avec détails de l'erreur en cas d'échec

## 🛠️ Dépannage

### Erreur: "ODBC Driver 17 not found"
```bash
# Installer le driver SQL Server
# Windows: Télécharger depuis https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
```

### Erreur: "Connection refused"
```bash
# Vérifier la connexion SQL Server
# Vérifier que le serveur écoute sur localhost:1433
```

### Prefect Worker ne démarre pas
```bash
# Vérifier les logs
prefect config view

# Réinitialiser
prefect config unset PREFECT_HOME
prefect worker start --pool default
```

## 📦 Structure du projet

```
pipeline/
├── etl_pipeline.py           # Pipeline principal
├── requirements.txt          # Dépendances Python
├── .gitignore               # Fichiers ignorés
├── README.md                # Ce fichier
└── *.ipynb                  # Notebooks Jupyter
```

## 📚 Ressources

- [Documentation Prefect 3.6.4](https://docs.prefect.io/)
- [SQLAlchemy Guide](https://docs.sqlalchemy.org/)
- [Pandas Melt](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.melt.html)

## 📝 License

MIT License - Voir LICENSE pour détails

## 👤 Auteur

**Laure Diekabala**
- Email: laurediekabala@gmail.com
- GitHub: [@lauredie](https://github.com/lauredie)

---

⚠️ **Note de sécurité**: Ne commitez **JAMAIS** vos credentials! Utilisez `.env` ou Prefect Blocks.