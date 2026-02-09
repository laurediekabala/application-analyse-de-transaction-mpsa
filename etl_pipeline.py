from prefect import flow, task
from prefect.logging import get_run_logger
from prefect_email import EmailServerCredentials, email_send_message
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import timedelta

# Configuration
CONFIG = {
    "server": "localhost",
    "database": "finance",
    "username": "lauredie",
    "password": "lauredie",
    "driver": "ODBC Driver 17 for SQL Server",
    "email_to": "laurediekabala@gmail.com"
}

SMTP_CREDENTIALS_BLOCK = "gmail-credentials"

@task(retries=3, retry_delay_seconds=10)
def source(source: str) -> pd.DataFrame:
    logger = get_run_logger()
    logger.info(f"Extraction des données depuis {source}")
    try:
        data = pd.read_csv(source)
        logger.info(f"✅ Extraction réussie, {len(data)} lignes extraites et {len(data.columns)} colonnes.")
        return data
    except Exception as e:
        logger.error(f"❌ Échec de l'extraction des données: {e}")
        raise

@task(retries=2, retry_delay_seconds=5, cache_expiration=timedelta(hours=1))
def transformer(df: pd.DataFrame) -> pd.DataFrame:
    logger = get_run_logger()
    if df.empty:
        logger.warning("⚠️ DataFrame vide reçu")
        return df
    
    available_columns = list(df.columns)
    logger.info(f"📋 Colonnes disponibles: {available_columns}")
    
    desired_columns = [
        "city", "year", "median_rent", "population_total",
        "median_household_income", "total_male", "total_female",
        "bachelor", "master", "professional"]
    
    columns_to_use = [col for col in desired_columns if col in available_columns]
    if not columns_to_use:
        logger.warning("⚠️ Aucune colonne attendue trouvée - retour des données brutes")
        return df
    
    logger.info(f"🔧 Colonnes sélectionnées: {columns_to_use}")
    df_work = df[columns_to_use].copy()
    
    sex_cols = ["total_male", "total_female"]
    sex_present = [col for col in sex_cols if col in df_work.columns]
    
    if sex_present:
        id_vars = [col for col in df_work.columns if col not in sex_cols]
        df_work = df_work.melt(
            id_vars=id_vars,
            value_vars=sex_present,
            var_name="sexe",
            value_name="total_sexe"
        )
        logger.info(f"📊 Après pivot sexe: {df_work.shape}")
    
    education_cols = ["bachelor", "master", "professional"]
    education_present = [col for col in education_cols if col in df_work.columns]
    
    if education_present:
        id_vars = [col for col in df_work.columns if col not in education_cols]
        df_work = df_work.melt(
            id_vars=id_vars,
            value_vars=education_present,
            var_name="education",
            value_name="nbr_education"
        )
        logger.info(f"📊 Après pivot éducation: {df_work.shape}")
    
    df_work.insert(0, 'id', range(1, len(df_work) + 1))
    logger.info(f"✅ Clé primaire 'id' ajoutée")
    logger.info(f"✅ Transformation terminée: {df_work.shape[0]} lignes finales")
    return df_work

@task(retries=3, retry_delay_seconds=10)
def charger(df: pd.DataFrame) -> None:
    logger = get_run_logger()
    if df.empty:
        logger.warning("⚠️ DataFrame vide - rien à charger")
        raise ValueError("DataFrame vide")
    
    try:
        conn_str = (
            f"mssql+pyodbc://{CONFIG['username']}:{CONFIG['password']}@"
            f"{CONFIG['server']}/{CONFIG['database']}?driver={CONFIG['driver'].replace(' ', '+')}"
        )
        engine = create_engine(conn_str)
        
        with engine.connect() as connection:
            df.to_sql("data", con=connection, if_exists="replace", index=False)
            logger.info(f"✅ Chargement réussi: {df.shape[0]} lignes insérées.")
            
            try:
                connection.execute(text("ALTER TABLE data ADD CONSTRAINT pk_data_id PRIMARY KEY (id)"))
                logger.info("✅ Clé primaire créée sur la colonne 'id'")
            except Exception as e:
                logger.warning(f"⚠️ Clé primaire déjà existe ou erreur: {e}")
            
            try:
                connection.execute(text("CREATE NONCLUSTERED INDEX idx_data_id ON data(id)"))
                logger.info("✅ Index créé sur la clé primaire 'id'")
            except Exception as e:
                logger.warning(f"⚠️ Index déjà existe ou erreur: {e}")
            
            connection.commit()

    except Exception as e:
        logger.error(f"❌ Échec du chargement des données: {e}")
        raise

@flow(name="etl-pipeline-10min", log_prints=True)
def pipeline_etl(source_path: str = "acs_selected_cities_brut.csv"):
    """Orchestre l'extraction, transformation et chargement des données"""
    logger = get_run_logger()
    
    # ✅ Charge le bloc email UNE SEULE FOIS
    email_block = EmailServerCredentials.load(SMTP_CREDENTIALS_BLOCK)
    
    try:
        logger.info("🚀 Démarrage du pipeline ETL")
        
        # Exécution du pipeline
        df_source = source(source_path)
        df_transformed = transformer(df_source)
        charger(df_transformed)
        
        logger.info("✅ Pipeline terminé avec succès!")
        
        # ✅ EMAIL DE SUCCÈS - Laisse planter si ça échoue (tu veux savoir)
        email_send_message(
            email_server_credentials=email_block,
            subject=f"✅ ETL Succès - {source_path}",
            msg=f"Pipeline terminé avec succès.\n\nLignes chargées: {df_transformed.shape[0]}\nSource: {source_path}",
            email_to=CONFIG["email_to"]
        )
        
    except Exception as e:
        logger.error(f"❌ Pipeline échoué: {e}")
        
        # ✅ EMAIL D'ÉCHEC - Laisse planter après envoi pour marquer le flow Failed
        email_send_message(
            email_server_credentials=email_block,
            subject=f"❌ ETL Échec - {source_path}",
            msg=f"Le pipeline a échoué.\n\nErreur: {str(e)}\n\nVérifiez les logs dans l'UI Prefect.",
            email_to=CONFIG["email_to"]
        )
        raise  # ❌ CRITIQUE : Re-lève l'exception pour que Prefect voie l'échec

# ✅ DÉPLOIEMENT LOCAL ROBUSTE
def main():
    try:
        pipeline_etl.serve(
            name="etl-pipeline-10min",
            interval=timedelta(minutes=10),
        )
    except Exception as e:
        # 🚨 Si le serveur lui-même crash (bloc introuvable, etc.)
        logger = get_run_logger()
        logger.critical(f"🚨 CRASH DU SERVEUR ETL: {e}")
        
        # Email de dernier recours (mode dégradé)
        try:
            import smtplib
            from email.mime.text import MIMEText
            
            msg = MIMEText(f"Le serveur ETL ne démarre pas:\n\n{str(e)}")
            msg['Subject'] = "🚨 ETL Serveur Crash"
            msg['From'] = "prefect-etl@local"
            msg['To'] = CONFIG["email_to"]
            
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()
            server.login("ton.email@gmail.com", "TON_MDP_APPLICATION")
            server.send_message(msg)
            server.quit()
        except:
            pass  # Si même ça échoue, on peut rien faire
        
        raise  # Laisse Python planter pour que tu voies l'erreur

if __name__ == "__main__":
    main()