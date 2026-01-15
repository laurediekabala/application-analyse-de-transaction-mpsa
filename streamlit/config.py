"""Configuration du thème et des couleurs"""

COLORS = {
    "primary": "#1E3A5F",
    "accent": "#00B4D8",
    "success": "#06D6A0",
    "warning": "#FFD166",
    "danger": "#EF476F",
    "info": "#9D4EDD",
}

CHART_COLORS = ["#00B4D8", "#06D6A0", "#FFD166", "#EF476F", "#9D4EDD", "#3D5A80", "#F72585", "#7209B7"]

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    .main { font-family: 'Inter', sans-serif; }
    
    .main-header {
        background: linear-gradient(135deg, #1E3A5F 0%, #00B4D8 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 20px rgba(0, 180, 216, 0.3);
    }
    .main-header h1 { color: white; margin: 0; font-weight: 700; font-size: 2rem; }
    .main-header p { color: rgba(255,255,255,0.8); margin: 0.5rem 0 0 0; font-size: 1rem; }
    
    .metric-card {
        background: linear-gradient(145deg, #1E1E1E, #2D2D2D);
        border-radius: 12px;
        padding: 1.2rem;
        border-left: 4px solid #00B4D8;
        margin-bottom: 1rem;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
    }
    .metric-card .label { 
        color: #00B4D8; 
        font-size: 0.8rem; 
        font-weight: 500; 
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.3rem;
    }
    .metric-card .value { 
        color: #FFFFFF; 
        font-size: 1.6rem; 
        font-weight: 700; 
        margin: 0; 
    }
    
    .metric-card.success { border-left-color: #06D6A0; }
    .metric-card.success .label { color: #06D6A0; }
    
    .metric-card.warning { border-left-color: #FFD166; }
    .metric-card.warning .label { color: #FFD166; }
    
    .metric-card.danger { border-left-color: #EF476F; }
    .metric-card.danger .label { color: #EF476F; }
    
    .metric-card.info { border-left-color: #9D4EDD; }
    .metric-card.info .label { color: #9D4EDD; }
    
    .section-title {
        color: #00B4D8;
        font-size: 1.25rem;
        font-weight: 600;
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid rgba(0, 180, 216, 0.3);
    }
    
    .divider {
        height: 2px;
        background: linear-gradient(90deg, transparent, #00B4D8, transparent);
        margin: 1.5rem 0;
    }
    
    [data-testid="stSidebar"] { 
        background: linear-gradient(180deg, #1E3A5F 0%, #0E1117 100%); 
    }
    
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stRadio label {
        color: white !important;
    }
    
    #MainMenu, footer { visibility: hidden; }
</style>
"""


def metric_card(label, value, variant="default"):
    """Génère une carte métrique HTML personnalisée"""
    return f'''
    <div class="metric-card {variant}">
        <p class="label">{label}</p>
        <p class="value">{value}</p>
    </div>
    '''


def section_title(title):
    """Génère un titre de section HTML"""
    return f'<h2 class="section-title">📊 {title}</h2>'