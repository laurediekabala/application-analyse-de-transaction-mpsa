"""Module d'analyse des transactions"""

import polars as pol
import plotly.graph_objects as go
import streamlit as st
from config import COLORS, CHART_COLORS, metric_card, section_title

ORDER_CONFIG = {"Plus élevé": True, "Plus faible": False}


def chart_layout(title="", show_legend=True, legend_pos=None):
    """Layout de base pour les graphiques"""
    layout = {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"color": "#FFF", "family": "Inter"},
        "title": {"text": title, "font": {"size": 16, "color": COLORS["accent"]}, "x": 0.5},
        "xaxis": {"gridcolor": "rgba(255,255,255,0.1)", "tickfont": {"color": "#FFF"}},
        "yaxis": {"gridcolor": "rgba(255,255,255,0.1)", "tickfont": {"color": "#FFF"}},
        "margin": {"t": 60, "b": 40, "l": 40, "r": 40},
        "showlegend": show_legend,
    }
    
    if legend_pos:
        layout["legend"] = legend_pos
    else:
        layout["legend"] = {"bgcolor": "rgba(0,0,0,0)", "font": {"color": "#FFF"}}
    
    return layout


@st.cache_data(show_spinner=False)
def pie_chart(_data):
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
        hole=0.4,
        marker=dict(colors=CHART_COLORS),
        textinfo="label+percent",
        textfont=dict(size=12, color="#FFF"),
        hovertemplate="<b>%{label}</b><br>Nombre: %{value:,.0f}<br>%{percent}<extra></extra>"
    ))
    
    fig.update_layout(
        **chart_layout(
            title="Répartition des Types",
            show_legend=True,
            legend_pos=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02, font=dict(color="#FFF"))
        ),
        height=400
    )
    
    return fig


@st.cache_data(show_spinner=False)
def bar_chart_amount(_data):
    """Graphique en barres des montants par type"""
    df = (
        _data
        .group_by("type")
        .agg(pol.col("amount").sum().alias("montant"))
        .sort("montant", descending=True)
        .to_pandas()
    )
    
    fig = go.Figure(go.Bar(
        x=df["type"],
        y=df["montant"],
        marker=dict(color=CHART_COLORS[:len(df)], line=dict(color=COLORS["accent"], width=1)),
        text=df["montant"].apply(lambda x: f"{x/1e6:.1f}M"),
        textposition="outside",
        textfont=dict(color=COLORS["accent"]),
        hovertemplate="<b>%{x}</b><br>Montant: %{y:,.0f}<extra></extra>"
    ))
    
    fig.update_layout(
        **chart_layout("Montant Total par Type", show_legend=False),
        xaxis_title="Type",
        yaxis_title="Montant",
        height=400,
        bargap=0.3
    )
    
    return fig


@st.cache_data(show_spinner=False)
def sender_charts(_data, top_n, desc):
    """Graphiques pour les émetteurs"""
    
    # Nombre de transactions
    df1 = (
        _data
        .group_by("nameOrig")
        .agg(pol.count().alias("n"))
        .sort("n", descending=desc)
        .head(top_n)
        .to_pandas()
    )
    
    txt = "plus actifs" if desc else "moins actifs"
    
    fig1 = go.Figure(go.Bar(
        x=df1["nameOrig"],
        y=df1["n"],
        marker=dict(color=CHART_COLORS[0], line=dict(color=COLORS["accent"], width=1)),
        hovertemplate="<b>%{x}</b><br>Transactions: %{y:,.0f}<extra></extra>"
    ))
    
    fig1.update_layout(
        **chart_layout(f"Top {top_n} Émetteurs {txt}", show_legend=False),
        height=350,
        xaxis_tickangle=-45
    )
    
    # Montants
    df2 = (
        _data
        .group_by("nameOrig")
        .agg(pol.col("amount").sum().alias("m"))
        .sort("m", descending=desc)
        .head(top_n)
        .to_pandas()
    )
    
    txt2 = "plus grands" if desc else "plus petits"
    
    fig2 = go.Figure(go.Bar(
        x=df2["nameOrig"],
        y=df2["m"],
        marker=dict(color=CHART_COLORS[1], line=dict(color=COLORS["accent"], width=1)),
        hovertemplate="<b>%{x}</b><br>Montant: %{y:,.0f}<extra></extra>"
    ))
    
    fig2.update_layout(
        **chart_layout(f"Top {top_n} Émetteurs - Montants {txt2}", show_legend=False),
        height=350,
        xaxis_tickangle=-45
    )
    
    return fig1, fig2


