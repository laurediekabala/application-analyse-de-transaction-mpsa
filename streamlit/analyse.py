"""Module d'analyse approfondie pour la détection de fraude"""

import polars as pol
import plotly.graph_objects as go
import streamlit as st
from config import COLORS, CHART_COLORS, metric_card, section_title


# Couleurs pour les catégories isFraud
FRAUD_COLORS = {
    "non fraude": COLORS["success"],
    "fraude": COLORS["danger"],
}

# Couleurs pour videur et comptemule
STATUS_COLORS = {
    "normal": COLORS["success"],
    "attention": COLORS["danger"],
}


def chart_layout(title="", height=400):
    """Layout professionnel pour les graphiques"""
    return {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"color": "#FFF", "family": "Inter", "size": 12},
        "title": {
            "text": title,
            "font": {"size": 16, "color": COLORS["accent"]},
            "x": 0.5,
            "xanchor": "center"
        },
        "xaxis": {
            "gridcolor": "rgba(255,255,255,0.1)",
            "tickfont": {"color": "#FFF"},
            "title_font": {"color": COLORS["accent"]}
        },
        "yaxis": {
            "gridcolor": "rgba(255,255,255,0.1)",
            "tickfont": {"color": "#FFF"},
            "title_font": {"color": COLORS["accent"]}
        },
        "legend": {
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"color": "#FFF"},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "center",
            "x": 0.5
        },
        "margin": {"t": 80, "b": 60, "l": 60, "r": 40},
        "height": height,
    }


@st.cache_data(show_spinner=False)
def filtration(_data):
    """Filtre les données pour TRANSFER et CASH_OUT uniquement"""
    return _data.filter(pol.col("type").is_in(["TRANSFER", "CASH_OUT"]))


@st.cache_data(show_spinner=False)
def graph_heure(_data, text):
    """Graphique des transactions par heure (0H à 23H)"""
    heure = (
        _data
        .group_by(["heure", "isFraud"])
        .agg(pol.count().alias("nombre"))
        .sort("heure")
        .to_pandas()
    )
    
    fig = go.Figure()
    
    for fraud_val in ["non fraude", "fraude"]:
        df_filtered = heure[heure["isFraud"] == fraud_val]
        if not df_filtered.empty:
            fig.add_trace(go.Bar(
                name=fraud_val.capitalize(),
                x=df_filtered["heure"],
                y=df_filtered["nombre"],
                marker_color=FRAUD_COLORS[fraud_val],
                hovertemplate=f"<b>{fraud_val.capitalize()}</b><br>Heure: %{{x}}<br>Nombre: %{{y:,.0f}}<extra></extra>"
            ))
    
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#FFF", "family": "Inter", "size": 12},
        title={
            "text": f"📊 Transactions par Heure - {text}",
            "font": {"size": 16, "color": COLORS["accent"]},
            "x": 0.5
        },
        xaxis={
            "gridcolor": "rgba(255,255,255,0.1)",
            "tickfont": {"color": "#FFF"},
            "title": "Heure de la journée",
            "title_font": {"color": COLORS["accent"]},
            "categoryorder": "array",
            "categoryarray": [f"{i}H" for i in range(24)]
        },
        yaxis={
            "gridcolor": "rgba(255,255,255,0.1)",
            "tickfont": {"color": "#FFF"},
            "title": "Nombre de transactions",
            "title_font": {"color": COLORS["accent"]}
        },
        legend={
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"color": "#FFF"},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "center",
            "x": 0.5
        },
        barmode="group",
        bargap=0.15,
        bargroupgap=0.1,
        height=400,
        margin={"t": 80, "b": 60, "l": 60, "r": 40}
    )
    
    return fig


@st.cache_data(show_spinner=False)
def graphique_pie(_data, text):
    """Graphique circulaire des types de transactions"""
    df = (
        _data
        .group_by("type")
        .agg(pol.count().alias("nombre"))
        .sort("nombre", descending=True)
        .to_pandas()
    )
    
    fig = go.Figure(go.Pie(
        labels=df["type"],
        values=df["nombre"],
        hole=0.45,
        marker=dict(
            colors=[COLORS["accent"], COLORS["warning"]],
            line=dict(color="#1E1E1E", width=2)
        ),
        textinfo="label+percent",
        textfont=dict(size=13, color="#FFF"),
        hovertemplate="<b>%{label}</b><br>Nombre: %{value:,.0f}<br>%{percent}<extra></extra>"
    ))
    
    fig.update_layout(
        **chart_layout(f"🔄 Répartition par Type - {text}", height=380),
        showlegend=False
    )
    
    return fig


