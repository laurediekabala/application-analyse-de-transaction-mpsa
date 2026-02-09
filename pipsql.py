"""
Pipeline ETL SQL Server - Prefect 3.6.4
Fichier: pipeline_sqlserver.py
"""

from prefect import flow, task
from prefect.logging import get_run_logger
from prefect_email import EmailServerCredentials, email_send_message
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import timedelta

# =============================================================
# CONFIGURATION
# =============================================================
SMTP_CREDENTIALS_BLOCK = "gmail-credentials"

CONFIG = {
    "server": "localhost",
    "database": "finance",
    "username": "lauredie",
    "password": "lauredie",
    "driver": "ODBC Driver 17 for SQL Server",
    "table_source": "ville",
    "table_destination": "ville_etl",
    "email_to": "laurediekabala@gmail.com"
}


# =============================================================
# FONCTION UTILITAIRE
# =============================================================
def get_engine():
    """Créer l'engine SQLAlchemy"""
    connection_string = (
        f"mssql+pyodbc://{CONFIG['username']}:{CONFIG['password']}@"
        f"{CONFIG['server']}/{CONFIG['database']}?driver={CONFIG['driver']}"
    )
    return create_engine(connection_string)


# =============================================================
# TÂCHES PREFECT 3.6.4
# =============================================================

@task(retries=3, retry_delay_seconds=5, log_prints=True)
def send_email_notification(subject: str, msg: str, email_to: str) -> bool:
    """Envoyer une notification par email"""
    logger = get_run_logger()
    try:
        email_server_credentials = EmailServerCredentials.load(SMTP_CREDENTIALS_BLOCK)
        email_send_message(
            email_server_credentials=email_server_credentials,
            subject=subject,
            msg=msg,
            email_to="laurediekabala@gmail.com"
        )
        logger.info(f"✅ Email envoyé à {email_to}")
        return True
    except Exception as e:
        logger.warning(f"⚠️ Échec envoi email: {e}")
        return False