@st.cache_data(show_spinner=False)
def receiver_charts(_data, top_n, desc):
    """Graphiques pour les destinataires"""
    
    # Nombre de transactions
    df1 = (
        _data
        .group_by("nameDest")
        .agg(pol.count().alias("n"))
        .sort("n", descending=desc)
        .head(top_n)
        .to_pandas()
    )
    
    txt = "plus sollicités" if desc else "moins sollicités"
    
    fig1 = go.Figure(go.Bar(
        x=df1["nameDest"],
        y=df1["n"],
        marker=dict(color=CHART_COLORS[3], line=dict(color=COLORS["accent"], width=1)),
        hovertemplate="<b>%{x}</b><br>Transactions: %{y:,.0f}<extra></extra>"
    ))
    
    fig1.update_layout(
        **chart_layout(f"Top {top_n} Destinataires {txt}", show_legend=False),
        height=350,
        xaxis_tickangle=-45
    )
    
    # Montants
    df2 = (
        _data
        .group_by("nameDest")
        .agg(pol.col("amount").sum().alias("m"))
        .sort("m", descending=desc)
        .head(top_n)
        .to_pandas()
    )
    
    txt2 = "plus grands" if desc else "plus petits"
    
    fig2 = go.Figure(go.Bar(
        x=df2["nameDest"],
        y=df2["m"],
        marker=dict(color=CHART_COLORS[4], line=dict(color=COLORS["accent"], width=1)),
        hovertemplate="<b>%{x}</b><br>Montant: %{y:,.0f}<extra></extra>"
    ))
    
    fig2.update_layout(
        **chart_layout(f"Top {top_n} Destinataires - Montants {txt2}", show_legend=False),
        height=350,
        xaxis_tickangle=-45
    )
    
    return fig1, fig2


def show_metrics(data):
    """Affiche les métriques principales"""
    c1, c2, c3, c4 = st.columns(4)
    
    with c1:
        st.markdown(metric_card("Transactions", f"{len(data):,}"), unsafe_allow_html=True)
    with c2:
        st.markdown(metric_card("Montant Total", f"{data['amount'].sum()/1e9:.2f} Mrd", "success"), unsafe_allow_html=True)
    with c3:
        st.markdown(metric_card("Montant Moyen", f"{data['amount'].mean():,.0f}", "warning"), unsafe_allow_html=True)
    with c4:
        st.markdown(metric_card("Types", f"{data['type'].n_unique()}", "info"), unsafe_allow_html=True)


def description_type_transaction(data):
    """Interface principale pour l'analyse des transactions"""
    types = data["type"].unique().to_list()
    
    with st.sidebar:
        st.markdown("### 🎯 Filtres")
        selected = st.multiselect("Types de transaction", types, default=types, key="types")
        st.markdown("---")
        st.markdown("### 📊 Paramètres")
        top_n = st.slider("Nombre d'éléments", 5, 50, 10, 5)
        order = st.radio("Classement", list(ORDER_CONFIG.keys()), horizontal=True)
    
    if not selected:
        st.warning("⚠️ Sélectionnez au moins un type.")
        return
    
    df = data.filter(pol.col("type").is_in(selected))
    
    # Métriques
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    show_metrics(df)
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    # Vue d'ensemble
    st.markdown(section_title("Vue d'ensemble"), unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1.5])
    with c1:
        st.plotly_chart(pie_chart(df), use_container_width=True)
    with c2:
        st.plotly_chart(bar_chart_amount(df), use_container_width=True)
    
    # Analyses détaillées
    desc = ORDER_CONFIG[order]
    
    st.markdown(section_title("Analyse des Émetteurs"), unsafe_allow_html=True)
    f1, f2 = sender_charts(df, top_n, desc)
    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(f1, use_container_width=True)
    with c4:
        st.plotly_chart(f2, use_container_width=True)
    
    st.markdown(section_title("Analyse des Destinataires"), unsafe_allow_html=True)
    f3, f4 = receiver_charts(df, top_n, desc)
    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(f3, use_container_width=True)
    with c6:
        st.plotly_chart(f4, use_container_width=True)