@st.cache_data(show_spinner=False)
def solde_erreur_org(_data, text):
    """Graphique de l'erreur de solde côté émetteur"""
    solde = (
        _data
        .group_by("isFraud")
        .agg(pol.col("erreursolde_org").mean().alias("moyenne_erreur"))
        .to_pandas()
    )
    
    colors = [FRAUD_COLORS.get(val, COLORS["accent"]) for val in solde["isFraud"]]
    labels = [val.capitalize() for val in solde["isFraud"]]
    
    fig = go.Figure(go.Bar(
        x=labels,
        y=solde["moyenne_erreur"],
        marker=dict(
            color=colors,
            line=dict(color=COLORS["accent"], width=1.5)
        ),
        text=solde["moyenne_erreur"].apply(lambda x: f"{x:,.0f}"),
        textposition="outside",
        textfont=dict(color=COLORS["accent"], size=12),
        hovertemplate="<b>%{x}</b><br>Erreur moyenne: %{y:,.2f}<extra></extra>"
    ))
    
    fig.update_layout(
        **chart_layout(f"⚠️ Erreur Solde Émetteur - {text}"),
        xaxis_title="Type de Transaction",
        yaxis_title="Erreur Moyenne"
    )
    
    return fig


@st.cache_data(show_spinner=False)
def solde_erreur_dest(_data, text):
    """Graphique de l'erreur de solde côté destinataire"""
    solde = (
        _data
        .group_by("isFraud")
        .agg(pol.col("erreursolde_dest").mean().alias("moyenne_erreur"))
        .to_pandas()
    )
    
    colors = [FRAUD_COLORS.get(val, COLORS["accent"]) for val in solde["isFraud"]]
    labels = [val.capitalize() for val in solde["isFraud"]]
    
    fig = go.Figure(go.Bar(
        x=labels,
        y=solde["moyenne_erreur"],
        marker=dict(
            color=colors,
            line=dict(color=COLORS["accent"], width=1.5)
        ),
        text=solde["moyenne_erreur"].apply(lambda x: f"{x:,.0f}"),
        textposition="outside",
        textfont=dict(color=COLORS["accent"], size=12),
        hovertemplate="<b>%{x}</b><br>Erreur moyenne: %{y:,.2f}<extra></extra>"
    ))
    
    fig.update_layout(
        **chart_layout(f"⚠️ Erreur Solde Destinataire - {text}"),
        xaxis_title="Type de Transaction",
        yaxis_title="Erreur Moyenne"
    )
    
    return fig


@st.cache_data(show_spinner=False)
def compte_videur(_data, text):
    """Graphique des comptes videurs (catégories: normal, attention)"""
    df = (
        _data
        .group_by(["isFraud", "videur"])
        .agg(pol.count().alias("nombre"))
        .to_pandas()
    )
    
    fig = go.Figure()
    
    for fraud_val in ["non fraude", "fraude"]:
        df_filtered = df[df["isFraud"] == fraud_val]
        if not df_filtered.empty:
            x_labels = [str(v).capitalize() for v in df_filtered["videur"]]
            
            fig.add_trace(go.Bar(
                name=fraud_val.capitalize(),
                x=x_labels,
                y=df_filtered["nombre"],
                marker_color=FRAUD_COLORS[fraud_val],
                text=df_filtered["nombre"].apply(lambda x: f"{x:,.0f}"),
                textposition="outside",
                textfont=dict(size=11),
                hovertemplate=f"<b>{fraud_val.capitalize()}</b><br>État: %{{x}}<br>Nombre: %{{y:,.0f}}<extra></extra>"
            ))
    
    fig.update_layout(
        **chart_layout(f"🏦 Comptes Videurs - {text}"),
        barmode="group",
        xaxis_title="État du Compte",
        yaxis_title="Nombre de transactions"
    )
    
    return fig


@st.cache_data(show_spinner=False)
def compte_mule(_data, text):
    """Graphique des comptes mulets (catégories: normal, attention)"""
    col_name = "comptemulé" if "comptemulé" in _data.columns else "comptemule"
    
    df = (
        _data
        .group_by(["isFraud", col_name])
        .agg(pol.count().alias("nombre"))
        .to_pandas()
    )
    
    fig = go.Figure()
    
    for fraud_val in ["non fraude", "fraude"]:
        df_filtered = df[df["isFraud"] == fraud_val]
        if not df_filtered.empty:
            x_labels = [str(v).capitalize() for v in df_filtered[col_name]]
            
            fig.add_trace(go.Bar(
                name=fraud_val.capitalize(),
                x=x_labels,
                y=df_filtered["nombre"],
                marker_color=FRAUD_COLORS[fraud_val],
                text=df_filtered["nombre"].apply(lambda x: f"{x:,.0f}"),
                textposition="outside",
                textfont=dict(size=11),
                hovertemplate=f"<b>{fraud_val.capitalize()}</b><br>État: %{{x}}<br>Nombre: %{{y:,.0f}}<extra></extra>"
            ))
    
    fig.update_layout(
        **chart_layout(f"🎭 Comptes Mulets - {text}"),
        barmode="group",
        xaxis_title="État du Compte",
        yaxis_title="Nombre de transactions"
    )
    
    return fig