@task(retries=3, retry_delay_seconds=5, log_prints=True)
def check_source_table_exists() -> bool:
    """Vérifier que la table source existe"""
    logger = get_run_logger()
    engine = get_engine()
    table_source = CONFIG["table_source"]
    
    try:
        with engine.connect() as conn:
            query = text("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_NAME = :table_name AND TABLE_TYPE = 'BASE TABLE'
            """)
            result = conn.execute(query, {"table_name": table_source})
            
            if result.fetchone() is not None:
                logger.info(f"✅ Table source '{table_source}' trouvée")
                return True
            else:
                # Lister les tables disponibles
                all_tables_query = text(
                    "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'"
                )
                all_tables = conn.execute(all_tables_query)
                available = [row[0] for row in all_tables]
                
                error_msg = f"Table '{table_source}' introuvable. Tables disponibles: {available}"
                logger.error(f"❌ {error_msg}")
                raise ValueError(error_msg)
    finally:
        engine.dispose()


@task(retries=3, retry_delay_seconds=5, log_prints=True)
def drop_destination_table() -> None:
    """Supprimer la table de destination si elle existe"""
    logger = get_run_logger()
    engine = get_engine()
    table_dest = CONFIG["table_destination"]
    
    try:
        with engine.connect() as conn:
            drop_query = text(
                f"IF OBJECT_ID(N'{table_dest}', N'U') IS NOT NULL DROP TABLE [{table_dest}]"
            )
            conn.execute(drop_query)
            conn.commit()
        logger.info(f"✅ Table destination '{table_dest}' prête")
    finally:
        engine.dispose()


@task(retries=3, retry_delay_seconds=5, log_prints=True)
def extract_data() -> pd.DataFrame:
    """Extraire les données de la table source"""
    logger = get_run_logger()
    engine = get_engine()
    table_source = CONFIG["table_source"]
    
    try:
        query = f"SELECT * FROM [{table_source}]"
        df = pd.read_sql(query, con=engine)
        
        logger.info(f"✅ Extraction réussie: {df.shape[0]} lignes, {df.shape[1]} colonnes")
        logger.info(f"📋 Colonnes: {list(df.columns)}")
        return df
    finally:
        engine.dispose()


@task(retries=3, retry_delay_seconds=5, log_prints=True)
def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """Transformer les données"""
    logger = get_run_logger()
    
    if df.empty:
        logger.warning("⚠️ DataFrame vide reçu")
        return df
    
    available_columns = list(df.columns)
    logger.info(f"📋 Colonnes disponibles: {available_columns}")
    
    # Colonnes souhaitées pour la transformation
    desired_columns = [
        "city", "year", "median_rent", "population_total",
        "median_household_income", "total_male", "total_female",
        "bachelor", "master", "professional"
    ]
    
    # Filtrer les colonnes existantes
    columns_to_use = [col for col in desired_columns if col in available_columns]
    
    if not columns_to_use:
        logger.warning("⚠️ Aucune colonne attendue trouvée - retour des données brutes")
        return df
    
    logger.info(f"🔧 Colonnes sélectionnées: {columns_to_use}")
    df_work = df[columns_to_use].copy()
    
    # Transformation 1: Pivot sur l'éducation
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
    
    # Transformation 2: Pivot sur le sexe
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
    
    logger.info(f"✅ Transformation terminée: {df_work.shape[0]} lignes finales")
    return df_work


@task(retries=3, retry_delay_seconds=5, log_prints=True)
def load_data(df: pd.DataFrame) -> int:
    """Charger les données dans la table destination"""
    logger = get_run_logger()
    engine = get_engine()
    table_dest = CONFIG["table_destination"]
    
    try:
        # Chargement
        df.to_sql(table_dest, con=engine, if_exists="replace", index=False)
        
        # Vérification du nombre d'enregistrements
        with engine.connect() as conn:
            count_query = text(f"SELECT COUNT(*) FROM [{table_dest}]")
            result = conn.execute(count_query)
            count = result.scalar()
        
        logger.info(f"✅ Chargement réussi: {count} enregistrements dans '{table_dest}'")
        return count
    finally:
        engine.dispose()


# =============================================================
# FLOW PRINCIPAL - PREFECT 3.6.4
# =============================================================

@flow(name="Pipeline-ETL-SQLServer", log_prints=True, retries=2, retry_delay_seconds=60)
def pipeline_etl() -> dict:
    """
    Flow ETL Principal - SQL Server
    Compatible Prefect 3.6.4
    """
    logger = get_run_logger()
    
    logger.info("=" * 60)
    logger.info("🚀 DÉMARRAGE DU PIPELINE ETL - PREFECT 3.6.4")
    logger.info(f"📁 SOURCE: {CONFIG['table_source']}")
    logger.info(f"📁 DESTINATION: {CONFIG['table_destination']}")
    logger.info("=" * 60)
    
    try:
        # Étape 1: Vérification de la table source
        logger.info("📍 Étape 1/5: Vérification table source...")
        check_source_table_exists()
        
        # Étape 2: Préparation de la destination
        logger.info("📍 Étape 2/5: Préparation table destination...")
        drop_destination_table()
        
        # Étape 3: Extraction des données
        logger.info("📍 Étape 3/5: Extraction des données...")
        df_raw = extract_data()
        
        # Étape 4: Transformation
        logger.info("📍 Étape 4/5: Transformation des données...")
        df_transformed = transform_data(df_raw)
        
        # Étape 5: Chargement
        logger.info("📍 Étape 5/5: Chargement des données...")
        record_count = load_data(df_transformed)
        
        # Résultat succès
        logger.info("=" * 60)
        logger.info("✅ PIPELINE TERMINÉ AVEC SUCCÈS!")
        logger.info(f"📊 {record_count} enregistrements chargés")
        logger.info("=" * 60)
        
        # Notification email de succès
        send_email_notification(
            subject="✅ Pipeline ETL SQL Server - SUCCÈS",
            msg=f"""
🎉 Pipeline ETL terminé avec succès!

📊 Résumé:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Source: {CONFIG['table_source']}
• Destination: {CONFIG['table_destination']}  
• Enregistrements: {record_count}
• Statut: ✅ Succès
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Cordialement,
Prefect 3.6.4 Pipeline
            """,
            email_to=CONFIG["email_to"]
        )
        
        return {
            "status": "success",
            "records_loaded": record_count,
            "source": CONFIG["table_source"],
            "destination": CONFIG["table_destination"]
        }
        
    except Exception as e:
        error_msg = str(e)
        logger.error("=" * 60)
        logger.error(f"❌ PIPELINE ÉCHOUÉ: {error_msg}")
        logger.error("=" * 60)
        
        # Notification email d'échec
        send_email_notification(
            subject="❌ Pipeline ETL SQL Server - ÉCHEC",
            msg=f"""
⚠️ Le pipeline ETL a échoué!

❌ Erreur:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{error_msg}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 Configuration:
• Source: {CONFIG['table_source']}
• Destination: {CONFIG['table_destination']}

Veuillez vérifier les logs Prefect.
            """,
            email_to=CONFIG["email_to"]
        )
        raise


# =============================================================
# DÉPLOIEMENT ET EXÉCUTION AUTOMATIQUE - PREFECT 3.6.4
# =============================================================

if __name__ == "__main__":
    import sys
    
    print("=" * 70)
    print("🚀 PIPELINE ETL SQL SERVER - PREFECT 3.6.4")
    print("=" * 70)
    print(f"📁 Table source (protégée): {CONFIG['table_source']}")
    print(f"📁 Table destination: {CONFIG['table_destination']}")
    print("=" * 70)
    
    # Vérifier les arguments
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    else:
        mode = "run"  # Mode par défaut
    
    if mode == "run":
        # =====================================================
        # MODE 1: EXÉCUTION DIRECTE (une seule fois)
        # =====================================================
        print("\n🔄 MODE: Exécution directe unique")
        print("-" * 50)
        
        try:
            result = pipeline_etl()
            print("\n" + "=" * 70)
            print("✅ EXÉCUTION TERMINÉE AVEC SUCCÈS!")
            print(f"📊 Résultat: {result}")
            print("=" * 70)
        except Exception as e:
            print(f"\n❌ ERREUR: {e}")
            sys.exit(1)
    
    elif mode == "serve":
        # =====================================================
        # MODE 2: DÉPLOIEMENT LOCAL AVEC PLANIFICATION
        # Utilise flow.serve() - RECOMMANDÉ POUR PREFECT 3.6.4
        # =====================================================
        print("\n🔄 MODE: Déploiement local avec serve()")
        print("-" * 50)
        print("📅 Le pipeline s'exécutera toutes les 5 minutes")
        print("🛑 Appuyez sur Ctrl+C pour arrêter")
        print("-" * 50)
        
        # Déploiement et exécution automatique
        pipeline_etl.serve(
            name="pipeline-etl-sqlserver-local",
            tags=["etl", "sqlserver", "local"],
            interval=300,  # Toutes les 5 minutes (en secondes)
            # Alternatives de planification:
            # cron="*/5 * * * *",  # Cron: toutes les 5 minutes
            # rrule="FREQ=HOURLY",  # Toutes les heures
        )
    
    elif mode == "serve-once":
        # =====================================================
        # MODE 3: DÉPLOIEMENT LOCAL SANS PLANIFICATION AUTO
        # Attend les déclenchements manuels via l'UI
        # =====================================================
        print("\n🔄 MODE: Déploiement local (déclenchement manuel)")
        print("-" * 50)
        print("🖥️  Accédez à http://localhost:4200 pour déclencher")
        print("🛑 Appuyez sur Ctrl+C pour arrêter")
        print("-" * 50)
        
        pipeline_etl.serve(
            name="pipeline-etl-sqlserver-manual",
            tags=["etl", "sqlserver", "manual"],
        )
    
    elif mode == "deploy":
        # =====================================================
        # MODE 4: DÉPLOIEMENT AVEC WORK POOL
        # Pour production avec workers séparés
        # =====================================================
        print("\n🔄 MODE: Déploiement avec work pool")
        print("-" * 50)
        
        pipeline_etl.deploy(
            name="pipeline-etl-sqlserver-prod",
            work_pool_name="default-agent-pool",
            tags=["etl", "sqlserver", "production"],
            cron="0 */2 * * *",  # Toutes les 2 heures
        )
        print("✅ Déploiement créé! Démarrez un worker avec:")
        print('   prefect worker start --pool "default-agent-pool"')
    
    else:
        # =====================================================
        # AIDE
        # =====================================================
        print("\n📋 MODES D'EXÉCUTION DISPONIBLES:")
        print("-" * 50)
        print("  python pipeline_sqlserver.py run        # Exécution unique")
        print("  python pipeline_sqlserver.py serve      # Déploiement local + planification auto")
        print("  python pipeline_sqlserver.py serve-once # Déploiement local sans planification")
        print("  python pipeline_sqlserver.py deploy     # Déploiement avec work pool")
        print("-" * 50)