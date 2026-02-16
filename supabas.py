from datetime import timedelta
from typing import Dict, List

import pandas as pd
import requests
from prefect import flow, task
from prefect.logging import get_run_logger
from prefect.blocks.system import Secret
from supabase import create_client

# -----------------------------------------------------------------------
# Paramètres US Census & villes
# -----------------------------------------------------------------------

YEARS = list(range(2013, 2025))

VARIABLES = {
    "B01003_001E": "population_total",
    "B19013_001E": "median_household_income",
    "B25077_001E": "median_rent",
    "B15003_022E": "bachelor",
    "B15003_023E": "master",
    "B15003_024E": "professional",
    "B15003_025E": "doctorate",
    "B01001_002E": "total_male",
    "B01001_026E": "total_female",
}

CITIES = [
    {"name": "San Francisco", "state_fips": "06", "place_fips": "67000"},
    {"name": "New York", "state_fips": "36", "place_fips": "51000"},  
]

BASE_URL = "https://api.census.gov/data/{year}/acs/acs5"


# -----------------------------------------------------------------------
# 1. Récupération des données pour (ville, année)
# -----------------------------------------------------------------------
@task(retries=3, retry_delay_seconds=10)
def fetch_city_year_data(city: Dict[str, str], year: int) -> pd.DataFrame:
    logger = get_run_logger()
    url = BASE_URL.format(year=year)

    params = {
        "get": ",".join(VARIABLES.keys()),
        "for": f"place:{city['place_fips']}",
        "in": f"state:{city['state_fips']}",
    }

    logger.info(f"📡 Requête Census pour {city['name']} - {year}")
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    df = pd.DataFrame([data[1]], columns=data[0])

    # Conversion numérique
    for var in VARIABLES.keys():
        df[var] = pd.to_numeric(df[var], errors="coerce")

    df["city"] = city["name"]
    df["year"] = year

    return df


# -----------------------------------------------------------------------
# 2. Concaténation & renommage
# -----------------------------------------------------------------------
@task
def concat_and_rename(dfs: List[pd.DataFrame]) -> pd.DataFrame:
    logger = get_run_logger()
    df_all = pd.concat(dfs, ignore_index=True)
    df_all = df_all.rename(columns=VARIABLES)
    logger.info(f"📊 Données concaténées: {df_all.shape[0]} lignes")
    return df_all


# -----------------------------------------------------------------------
# 3. Transformation (pivots éducation / sexe)
# -----------------------------------------------------------------------
@task
def transformation(df: pd.DataFrame) -> pd.DataFrame:
    """Transformer les données"""
    logger = get_run_logger()

    if df.empty:
        logger.warning("⚠️ DataFrame vide reçu")
        return df

    available_columns = list(df.columns)
    logger.info(f"📋 Colonnes disponibles: {available_columns}")

    desired_columns = [
        "city",
        "year",
        "median_rent",
        "population_total",
        "median_household_income",
        "total_male",
        "total_female",
        "bachelor",
        "master",
        "professional",
    ]

    columns_to_use = [col for col in desired_columns if col in available_columns]

    if not columns_to_use:
        logger.warning("⚠️ Aucune colonne attendue trouvée - retour des données brutes")
        return df

    logger.info(f"🔧 Colonnes sélectionnées: {columns_to_use}")
    df_work = df[columns_to_use].copy()

    # Pivot sur l'éducation
    education_cols = ["bachelor", "master", "professional"]
    education_present = [col for col in education_cols if col in df_work.columns]

    if education_present:
        id_vars = [col for col in df_work.columns if col not in education_cols]
        df_work = df_work.melt(
            id_vars=id_vars,
            value_vars=education_present,
            var_name="education",
            value_name="nbr_education",
        )
        logger.info(f"📊 Après pivot éducation: {df_work.shape}")

    # Pivot sur le sexe
    sex_cols = ["total_male", "total_female"]
    sex_present = [col for col in sex_cols if col in df_work.columns]

    if sex_present:
        id_vars = [col for col in df_work.columns if col not in sex_cols]
        df_work = df_work.melt(
            id_vars=id_vars,
            value_vars=sex_present,
            var_name="sexe",
            value_name="total_sexe",
        )
        logger.info(f"📊 Après pivot sexe: {df_work.shape}")

    logger.info(f"✅ Transformation terminée: {df_work.shape[0]} lignes finales")
    return df_work


# -----------------------------------------------------------------------
# 4. Chargement dans Supabase (via blocks Secret)
# -----------------------------------------------------------------------
@task
def charger(df: pd.DataFrame) -> None:
    """Charger les données dans Supabase"""
    logger = get_run_logger()

    logger.info(f"📥 DataFrame reçu dans charger(): {df.shape[0]} lignes, {df.shape[1]} colonnes")

    if df.empty:
        logger.warning("⚠️ DataFrame vide - rien à charger")
        return

    # Charger URL + clé depuis les blocks Prefect
    url_block = Secret.load("supabase-url")
    key_block = Secret.load("supabase-api-key")

    supabase_url = url_block.get()
    supabase_key = key_block.get()

    supabase = create_client(supabase_url, supabase_key)

    records = df.to_dict(orient="records")
    logger.info(f"🧾 Nombre d’enregistrements à insérer : {len(records)}")

    batch_size = 500
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            res = supabase.table("ville").insert(batch).execute()  # ou "villes" si c'est ta table
            logger.info(f"✅ Batch {i} OK, réponse: {res.data}")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l’insert du batch {i}: {e}")
            raise

    logger.info(f"💾 Chargement terminé: {len(records)} lignes insérées")
   

# -----------------------------------------------------------------------
# 5. Flow principal
# -----------------------------------------------------------------------
@flow(name="ETL Pipeline - US Census Data", retries=1, retry_delay_seconds=60)
def etl_pipeline():
    logger = get_run_logger()
    logger.info("🚀 Démarrage de la pipeline ETL")

    # Étape 1: Récupérer les données brutes (toutes villes x années)
    dfs: List[pd.DataFrame] = []
    for city in CITIES:
        for year in YEARS:
            df = fetch_city_year_data(city, year)
            dfs.append(df)

    # Étape 2: Concaténer et renommer
    df_brute = concat_and_rename(dfs)

    # Étape 3: Transformer
    df_transformee = transformation(df_brute)

    # Étape 4: Charger dans Supabase
    charger(df_transformee)

    logger.info("🎉 Pipeline ETL terminée avec succès!")


# -----------------------------------------------------------------------
# 6. Lancer toutes les 10 minutes
# -----------------------------------------------------------------------
if __name__ == "__main__":
    etl_pipeline.serve(
        name="ETL Pipeline - US Census Data",
        interval=timedelta(minutes=10),
    )