def show_metrics(data, text):
    """Affiche les métriques principales"""
    
    count = len(data)
    mean_amount = data["amount"].mean()
    median_amount = data["amount"].median()
    max_amount = data["amount"].max()
    min_amount = data["amount"].min()
    std_amount = data["amount"].std()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(
            metric_card(f"Nombre de {text}", f"{count:,.0f}"),
            unsafe_allow_html=True
        )
    
    with col2:
        st.markdown(
            metric_card("Moyenne Montant", f"{mean_amount:,.0f}", "success"),
            unsafe_allow_html=True
        )
    
    with col3:
        st.markdown(
            metric_card("Médiane Montant", f"{median_amount:,.0f}", "info"),
            unsafe_allow_html=True
        )
    
    col4, col5, col6 = st.columns(3)
    
    with col4:
        st.markdown(
            metric_card("Max Montant", f"{max_amount:,.0f}", "danger"),
            unsafe_allow_html=True
        )
    
    with col5:
        st.markdown(
            metric_card("Min Montant", f"{min_amount:,.0f}", "warning"),
            unsafe_allow_html=True
        )
    
    with col6:
        st.markdown(
            metric_card("Écart-type", f"{std_amount:,.0f}", "info"),
            unsafe_allow_html=True
        )


def get_text_label(multiselect):
    """Détermine le texte à afficher selon la sélection"""
    if not multiselect:
        return "Aucune sélection"
    elif "fraude" in multiselect and "non fraude" in multiselect:
        return "Toutes transactions"
    elif "non fraude" in multiselect:
        return "Transactions normales"
    elif "fraude" in multiselect:
        return "Transactions frauduleuses"
    else:
        return "Transactions sélectionnées"


def affichage(data):
    """Interface principale pour l'analyse approfondie de fraude"""
    
    option = data["isFraud"].unique().to_list()
    
    with st.sidebar:
        st.markdown("### 🔍 Filtres d'Analyse")
        st.markdown("---")
        
        multiselect = st.multiselect(
            "Type de transaction",
            options=option,
            default=option,
            format_func=lambda x: str(x).capitalize(),
            key="isfraud"
        )
        
        st.markdown("---")
        st.markdown("### 📋 Légende")
        st.markdown(f"""
        <div style="padding: 10px; border-radius: 8px; background: rgba(0,0,0,0.2);">
            <p style="color: {COLORS['success']}; margin: 5px 0;">● Non Fraude</p>
            <p style="color: {COLORS['danger']}; margin: 5px 0;">● Fraude</p>
        </div>
        """, unsafe_allow_html=True)
    
    if not multiselect:
        st.warning("⚠️ Veuillez sélectionner au moins un type de transaction.")
        return
    
    df = data.filter(pol.col("isFraud").is_in(multiselect))
    text = get_text_label(multiselect)
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    show_metrics(df, text)
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    df_filtered = filtration(df)
    
    if len(df_filtered) == 0:
        st.warning("⚠️ Aucune donnée disponible pour TRANSFER et CASH_OUT.")
        return
    
    st.markdown(section_title("Analyse Temporelle et Distribution"), unsafe_allow_html=True)
    
    col8, col9 = st.columns([2, 1])
    
    with col8:
        st.plotly_chart(graph_heure(df_filtered, text), use_container_width=True)
    
    with col9:
        st.plotly_chart(graphique_pie(df_filtered, text), use_container_width=True)
    
    st.markdown(section_title("Analyse des Erreurs de Solde"), unsafe_allow_html=True)
    
    col10, col11 = st.columns(2)
    
    with col10:
        st.plotly_chart(solde_erreur_org(df_filtered, text), use_container_width=True)
    
    with col11:
        st.plotly_chart(solde_erreur_dest(df_filtered, text), use_container_width=True)
    
    st.markdown(section_title("Analyse des Comptes Suspects"), unsafe_allow_html=True)
    
    col12, col13 = st.columns(2)
    
    with col12:
        st.plotly_chart(compte_videur(df_filtered, text), use_container_width=True)
    
    with col13:
        st.plotly_chart(compte_mule(df_filtered, text), use_container_width=True)