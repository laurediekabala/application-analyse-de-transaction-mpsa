import streamlit as st
import  pandas as pd
import plotly.express as pl
import polars as pol
import os
@st.cache_data
def dataset() :
    chemin =os.path.join(os.getcwd(),"MPSA.csv")
    try :
        if os.path.isfile(chemin) :
            df = pol.read_csv("mpsa.csv")
            df=df.with_columns((pol.col("step")%24).alias("heure"),abs(pol.col("newbalanceOrig")-(pol.col("oldbalanceOrg")-pol.col("amount"))).alias("erreursolde_org"),abs(pol.col("newbalanceDest")-(pol.col("oldbalanceDest")+pol.col("amount"))).alias("erreursolde_dest"),(pol.when((pol.col("oldbalanceOrg")>0)&(pol.col("newbalanceOrig")==0)).then(1).otherwise(0)).alias("videur"),(pol.when((pol.col("amount")>0)&(pol.col("newbalanceDest")==0)).then(1).otherwise(0)).alias("comptemulé"))
            return df
        else :
            st.warning("erreur lors du chargement",icon="🔥")
            return None
    except Exception :
            st.warning("erreur inattendue",icon="🔥")
@st.cache_data
def dataset() :
    chemin =os.path.join(os.getcwd(),"MPSA.csv")
    try :
        if os.path.isfile(chemin) :
            df = pol.read_csv("mpsa.csv")
            df=df.with_columns((pol.col("step")%24).alias("heure"),abs(pol.col("newbalanceOrig")-(pol.col("oldbalanceOrg")-pol.col("amount"))).alias("erreursolde_org"),abs(pol.col("newbalanceDest")-(pol.col("oldbalanceDest")+pol.col("amount"))).alias("erreursolde_dest"),(pol.when((pol.col("oldbalanceOrg")>0)&(pol.col("newbalanceOrig")==0)).then(1).otherwise(0)).alias("videur"),(pol.when((pol.col("amount")>0)&(pol.col("newbalanceDest")==0)).then(1).otherwise(0)).alias("comptemulé"))
            return df
        else :
            st.warning("erreur lors du chargement",icon="🔥")
            return None
    except Exception :
            st.warning("erreur inattendue",icon="🔥")
@st.cache_data
def dataset() :
    chemin =os.path.join(os.getcwd(),"data.csv")
    try :
        if os.path.isfile(chemin) :
            
                    df=pol.read_csv(chemin)
                    return df
        else :
            st.warning("erreur lors du chargement",icon="🔥")
            return None
    except Exception :
            st.warning("erreur inattendue",icon="🔥")


    
