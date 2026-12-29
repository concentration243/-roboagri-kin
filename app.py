"""
=============================================================================
PROJET : ROBOAGRI-KIN - TABLEAU DE BORD DE GESTION & PILOTAGE ROBOTIQUE AGRICOLE
=============================================================================
Auteur   : Ingénieur Senior Systèmes Embarqués & Cloud (15 ans d'expérience)
Stack    : Python 3.11+ | Streamlit | Supabase (PostgreSQL) | Plotly
Objectif : Pilotage distant en temps réel d'un robot agricole (ESP32),
           surveillance agronomique, gestion des missions et système expert
           d'aide à la décision pour l'irrigation (N'sele / Kinshasa).
=============================================================================
"""

import os
import time
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from streamlit.errors import StreamlitSecretNotFoundError
from dotenv import load_dotenv

# Tentative d'import du client officiel Supabase
try:
    from supabase import create_client, Client
    SUPABASE_LIB_AVAILABLE = True
except ImportError:
    SUPABASE_LIB_AVAILABLE = False

# -----------------------------------------------------------------------------
# CONFIGURATION DE LA PAGE STREAMLIT
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="RoboAgri-Kin | Superviseur Robotique Agricole",
    layout="wide",
    initial_sidebar_state="expanded"
)

show_welcome_screen = not st.session_state.get("welcome_screen_shown", False)
welcome_screen_started_at = time.monotonic() if show_welcome_screen else None
welcome_screen_placeholder = st.empty() if show_welcome_screen else None

if welcome_screen_placeholder:
    welcome_screen_placeholder.markdown("""
    <style>
        .welcome-screen {
            position: fixed;
            inset: 0;
            z-index: 999999;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 1.5rem;
            background: radial-gradient(ellipse at center, #10251D 0%, #030609 72%);
            color: #F8FAFC;
            font-family: 'Poppins', sans-serif;
        }

        .welcome-screen__logo {
            width: min(58vw, 260px);
            height: min(58vw, 260px);
            object-fit: cover;
            object-position: center;
            border: 3px solid #10B981;
            border-radius: 50%;
            box-shadow: 0 0 38px rgba(16, 185, 129, 0.38);
            animation: welcome-logo-in 0.8s ease both;
        }

        .welcome-screen__title {
            margin: 0;
            color: #F8FAFC;
            font-size: clamp(2rem, 7vw, 3.5rem);
            font-weight: 800;
            letter-spacing: 0.16em;
            text-shadow: 0 0 24px rgba(16, 185, 129, 0.45);
            animation: welcome-title-in 0.8s ease 0.2s both;
        }

        .welcome-screen__title span span {
            display: inline-block;
            opacity: 0;
            animation: welcome-letter-in 0.12s steps(1, end) forwards;
        }

        .welcome-screen__title span span:nth-child(2) { animation-delay: 0.12s; }
        .welcome-screen__title span span:nth-child(3) { animation-delay: 0.24s; }
        .welcome-screen__title span span:nth-child(4) { animation-delay: 0.36s; }
        .welcome-screen__title span span:nth-child(5) { animation-delay: 0.48s; }
        .welcome-screen__title span span:nth-child(6) { animation-delay: 0.60s; }
        .welcome-screen__title span span:nth-child(7) { animation-delay: 0.72s; }
        .welcome-screen__title span span:nth-child(8) { animation-delay: 0.84s; }
        .welcome-screen__title span span:nth-child(9) { animation-delay: 0.96s; }

        .welcome-screen__status {
            width: min(42vw, 180px);
            height: 3px;
            overflow: hidden;
            background: rgba(148, 163, 184, 0.24);
            border-radius: 999px;
        }

        .welcome-screen__status::after {
            display: block;
            width: 40%;
            height: 100%;
            content: "";
            background: #10B981;
            border-radius: inherit;
            animation: welcome-progress 1.2s ease-in-out infinite;
        }

        @keyframes welcome-logo-in {
            from { opacity: 0; transform: scale(0.82); }
            to { opacity: 1; transform: scale(1); }
        }

        @keyframes welcome-title-in {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }

        @keyframes welcome-letter-in {
            to { opacity: 1; }
        }

        @keyframes welcome-progress {
            from { transform: translateX(-110%); }
            to { transform: translateX(260%); }
        }

        @media (prefers-reduced-motion: reduce) {
            .welcome-screen__logo,
            .welcome-screen__title,
            .welcome-screen__status::after {
                animation: none;
            }

            .welcome-screen__title span span {
                opacity: 1;
                animation: none;
            }
        }
    </style>
    <div class="welcome-screen">
        <img class="welcome-screen__logo" src="/app/static/robot-logo.jpeg" alt="Logo RoboAgri-Kin">
        <h1 class="welcome-screen__title" aria-label="BIENVENUE"><span aria-hidden="true"><span>B</span><span>I</span><span>E</span><span>N</span><span>V</span><span>E</span><span>N</span><span>U</span><span>E</span></span></h1>
        <div class="welcome-screen__status" role="status" aria-label="Chargement de l’application"></div>
    </div>
    """, unsafe_allow_html=True)

# Chargement des variables d'environnement locales (.env)
load_dotenv()


def get_config_value(name: str) -> str:
    """Lit d'abord les secrets Streamlit Cloud, puis l'environnement local."""
    try:
        return st.secrets.get(name, os.getenv(name, ""))
    except StreamlitSecretNotFoundError:
        return os.getenv(name, "")


# =============================================================================
# INJECTION DU STYLE CSS PERSONNALISÉ (DESIGN HIGH-TECH & ÉPURÉ)
# =============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

    /* Typographie et variables de couleurs */
    :root {
        --font-family: 'Poppins', sans-serif;
        --color-emerald: #10B981;
        --color-emerald-dark: #064E3B;
        --color-bg-dark: #0B1320;
        --color-card-dark: #162235;
        --color-card-border: #24354D;
        --color-danger: #EF4444;
        --color-warning: #F59E0B;
        --color-info: #3B82F6;
    }

    html,
    body,
    .stApp,
    .stApp :not(i):not(svg):not(path):not([data-testid="stIconMaterial"]):not([class*="material-icons"]):not([class*="material-symbols"]) {
        font-family: 'Poppins', sans-serif !important;
    }

    .stApp {
        background:
            linear-gradient(rgba(11, 19, 32, 0.88), rgba(11, 19, 32, 0.92)),
            url("/app/static/background-campus.jpg") center / cover fixed no-repeat;
    }

    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: transparent;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1600px;
        padding: 2rem 2.5rem 3.5rem;
    }

    [data-testid="stHorizontalBlock"] {
        align-items: stretch;
        gap: 1rem;
    }

    h1, h2, h3 {
        color: #F8FAFC;
        letter-spacing: -0.025em;
    }

    h2, h3 {
        margin-top: 1.4rem;
        margin-bottom: 0.8rem;
    }

    [data-testid="stSidebar"] {
        background: rgba(11, 19, 32, 0.96);
        border-right: 1px solid rgba(148, 163, 184, 0.16);
    }

    /* Style global et cartes */
    .metric-card {
        box-sizing: border-box;
        height: 164px;
        min-height: 164px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        background: linear-gradient(145deg, rgba(22, 34, 53, 0.97), rgba(15, 23, 42, 0.95));
        border: 2px solid #000;
        border-radius: 16px;
        padding: 19px 20px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.22);
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        border-color: #000;
        box-shadow: 0 16px 34px rgba(0, 0, 0, 0.3);
    }

    .metric-title {
        color: #B7C4D5;
        min-height: 2.3em;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        line-height: 1.35;
        letter-spacing: 0.055em;
    }

    .metric-value {
        color: #F8FAFC;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        line-height: 1.15;
    }

    .metric-subtitle {
        color: #94A3B8;
        min-height: 2.4em;
        font-size: 0.8rem;
        line-height: 1.35;
        overflow-wrap: anywhere;
    }

    .badge-critical, .badge-optimal, .badge-saturated {
        box-sizing: border-box;
        min-height: 168px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        border: 2px solid #000;
        border-radius: 14px;
        padding: 20px 22px;
        line-height: 1.65;
    }

    .decision-section-heading {
        margin: 1.8rem 0 1rem;
        padding: 0 0 0.85rem;
        border-bottom: 1px solid rgba(148, 163, 184, 0.22);
    }

    .decision-section-heading h3 {
        margin: 0;
        font-size: 1.35rem;
        color: #10B981;
        text-transform: uppercase;
    }

    .decision-section-heading p {
        margin: 0.35rem 0 0;
        color: #94A3B8;
        font-size: 0.9rem;
    }

    .decision-action-card {
        box-sizing: border-box;
        min-height: 168px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        background: linear-gradient(145deg, rgba(22, 34, 53, 0.97), rgba(15, 23, 42, 0.95));
        border: 2px solid #000;
        border-radius: 14px;
        padding: 20px;
    }

    .decision-action-label {
        color: #6EE7B7;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    .decision-action-title {
        color: #F8FAFC;
        font-size: 1.05rem;
        font-weight: 750;
        margin-bottom: 8px;
        text-transform: uppercase;
    }

    .decision-action-copy {
        color: #A8B5C7;
        font-size: 0.88rem;
        line-height: 1.55;
    }

    /* Badges d'alerte irrigation */
    .badge-critical {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.2), rgba(185, 28, 28, 0.3));
        border: 2px solid #000;
        color: #FFFFFF;
        font-weight: 600;
        animation: alert-blink 1.2s steps(2, start) infinite;
    }

    .badge-critical > div {
        color: #FFFFFF;
    }

    @keyframes alert-blink {
        0%, 49% {
            background: linear-gradient(135deg, rgba(239, 68, 68, 0.2), rgba(185, 28, 28, 0.3));
            border-color: #000;
            box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.65);
        }
        50%, 100% {
            background: linear-gradient(135deg, rgba(239, 68, 68, 0.45), rgba(185, 28, 28, 0.6));
            border-color: #000;
            box-shadow: 0 0 18px 3px rgba(239, 68, 68, 0.4);
        }
    }

    .badge-optimal {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.2), rgba(5, 150, 105, 0.3));
        border: 2px solid #000;
        color: #6EE7B7;
        font-weight: 600;
    }

    .badge-saturated {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.2), rgba(217, 119, 6, 0.3));
        border: 2px solid #000;
        color: #FCD34D;
        font-weight: 600;
    }

    [data-testid="stTabs"] [role="tablist"] {
        gap: 0.6rem;
        border-bottom: none;
        align-items: center;
    }

    [data-testid="stTabs"] button[role="tab"] {
        box-sizing: border-box;
        display: flex;
        align-items: center;
        justify-content: center;
        min-height: 3.75rem;
        margin: 0.25rem;
        padding: 0.85rem 1.25rem;
        color: #F8FAFC;
        background: rgba(4, 120, 87, 0.88) !important;
        border: 3px solid #10B981 !important;
        border-radius: 8px !important;
        font-size: 0.9rem;
        font-weight: 800;
        text-transform: uppercase;
        text-align: center;
        white-space: normal;
        box-shadow: 0 0 0 2px rgba(0, 0, 0, 0.55) !important;
        transition: background 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
    }

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #FFFFFF;
        background: #059669 !important;
        border-color: #34D399 !important;
        box-shadow: 0 0 0 2px rgba(0, 0, 0, 0.55), 0 4px 14px rgba(16, 185, 129, 0.35) !important;
    }

    [data-testid="stTabs"] button[role="tab"]:hover {
        color: #FFFFFF;
        background: #059669;
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.2);
    }

    [data-testid="stButton"] > button,
    [data-testid="stFormSubmitButton"] > button {
        min-height: 2.75rem;
        border-radius: 10px;
        font-weight: 650;
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    [data-testid="stButton"] > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 18px rgba(0, 0, 0, 0.22);
    }

    .st-key-emergency_stop button {
        color: #FFFFFF !important;
        background: #DC2626 !important;
        border: 1px solid #EF4444 !important;
        font-weight: 800;
        letter-spacing: 0.02em;
    }

    .st-key-emergency_stop button:hover {
        color: #FFFFFF !important;
        background: #B91C1C !important;
        border-color: #F87171 !important;
    }

    .st-key-remote_start_mission button {
        color: #FFFFFF;
        background: #059669;
        border: 1px solid #10B981;
    }

    .st-key-remote_start_mission button:hover {
        color: #FFFFFF;
        background: #047857;
        border-color: #34D399;
    }

    .st-key-remote_stop button {
        color: #FFFFFF;
        background: #DC2626;
        border: 1px solid #EF4444;
    }

    .st-key-remote_stop button:hover {
        color: #FFFFFF;
        background: #B91C1C;
        border-color: #F87171;
    }

    .st-key-irrigation_trigger button {
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.02em;
    }

    .st-key-remote_forward button::before,
    .st-key-remote_left button::before,
    .st-key-remote_right button::before,
    .st-key-remote_reverse button::before {
        color: #10B981;
        font-size: 1.25em;
        font-weight: 800;
        margin-right: 0.4em;
    }

    .st-key-remote_forward button::before {
        content: "↑";
    }

    .st-key-remote_left button::before {
        content: "←";
    }

    .st-key-remote_right button::before {
        content: "→";
    }

    .st-key-remote_reverse button::before {
        content: "↓";
    }

    [data-testid="stDataFrame"] {
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        overflow: hidden;
    }

    @media (max-width: 900px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1.25rem 1rem 2.5rem;
        }

        .metric-card {
            height: 154px;
            min-height: 154px;
            padding: 16px;
        }

        .metric-value {
            font-size: 1.6rem;
        }
    }

    /* Cadre de télécommande / Joystick */
    .control-panel-box {
        background: #111B2C;
        border: 2px solid #1E2E44;
        border-radius: 16px;
        padding: 20px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# GESTION DES IDENTIFIANTS SUPABASE (ENV / SECRETS / INTERFACE)
# =============================================================================
# Emplacement dans Supabase : Dashboard -> Project Settings -> API
# - Project URL: https://xyz.supabase.co
# - anon public key: eyJhbGciOi...
DEFAULT_SUPABASE_URL = get_config_value("SUPABASE_URL")
DEFAULT_SUPABASE_KEY = get_config_value("SUPABASE_KEY")

# Initialisation du State pour la persistance
if "supabase_url" not in st.session_state:
    st.session_state.supabase_url = DEFAULT_SUPABASE_URL
if "supabase_key" not in st.session_state:
    st.session_state.supabase_key = DEFAULT_SUPABASE_KEY
if "last_action_msg" not in st.session_state:
    st.session_state.last_action_msg = None


@st.cache_resource
def get_supabase_client(url: str, key: str):
    """
    Initialise et met en cache l'instance client Supabase.
    Retourne None si les paramètres sont invalides ou en mode démo.
    """
    if not SUPABASE_LIB_AVAILABLE or not url or not key or "xyz" in url:
        return None
    try:
        client: Client = create_client(url, key)
        return client
    except Exception as e:
        st.sidebar.error(f"Erreur de connexion Supabase : {e}")
        return None


# =============================================================================
# COUCHE DE DONNÉES : REQUÊTES SUPABASE & FALLBACK SIMULATEUR INDUSTRIEL
# =============================================================================
def get_demo_data():
    """Génère des données de simulation réalistes pour le terroir de Kinshasa."""
    parcelles = pd.DataFrame([
        {"id": 1, "nom": "Parcelle Nsele Alpha", "superficie_m2": 2500, "localisation": "Vallée de la N'sele - Bloc A", "type_sol": "Limoneux-Humifère"},
        {"id": 2, "nom": "Parcelle Maluku Beta", "superficie_m2": 5000, "localisation": "Plateau de Maluku - Bloc C", "type_sol": "Sableux-Argileux"},
        {"id": 3, "nom": "Parcelle Kimwenza Sud", "superficie_m2": 1800, "localisation": "Kimwenza Périurbain", "type_sol": "Argileux riche"}
    ])

    cultures = pd.DataFrame([
        {"id": 1, "parcelle_id": 1, "nom_plante": "Tomate Roma", "variete": "F1 Tropica", "statut": "En croissance", "humidite_min_optimale": 30.0},
        {"id": 2, "parcelle_id": 1, "nom_plante": "Piment Bec d'Oiseau", "variete": "Capsicum", "statut": "En croissance", "humidite_min_optimale": 28.0},
        {"id": 3, "parcelle_id": 2, "nom_plante": "Maïs Doux", "variete": "Kasaï Tropique", "statut": "Floraison", "humidite_min_optimale": 35.0}
    ])

    now = datetime.now()
    times = [now - pd.Timedelta(minutes=i*10) for i in reversed(range(12))]
    mesures = pd.DataFrame([
        {"id": 1, "date_heure": times[0], "temperature_air": 29.8, "humidite_air": 72.0, "humidite_sol": 34.2, "luminosite": 42000, "niveau_batterie": 98.0, "latitude": -4.3317, "longitude": 15.3139},
        {"id": 2, "date_heure": times[1], "temperature_air": 30.2, "humidite_air": 70.0, "humidite_sol": 33.1, "luminosite": 45000, "niveau_batterie": 96.5, "latitude": -4.3317, "longitude": 15.3140},
        {"id": 3, "date_heure": times[2], "temperature_air": 30.9, "humidite_air": 68.5, "humidite_sol": 31.8, "luminosite": 48000, "niveau_batterie": 94.0, "latitude": -4.3318, "longitude": 15.3140},
        {"id": 4, "date_heure": times[3], "temperature_air": 31.4, "humidite_air": 67.0, "humidite_sol": 30.5, "luminosite": 51000, "niveau_batterie": 92.5, "latitude": -4.3318, "longitude": 15.3141},
        {"id": 5, "date_heure": times[4], "temperature_air": 32.0, "humidite_air": 65.0, "humidite_sol": 29.2, "luminosite": 54000, "niveau_batterie": 90.0, "latitude": -4.3319, "longitude": 15.3142},
        {"id": 6, "date_heure": times[5], "temperature_air": 32.5, "humidite_air": 63.5, "humidite_sol": 28.0, "luminosite": 57000, "niveau_batterie": 88.5, "latitude": -4.3319, "longitude": 15.3142},
        {"id": 7, "date_heure": times[6], "temperature_air": 33.1, "humidite_air": 62.0, "humidite_sol": 27.2, "luminosite": 60000, "niveau_batterie": 87.0, "latitude": -4.3320, "longitude": 15.3143},
        {"id": 8, "date_heure": times[7], "temperature_air": 33.4, "humidite_air": 61.0, "humidite_sol": 26.5, "luminosite": 62000, "niveau_batterie": 85.5, "latitude": -4.3320, "longitude": 15.3143},
        {"id": 9, "date_heure": times[8], "temperature_air": 33.7, "humidite_air": 60.0, "humidite_sol": 25.8, "luminosite": 63000, "niveau_batterie": 84.0, "latitude": -4.3321, "longitude": 15.3144},
        {"id": 10, "date_heure": times[9], "temperature_air": 34.0, "humidite_air": 59.0, "humidite_sol": 25.1, "luminosite": 64500, "niveau_batterie": 82.5, "latitude": -4.3321, "longitude": 15.3144},
        {"id": 11, "date_heure": times[10], "temperature_air": 34.2, "humidite_air": 58.5, "humidite_sol": 24.6, "luminosite": 65000, "niveau_batterie": 81.0, "latitude": -4.3322, "longitude": 15.3145},
        {"id": 12, "date_heure": times[11], "temperature_air": 34.5, "humidite_air": 58.0, "humidite_sol": 24.1, "luminosite": 65800, "niveau_batterie": 79.5, "latitude": -4.3322, "longitude": 15.3145}
    ])

    missions = pd.DataFrame([
        {"id": 101, "titre": "Cartographie Humidité Parcelle Nsele", "parcelle_id": 1, "type_mission": "Inspection", "statut": "EN_COURS", "progression": 70, "priorite": "Haute"},
        {"id": 102, "titre": "Micro-Arrosage de précision Nsele", "parcelle_id": 1, "type_mission": "Arrosage", "statut": "EN_ATTENTE", "progression": 0, "priorite": "Urgente"},
        {"id": 103, "titre": "Surveillance thermique Maluku", "parcelle_id": 2, "type_mission": "Cartographie", "statut": "TERMINEE", "progression": 100, "priorite": "Normale"}
    ])

    interventions = pd.DataFrame([
        {"id": 1, "type_intervention": "Arrosage d'urgence", "volume_eau_litres": 450.0, "statut": "Exécutée", "decision_source": "Règle automatique (Humidité < 30%)", "date_intervention": "2026-11-08 16:30"},
        {"id": 2, "type_intervention": "Fertilisation foliaire bio", "volume_eau_litres": 120.0, "statut": "Exécutée", "decision_source": "Opérateur manuel", "date_intervention": "2026-11-09 09:15"}
    ])

    telemetrie = {
        "robot_id": "ROBO-KIN-01",
        "statut": "EN_LIGNE",
        "batterie": 79.5,
        "vitesse_actuelle": 65,
        "derniere_commande": "AVANCER",
        "temp_moteur": 34.2,
        "humidite_sol_courante": 24.1,
        "ip_locale": "192.168.1.120",
        "mis_a_jour_le": datetime.now().strftime("%H:%M:%S")
    }

    commandes = pd.DataFrame([
        {"id": 501, "commande": "AVANCER", "vitesse": 65, "statut": "EXECUTE", "cree_le": "10:14:02"},
        {"id": 502, "commande": "GAUCHE", "vitesse": 50, "statut": "EXECUTE", "cree_le": "10:14:35"},
        {"id": 503, "commande": "DEMARRER_MISSION", "vitesse": 70, "statut": "EXECUTE", "cree_le": "10:15:00"}
    ])

    return parcelles, cultures, missions, mesures, interventions, telemetrie, commandes


def fetch_data_from_supabase(client: Client):
    """Interroge la base de données Supabase pour extraire les tables métier."""
    try:
        p_res = client.table("parcelles").select("*").order("id").execute()
        parcelles = pd.DataFrame(p_res.data) if p_res.data else pd.DataFrame()

        c_res = client.table("cultures").select("*").execute()
        cultures = pd.DataFrame(c_res.data) if c_res.data else pd.DataFrame()

        m_res = client.table("missions").select("*").order("id", desc=True).execute()
        missions = pd.DataFrame(m_res.data) if m_res.data else pd.DataFrame()

        mes_res = client.table("mesures").select("*").order("date_heure", desc=False).limit(60).execute()
        mesures = pd.DataFrame(mes_res.data) if mes_res.data else pd.DataFrame()
        if not mesures.empty and "date_heure" in mesures.columns:
            mesures["date_heure"] = pd.to_datetime(mesures["date_heure"])

        i_res = client.table("interventions").select("*").order("date_intervention", desc=True).execute()
        interventions = pd.DataFrame(i_res.data) if i_res.data else pd.DataFrame()

        t_res = client.table("robot_telemetrie").select("*").limit(1).execute()
        telemetrie = t_res.data[0] if t_res.data else {}

        cmd_res = client.table("robot_commandes").select("*").order("id", desc=True).limit(10).execute()
        commandes = pd.DataFrame(cmd_res.data) if cmd_res.data else pd.DataFrame()

        return parcelles, cultures, missions, mesures, interventions, telemetrie, commandes
    except Exception as e:
        st.error(f"Erreur lors de la lecture Supabase : {e}")
        return get_demo_data()


def send_robot_command(client: Client, commande: str, vitesse: int = 70, mission_id: int = None):
    """
    Émet un ordre de déplacement ou d'action vers le robot agricole.
    La commande est insérée dans la table 'robot_commandes' avec statut 'EN_ATTENTE'.
    L'ESP32 écoute cette table et exécute l'ordre.
    """
    timestamp_str = datetime.now().strftime("%H:%M:%S")
    if client:
        try:
            payload = {
                "commande": commande,
                "vitesse": vitesse,
                "statut": "EN_ATTENTE",
                "parametres": {"source": "Streamlit_UI", "horodatage": timestamp_str}
            }
            if mission_id:
                payload["mission_id"] = mission_id

            client.table("robot_commandes").insert(payload).execute()

            # Mettre à jour immédiatement la dernière commande dans la télémétrie locale
            client.table("robot_telemetrie").update({
                "derniere_commande": commande,
                "vitesse_actuelle": 0 if commande == "STOP" else vitesse
            }).eq("id", 1).execute()

            st.session_state.last_action_msg = f"Ordre '{commande}' transmis à Supabase (Statut: EN_ATTENTE)"
        except Exception as e:
            st.session_state.last_action_msg = f"Échec de transmission: {e}"
    else:
        st.session_state.last_action_msg = f"[MODE DÉMO] Ordre '{commande}' (Vitesse: {vitesse}%) simulé avec succès à {timestamp_str}"


def register_auto_intervention(client: Client, parcelle_id: int, volume_l: float, raison: str):
    """Enregistre une intervention d'arrosage automatique dans la table 'interventions'."""
    if client:
        try:
            client.table("interventions").insert({
                "parcelle_id": parcelle_id,
                "type_intervention": "Arrosage de précision déclenché",
                "volume_eau_litres": volume_l,
                "statut": "Exécutée",
                "decision_source": "Règle automatique (Humidité < 30%)",
                "remarques": raison
            }).execute()
            st.session_state.last_action_msg = f"Intervention d'arrosage ({volume_l}L) enregistrée avec succès."
        except Exception as e:
            st.session_state.last_action_msg = f"Erreur enregistrement intervention: {e}"
    else:
        st.session_state.last_action_msg = f"[MODE DÉMO] Intervention de {volume_l}L enregistrée dans le journal agronomique."


# =============================================================================
# BARRE LATÉRALE : PARAMÈTRES & CONNEXION SUPABASE
# =============================================================================
with st.sidebar:
    st.markdown("""
        <div style="display: flex; align-items: center; margin-bottom: 15px;">
            <img src="/app/static/logo-ucc.jpeg" alt="Logo de l'Université Catholique du Congo"
                 style="width: 64px; height: 64px; object-fit: contain; border-radius: 50%; margin-right: 10px; background: white; flex-shrink: 0;">
            <div>
                <h2 style="margin: 0; font-size: 1.4rem; color: #10B981; font-weight: 800;">ROBOAGRI-KIN</h2>
                <span style="font-size: 0.75rem; color: #94A3B8; letter-spacing: 0.05em;">SUPERVISION IOT & CLOUD</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.subheader("Configuration Supabase")
    st.caption("Trouvez ces clés dans votre projet : `Project Settings` > `API`")

    input_url = st.text_input(
        "Supabase Project URL",
        value=st.session_state.supabase_url,
        type="password",
        placeholder="https://votre-projet.supabase.co"
    )

    input_key = st.text_input(
        "Supabase anon Key",
        value=st.session_state.supabase_key,
        type="password",
        placeholder="eyJhbGciOiJIUzI1NiIsIn..."
    )

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Connecter", use_container_width=True):
            st.session_state.supabase_url = input_url
            st.session_state.supabase_key = input_key
            st.cache_resource.clear()
            st.rerun()

    with col_btn2:
        if st.button("Rafraîchir", use_container_width=True):
            st.rerun()

    # Statut de la liaison
    supabase_client = get_supabase_client(st.session_state.supabase_url, st.session_state.supabase_key)
    if supabase_client:
        st.success("Connecté à Supabase Cloud")
    else:
        st.info("Mode Démonstration actif\n(Données simulées temps réel)")

    st.markdown("---")
    st.subheader("État Télémetrique ESP32")
    st.markdown("""
        <div style="background-color: #162235; padding: 12px; border-radius: 8px; font-size: 0.85rem;">
            <p style="margin: 4px 0;"><strong>Robot :</strong> ROBO-KIN-01</p>
            <p style="margin: 4px 0;"><strong>Microcontrôleur :</strong> ESP32 Dual-Core</p>
            <p style="margin: 4px 0;"><strong>Protocole :</strong> HTTPS REST + Supabase</p>
            <p style="margin: 4px 0;"><strong>Baudrate ESP32 :</strong> 115200 bps</p>
            <p style="margin: 4px 0;"><strong>Fréquence Poll :</strong> 2.5 secondes</p>
        </div>
    """, unsafe_allow_html=True)


# =============================================================================
# CHARGEMENT DES DONNÉES EN TEMPS RÉEL
# =============================================================================
try:
    with st.spinner("Chargement de RoboAgri-Kin et de ses données..."):
        if supabase_client:
            parcelles_df, cultures_df, missions_df, mesures_df, interventions_df, telemetrie_data, commandes_df = fetch_data_from_supabase(supabase_client)
        else:
            parcelles_df, cultures_df, missions_df, mesures_df, interventions_df, telemetrie_data, commandes_df = get_demo_data()
finally:
    if welcome_screen_placeholder:
        elapsed = time.monotonic() - welcome_screen_started_at
        time.sleep(max(0, 5 - elapsed))
        welcome_screen_placeholder.empty()

if show_welcome_screen:
    st.session_state.welcome_screen_shown = True

# Extraction des valeurs courantes
current_temp = mesures_df["temperature_air"].iloc[-1] if not mesures_df.empty else 32.5
current_hum_air = mesures_df["humidite_air"].iloc[-1] if not mesures_df.empty else 60.0
current_hum_sol = mesures_df["humidite_sol"].iloc[-1] if not mesures_df.empty else 24.1
current_batt = telemetrie_data.get("batterie", 85.0)
current_vitesse = telemetrie_data.get("vitesse_actuelle", 0)


# =============================================================================
# ENTÊTE PRINCIPALE : STATUT DU ROBOT ET BOUTON D'ARRÊT D'URGENCE
# =============================================================================
st.markdown(
    """
    <img src="/app/static/logo-ucc.jpeg"
         alt="Logo de l'Université Catholique du Congo"
         style="width: 100px; height: 100px; object-fit: cover; border-radius: 50%; border: 3px solid rgba(255,255,255,0.9); box-shadow: 0 8px 24px rgba(0,0,0,0.35);">
    """,
    unsafe_allow_html=True,
)

header_col1, header_col2 = st.columns([3, 2])
with header_col1:
    st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 15px;">
        <h1 style="margin: 0; font-size: 2.2rem; font-weight: 800; color: #F8FAFC;">
            Tableau de Bord RoboAgri-Kin
        </h1>
        </div>
        <p style="color: #94A3B8; margin-top: 6px; font-size: 0.95rem;">
            Station de contrôle et d'optimisation agronomique autonome • Parcelle pilote de Kinshasa
        </p>
    """, unsafe_allow_html=True)

with header_col2:
    remote_col, emergency_col = st.columns([1.2, 1])
    with remote_col:
        with st.popover("TÉLÉCOMMANDE ROBOT", type="primary", use_container_width=True):
            st.caption("Commandes transmises à l’ESP32.")
            vitesse_select = st.slider(
                "Puissance moteurs (%)",
                min_value=20,
                max_value=100,
                value=75,
                step=5,
                key="remote_motor_power",
            )

            with st.container():
                _, forward_col, _ = st.columns(3)
                with forward_col:
                    if st.button("AVANCER", use_container_width=True, key="remote_forward"):
                        send_robot_command(supabase_client, "AVANCER", vitesse=vitesse_select)
                        st.rerun()

                left_col, stop_col, right_col = st.columns(3)
                with left_col:
                    if st.button("GAUCHE", use_container_width=True, key="remote_left"):
                        send_robot_command(supabase_client, "GAUCHE", vitesse=vitesse_select)
                        st.rerun()
                with stop_col:
                    if st.button("STOP", use_container_width=True, key="remote_stop"):
                        send_robot_command(supabase_client, "STOP", vitesse=0)
                        st.rerun()
                with right_col:
                    if st.button("DROITE", use_container_width=True, key="remote_right"):
                        send_robot_command(supabase_client, "DROITE", vitesse=vitesse_select)
                        st.rerun()

                _, reverse_col, _ = st.columns(3)
                with reverse_col:
                    if st.button("RECULER", use_container_width=True, key="remote_reverse"):
                        send_robot_command(supabase_client, "RECULER", vitesse=vitesse_select)
                        st.rerun()

            mission_col, arm_col, pause_col = st.columns([1.2, 1.5, 1])
            with mission_col:
                if st.button("DÉMARRER MISSION", use_container_width=True, key="remote_start_mission"):
                    send_robot_command(supabase_client, "DEMARRER_MISSION", vitesse=vitesse_select)
                    st.rerun()
            with arm_col:
                if st.button("DESCENDRE LE BRAS", use_container_width=True, key="remote_arm_down"):
                    send_robot_command(supabase_client, "DESCENDRE", vitesse=vitesse_select)
                    st.rerun()
            with pause_col:
                if st.button("PAUSE MISSION", use_container_width=True, key="remote_pause_mission"):
                    send_robot_command(supabase_client, "PAUSE_MISSION", vitesse=0)
                    st.rerun()

            st.markdown("---")
            st.markdown(
                '<h3 style="margin-top: 1.4rem; margin-bottom: 0.8rem; color: #10B981; text-transform: uppercase;">'
                "Dernières commandes envoyées</h3>",
                unsafe_allow_html=True,
            )
            if not commandes_df.empty:
                cols_to_show = [c for c in ["id", "commande", "vitesse", "statut", "cree_le"] if c in commandes_df.columns]
                st.dataframe(commandes_df[cols_to_show], use_container_width=True, hide_index=True)
            else:
                st.info("Aucune commande enregistrée pour l'instant.")

            st.caption(
                "L’ESP32 récupère les commandes en attente via Supabase, "
                "puis met à jour leur statut après exécution."
            )

    with emergency_col:
        if st.button("ARRÊT D'URGENCE", type="primary", use_container_width=True, key="emergency_stop"):
            send_robot_command(supabase_client, "STOP", vitesse=0)
            st.rerun()

if st.session_state.last_action_msg:
    st.toast(st.session_state.last_action_msg)
    st.session_state.last_action_msg = None


# =============================================================================
# SECTION 1 : CARTES DES MESURES TÉLÉMÉTRIQUES INSTANTANÉES
# =============================================================================
m1, m2, m3, m4, m5 = st.columns(5)

with m1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Humidité du Sol</div>
            <div class="metric-value" style="color: {'#EF4444' if current_hum_sol < 30 else '#10B981'};">
                {current_hum_sol:.1f}%
            </div>
            <div class="metric-subtitle">Seuil d'alerte : &lt; 30.0%</div>
        </div>
    """, unsafe_allow_html=True)

with m2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Température Air</div>
            <div class="metric-value">{current_temp:.1f}°C</div>
            <div class="metric-subtitle">Kinshasa Tropical</div>
        </div>
    """, unsafe_allow_html=True)

with m3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Humidité Air</div>
            <div class="metric-value">{current_hum_air:.1f}%</div>
            <div class="metric-subtitle">Hygrométrie ambiante</div>
        </div>
    """, unsafe_allow_html=True)

with m4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Batterie Robot</div>
            <div class="metric-value" style="color: {'#10B981' if current_batt > 30 else '#EF4444'};">
                {current_batt:.1f}%
            </div>
            <div class="metric-subtitle">Autonomie estimée: 4h 15m</div>
        </div>
    """, unsafe_allow_html=True)

with m5:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Vitesse Robot</div>
            <div class="metric-value">{current_vitesse} <span style="font-size: 1rem; color: #94A3B8;">%</span></div>
            <div class="metric-subtitle">Dernière action: {telemetrie_data.get('derniere_commande', 'STOP')}</div>
        </div>
    """, unsafe_allow_html=True)

st.write("")


# =============================================================================
# SECTION 2 : SYSTÈME EXPERT DE RECOMMANDATION D'ARROSAGE (RÈGLE AGRONOMIQUE)
# =============================================================================
# Spécification stricte :
# Si humidité du sol < 30% => ARROSAGE RECOMMANDÉ
# Si humidité entre 30% et 60% => OPTIMAL
# Si humidité > 60% => SATURATION
# =============================================================================
st.markdown("""
    <div class="decision-section-heading">
        <h3>Aide à la Décision &amp; Recommandation d'Arrosage</h3>
        <p>État hydrique du sol et intervention recommandée selon les seuils agronomiques.</p>
    </div>
""", unsafe_allow_html=True)

sol_col1, sol_col2 = st.columns([2.1, 1])

with sol_col1:
    if current_hum_sol < 30.0:
        volume_calcule = 450.0  # Volume recommandé estimé en fonction de la parcelle
        st.markdown(f"""
            <div class="badge-critical">
                <div style="font-size: 1.15rem; font-weight: 800; margin-bottom: 6px;">
                    ARROSAGE FORTEMENT RECOMMANDÉ (Humidité critique : {current_hum_sol:.1f}%)
                </div>
                <div>
                    Le capteur d'humidité du sol relève une valeur sous le seuil critique de <strong>30%</strong>.<br>
                    Les plants de la <em>Parcelle Nsele Alpha</em> subissent un stress hydrique modéré à sévère.<br>
                    <strong>Action préconisée :</strong> Déclencher l'électrovanne d'irrigation de précision pour apporter ~<strong>{volume_calcule} Litres</strong> d'eau.
                </div>
            </div>
        """, unsafe_allow_html=True)
        components.html(
            """
            <script>
                let timer;
                const synth = window.speechSynthesis;
                function announceAlert() {
                    if (synth.speaking || synth.pending) return;
                    const message = new SpeechSynthesisUtterance("Alerte arrosage");
                    message.lang = "fr-FR";
                    message.rate = 0.95;
                    synth.speak(message);
                }

                announceAlert();
                timer = window.setInterval(announceAlert, 5000);

                window.addEventListener("pagehide", () => {
                    window.clearInterval(timer);
                    synth.cancel();
                });
            </script>
            """,
            height=0,
            scrolling=False,
        )
    elif 30.0 <= current_hum_sol <= 60.0:
        st.markdown(f"""
            <div class="badge-optimal">
                <div style="font-size: 1.15rem; font-weight: 800; margin-bottom: 6px;">
                    HUMIDITÉ DU SOL OPTIMALE ({current_hum_sol:.1f}%)
                </div>
                <div>
                    Le sol présente une capacité au champ idéale comprise entre 30% et 60%.<br>
                    Aucun apport hydrique nécessaire pour le moment. La croissance racinaire est optimale.
                </div>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
            <div class="badge-saturated">
                <div style="font-size: 1.15rem; font-weight: 800; margin-bottom: 6px;">
                    SOL EN ÉTAT DE SATURATION HYDRIQUE ({current_hum_sol:.1f}%)
                </div>
                <div>
                    Le sol excède le seuil de 60% d'humidité. Risque d'asphyxie des racines ou de développement fongique.<br>
                    Tout arrosage supplémentaire doit être strictement suspendu.
                </div>
            </div>
        """, unsafe_allow_html=True)

with sol_col2:
    st.markdown("""
        <div class="decision-action-card">
            <div class="decision-action-label">Intervention</div>
            <div class="decision-action-title">Commande d'irrigation</div>
        </div>
    """, unsafe_allow_html=True)
    
    if st.button("Déclencher l'Arrosage Maintenant", use_container_width=True, type="primary", key="irrigation_trigger"):
        send_robot_command(supabase_client, "ARROSAGE_ACTIVER", vitesse=30)
        register_auto_intervention(supabase_client, parcelle_id=1, volume_l=450.0, raison=f"Humidité mesurée à {current_hum_sol:.1f}% (< 30%)")
        st.rerun()

st.write("")


# =============================================================================
# SECTION 3 : CONSOLE DE PILOTAGE MANUEL DU ROBOT (JOYSTICK DIGITALE)
# =============================================================================
tab_missions, tab_analyses, tab_donnees, tab_doc = st.tabs([
    "GESTION DES MISSIONS",
    "ANALYSE & GRAPHIQUES",
    "DONNÉES BRUTES & TÉLÉMÉTRIE",
    "DOCUMENTATION & MAINTENANCE"
])


# =============================================================================
# ONGLET 2 : GESTION DES MISSIONS AGRICOLES
# =============================================================================
with tab_missions:
    st.subheader("Suivi & Planification des Missions Autonomes")

    col_m_list, col_m_add = st.columns([2, 1])

    with col_m_list:
        if not missions_df.empty:
            for idx, mission in missions_df.iterrows():
                statut_color = "#10B981" if mission.get("statut") == "TERMINEE" else ("#3B82F6" if mission.get("statut") == "EN_COURS" else "#F59E0B")
                st.markdown(f"""
                    <div style="background: #162235; border: 1px solid #24354D; border-radius: 12px; padding: 16px; margin-bottom: 12px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-weight: 700; font-size: 1.05rem; color: #F8FAFC;">{mission.get('titre', 'Mission')}</span>
                            <span style="background: rgba(255,255,255,0.08); color: {statut_color}; padding: 4px 10px; border-radius: 12px; font-weight: 600; font-size: 0.8rem;">
                                {mission.get('statut', 'INCONNU')}
                            </span>
                        </div>
                        <div style="color: #94A3B8; font-size: 0.85rem; margin: 6px 0;">
                            Type: <strong>{mission.get('type_mission', 'Général')}</strong> | Priorité: <strong>{mission.get('priorite', 'Normale')}</strong>
                        </div>
                    </div>
                """, unsafe_allow_html=True)
                st.progress(int(mission.get("progression", 0)) / 100)
        else:
            st.info("Aucune mission en cours dans la base de données.")

    with col_m_add:
        st.markdown("#### Programmer une Nouvelle Mission")
        with st.form("form_nouvelle_mission"):
            titre_input = st.text_input("Titre de la mission", value="Inspection Maraîchère Nsele")
            type_input = st.selectbox("Type d'intervention", ["Inspection", "Arrosage", "Cartographie", "Traitement"])
            parcelle_input = st.selectbox("Parcelle cible", parcelles_df["nom"].tolist() if not parcelles_df.empty else ["Parcelle 1"])
            priorite_input = st.selectbox("Priorité", ["Normale", "Haute", "Urgente", "Basse"])

            submit_mission = st.form_submit_button("Valider et Déployer", use_container_width=True)
            if submit_mission:
                if supabase_client:
                    try:
                        # Recherche ID parcelle
                        parc_id = 1
                        if not parcelles_df.empty and "nom" in parcelles_df.columns:
                            matched = parcelles_df[parcelles_df["nom"] == parcelle_input]
                            if not matched.empty:
                                parc_id = int(matched["id"].iloc[0])

                        supabase_client.table("missions").insert({
                            "parcelle_id": parc_id,
                            "titre": titre_input,
                            "type_mission": type_input,
                            "statut": "EN_ATTENTE",
                            "progression": 0,
                            "priorite": priorite_input
                        }).execute()
                        st.success("Mission planifiée avec succès sur Supabase !")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erreur d'insertion: {e}")
                else:
                    st.success("Mission créée (Mode Simulation) !")


# =============================================================================
# ONGLET 3 : ANALYSES & GRAPHIQUES HISTORIQUES EN TEMPS RÉEL (PLOTLY)
# =============================================================================
with tab_analyses:
    st.subheader("Dynamique des Paramètres Agro-Météorologiques")

    if not mesures_df.empty:
        # 1. Graphique d'humidité du sol avec seuil d'alerte critique
        fig_hum = go.Figure()

        fig_hum.add_trace(go.Scatter(
            x=mesures_df["date_heure"],
            y=mesures_df["humidite_sol"],
            mode="lines+markers",
            name="Humidité du Sol (%)",
            line=dict(color="#10B981", width=3),
            marker=dict(size=6, color="#34D399")
        ))

        # Ligne de seuil critique (30%)
        fig_hum.add_hline(
            y=30.0,
            line_dash="dash",
            line_color="#EF4444",
            annotation_text="Seuil Critique d'Arrosage (30%)",
            annotation_position="bottom right",
            annotation_font_color="#EF4444"
        )

        fig_hum.update_layout(
            title="Évolution de l'Humidité du Sol vs Seuil d'Irrigation Critique",
            template="plotly_dark",
            paper_bgcolor="#111B2C",
            plot_bgcolor="#162235",
            height=380,
            xaxis_title="Heure de prélèvement",
            yaxis_title="Humidité Sol (%)",
            yaxis=dict(range=[10, 80]),
            font=dict(family="Poppins, sans-serif"),
            margin=dict(l=40, r=40, t=60, b=40)
        )
        st.plotly_chart(fig_hum, use_container_width=True)

        # 2. Graphiques Température vs Humidité de l'air
        col_g1, col_g2 = st.columns(2)

        with col_g1:
            fig_temp = px.area(
                mesures_df,
                x="date_heure",
                y="temperature_air",
                title="Température Ambiante (°C)",
                template="plotly_dark",
                color_discrete_sequence=["#F59E0B"]
            )
            fig_temp.update_layout(
                paper_bgcolor="#111B2C",
                plot_bgcolor="#162235",
                height=300,
                font=dict(family="Poppins, sans-serif"),
                margin=dict(l=40, r=40, t=50, b=40)
            )
            st.plotly_chart(fig_temp, use_container_width=True)

        with col_g2:
            fig_batt = px.line(
                mesures_df,
                x="date_heure",
                y="niveau_batterie",
                title="Décharge Batterie Robot (%)",
                template="plotly_dark",
                color_discrete_sequence=["#3B82F6"]
            )
            fig_batt.update_layout(
                paper_bgcolor="#111B2C",
                plot_bgcolor="#162235",
                height=300,
                font=dict(family="Poppins, sans-serif"),
                margin=dict(l=40, r=40, t=50, b=40)
            )
            st.plotly_chart(fig_batt, use_container_width=True)
    else:
        st.info("Aucune mesure disponible pour tracer les séries temporelles.")


# =============================================================================
# ONGLET 4 : CONSULTATION BRUTE DES DONNÉES & EXPORTATION
# =============================================================================
with tab_donnees:
    st.subheader("Registres Complets du Système Supabase")

    table_choice = st.radio("Sélectionner la table à inspecter :", ["Mesures", "Interventions", "Parcelles", "Cultures"], horizontal=True)

    if table_choice == "Mesures":
        st.dataframe(mesures_df, use_container_width=True)
        csv = mesures_df.to_csv(index=False).encode('utf-8')
        st.download_button("Télécharger Relevés CSV", csv, "mesures_roboagri.csv", "text/csv")
    elif table_choice == "Interventions":
        st.dataframe(interventions_df, use_container_width=True)
    elif table_choice == "Parcelles":
        st.dataframe(parcelles_df, use_container_width=True)
    elif table_choice == "Cultures":
        st.dataframe(cultures_df, use_container_width=True)


# =============================================================================
# ONGLET 5 : DOSSIER TECHNIQUE, REPRODUCTION, MAINTENANCE & ÉVOLUTION
# =============================================================================
with tab_doc:
    st.subheader("Dossier d'Ingénierie, Reproduction, Maintenance & Évolution")
    st.caption("Documentation technique exhaustive pour pérenniser, maintenir et faire évoluer le projet RoboAgri-Kin.")

    doc_section = st.radio(
        "Sélectionnez le module documentaire :",
        [
            "Guide de Reproduction Pas-à-Pas (Zero-to-Deploy)",
            "Brochage Électronique & Nomenclature (BOM)",
            "Checklist Interactive de Maintenance Préventive",
            "Assistant d'Étalonnage Capteur Sol",
            "Matrice de Dépannage & Diagnostic",
            "Feuille de Route d'Évolution (Roadmap)",
            "Téléchargement du Dossier Technique Complet"
        ],
        horizontal=True
    )

    st.markdown("<br>", unsafe_allow_html=True)

    if doc_section == "Guide de Reproduction Pas-à-Pas (Zero-to-Deploy)":
        st.markdown("""
        ### Procédure de Reproduction Intégrale du Système
        Suivez ces étapes chronologiques pour reproduire le système sur un nouveau site ou déployer un robot supplémentaire :
        """)
        c_step1, c_step2, c_step3 = st.columns(3)
        with c_step1:
            st.markdown("""
            <div style="background:#162235; border:1px solid #24354D; border-radius:12px; padding:16px; height:100%;">
                <div style="font-weight:700; color:#10B981; margin-bottom:8px;">Étape 1 : Cloud Supabase</div>
                <ol style="font-size:0.85rem; color:#CBD5E1; padding-left:18px;">
                    <li>Créer un projet sur <a href="https://supabase.com" target="_blank" style="color:#10B981;">supabase.com</a>.</li>
                    <li>Ouvrir le <strong>SQL Editor</strong>.</li>
                    <li>Exécuter le script <code>supabase_schema.sql</code>.</li>
                    <li>Copier l'<strong>URL</strong> et la clé <strong>anon public</strong> dans <em>Project Settings &gt; API</em>.</li>
                </ol>
            </div>
            """, unsafe_allow_html=True)

        with c_step2:
            st.markdown("""
            <div style="background:#162235; border:1px solid #24354D; border-radius:12px; padding:16px; height:100%;">
                <div style="font-weight:700; color:#3B82F6; margin-bottom:8px;">Étape 2 : Assemblage Robot</div>
                <ol style="font-size:0.85rem; color:#CBD5E1; padding-left:18px;">
                    <li>Relier l'ESP32 au pont en H L298N (GPIO 18, 19, 22, 23).</li>
                    <li>Brancher la sonde d'humidité capacitive sur GPIO 34 (ADC).</li>
                    <li>Connecter le module relais d'arrosage sur GPIO 25.</li>
                    <li>Flashing du firmware <code>robot_esp32.ino</code> via Arduino IDE.</li>
                </ol>
            </div>
            """, unsafe_allow_html=True)

        with c_step3:
            st.markdown("""
            <div style="background:#162235; border:1px solid #24354D; border-radius:12px; padding:16px; height:100%;">
                <div style="font-weight:700; color:#F59E0B; margin-bottom:8px;">Étape 3 : Superviseur Streamlit</div>
                <ol style="font-size:0.85rem; color:#CBD5E1; padding-left:18px;">
                    <li>Installer les packages : <code>pip install -r requirements.txt</code>.</li>
                    <li>Configurer le fichier <code>.env</code> avec vos clés Supabase.</li>
                    <li>Lancer le serveur : <code>streamlit run app.py</code>.</li>
                    <li>Contrôler le robot et surveiller l'arrosage en direct.</li>
                </ol>
            </div>
            """, unsafe_allow_html=True)

    elif doc_section == "Brochage Électronique & Nomenclature (BOM)":
        st.markdown("### Schéma de Câblage Matériel & Brochage ESP32")
        col_wire1, col_wire2 = st.columns([1.5, 1])
        with col_wire1:
            wiring_data = pd.DataFrame([
                {"Composant": "Pont en H (IN1)", "Broche ESP32": "GPIO 18", "Type Signal": "Sortie Digitale PWM", "Fonction": "Moteur Gauche Avance"},
                {"Composant": "Pont en H (IN2)", "Broche ESP32": "GPIO 19", "Type Signal": "Sortie Digitale PWM", "Fonction": "Moteur Gauche Recul"},
                {"Composant": "Pont en H (IN3)", "Broche ESP32": "GPIO 22", "Type Signal": "Sortie Digitale PWM", "Fonction": "Moteur Droit Avance"},
                {"Composant": "Pont en H (IN4)", "Broche ESP32": "GPIO 23", "Type Signal": "Sortie Digitale PWM", "Fonction": "Moteur Droit Recul"},
                {"Composant": "Relais Électrovanne", "Broche ESP32": "GPIO 25", "Type Signal": "Sortie Digitale (Relais)", "Fonction": "Ouverture Vanne Arrosage"},
                {"Composant": "Sonde Humidité Sol", "Broche ESP32": "GPIO 34", "Type Signal": "Entrée Analogique (ADC1)", "Fonction": "Relevé Teneur en Eau Sol"},
                {"Composant": "Diviseur Batterie 12V", "Broche ESP32": "GPIO 35", "Type Signal": "Entrée Analogique (ADC1)", "Fonction": "Mesure Tension Pack Li-Ion"},
                {"Composant": "LED Témoin Bord", "Broche ESP32": "GPIO 2", "Type Signal": "Sortie Digitale", "Fonction": "Indicateur Connexion Wi-Fi"}
            ])
            st.dataframe(wiring_data, use_container_width=True, hide_index=True)

        with col_wire2:
            st.markdown("""
            <div style="background:#162235; border:1px solid #24354D; border-radius:12px; padding:16px;">
                <div style="font-weight:700; color:#EF4444; margin-bottom:8px;">Règles Critiques d'Alimentation</div>
                <ul style="font-size:0.85rem; color:#CBD5E1; padding-left:18px;">
                    <li><strong>Masse commune (GND) :</strong> Tous les GND (Batterie 12V, Step-down 5V, ESP32, L298N) doivent être reliés.</li>
                    <li><strong>Protection ADC (3.3V max) :</strong> Ne jamais dépasser 3.3V sur les broches GPIO 34/35.</li>
                    <li><strong>Régulation Step-Down :</strong> Utiliser un LM2596 calibré précisément à 5.0V pour alimenter la broche <code>VIN / 5V</code> de l'ESP32.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

    elif doc_section == "Checklist Interactive de Maintenance Préventive":
        st.markdown("### Registre Journalier de Maintenance Préventive (Opérateur)")
        st.caption("Cochez les points de contrôle avant chaque déploiement sur la parcelle :")

        col_chk1, col_chk2 = st.columns(2)
        with col_chk1:
            chk1 = st.checkbox("Tension batterie vérifiée (≥ 11.1V, pas de décharge profonde)", value=True)
            chk2 = st.checkbox("Sonde capacitive propre (absence de croûte saline ou de boue séchée)", value=True)
            chk3 = st.checkbox("Chenilles / Roues dégagées (pas d'enroulement d'adventices)", value=True)
        with col_chk2:
            chk4 = st.checkbox("Buse et tuyau d'arrosage purgés et non obstrués", value=True)
            chk5 = st.checkbox("Boîtier électronique étanche IP65 fermé hermétiquement", value=True)
            chk6 = st.checkbox("Portée Wi-Fi / 4G vérifiée sur le secteur de mission", value=True)

        checks_done = sum([chk1, chk2, chk3, chk4, chk5, chk6])
        st.progress(checks_done / 6.0)
        if checks_done == 6:
            st.success("Statut Système : Robot 100% opérationnel pour mission sur le terrain.")
        else:
            st.warning(f"Points vérifiés : {checks_done}/6. Complétez l'ensemble de la checklist avant déploiement.")

    elif doc_section == "Assistant d'Étalonnage Capteur Sol":
        st.markdown("### Calibrateur Analogique de Sonde d'Humidité Capacitive")
        st.caption("Ajustez les valeurs de référence lues dans l'air sec et l'eau pour vérifier la fonction de transfert :")

        col_cal1, col_cal2, col_cal3 = st.columns(3)
        with col_cal1:
            adc_air = st.number_value = st.number_input("Valeur ADC Air Sec (0% Humidité)", value=3200, step=50)
        with col_cal2:
            adc_eau = st.number_input("Valeur ADC Eau Saturée (100% Humidité)", value=1400, step=50)
        with col_cal3:
            adc_test = st.slider("Valeur ADC Relevée en Test", min_value=1200, max_value=3500, value=2700, step=10)

        # Calcul du pourcentage calibré
        pct_calcule = max(0.0, min(100.0, ((adc_air - adc_test) / (adc_air - adc_eau)) * 100.0))
        st.markdown(f"""
        <div style="background:#162235; border:1px solid #10B981; border-radius:12px; padding:16px; text-align:center; margin-top:15px;">
            <span style="font-size:0.9rem; color:#94A3B8;">Humidité Calibrée Calculée :</span><br>
            <span style="font-size:2.2rem; font-weight:800; color:{'#EF4444' if pct_calcule < 30 else '#10B981'};">
                {pct_calcule:.1f} %
            </span><br>
            <span style="font-size:0.85rem; color:#CBD5E1;">Formule C++ ESP32 : <code>map(raw, {adc_air}, {adc_eau}, 0, 100);</code></span>
        </div>
        """, unsafe_allow_html=True)

    elif doc_section == "Matrice de Dépannage & Diagnostic":
        st.markdown("### Guide Rapide de Résolution des Incidents (Troubleshooting)")
        incident = st.selectbox(
            "Sélectionnez le symptôme observé sur le terrain :",
            [
                "L'application Streamlit affiche 'Mode Démonstration actif'",
                "Le robot ne réagit pas aux boutons de la télécommande",
                "La mesure d'humidité du sol reste figée à 0% ou 100%",
                "Le robot perd régulièrement la connexion Wi-Fi au milieu du champ",
                "L'électrovanne ne déclenche pas l'arrosage malgré l'ordre"
            ]
        )

        solutions = {
            "L'application Streamlit affiche 'Mode Démonstration actif'": (
                "Vérifier les identifiants Supabase",
                "1. S'assurer que `SUPABASE_URL` et `SUPABASE_KEY` sont renseignées dans la barre latérale ou dans le fichier `.env`.\n"
                "2. Vérifier que la clé utilisée est bien la clé **'anon' 'public'** et non pas la clé 'service_role'.\n"
                "3. Vérifier que le port 443 (HTTPS) est accessible vers `*.supabase.co`."
            ),
            "Le robot ne réagit pas aux boutons de la télécommande": (
                "Vérifier la boucle d'exécution ESP32 et l'alimentation moteurs",
                "1. Vérifier si l'ESP32 est connecté au Wi-Fi (LED intégrée allumée fixe).\n"
                "2. Vérifier que la table `robot_commandes` passe bien de 'EN_ATTENTE' à 'EXECUTE'.\n"
                "3. Contrôler au multimètre la tension d'entrée du pont en H L298N (doit être > 11V).\n"
                "4. S'assurer que le bouton d'Arrêt d'Urgence n'a pas laissé le statut en 'STOP'."
            ),
            "La mesure d'humidité du sol reste figée à 0% ou 100%": (
                "Vérifier la connectique du capteur capacitif",
                "1. Contrôler la liaison du fil signal sur GPIO 34.\n"
                "2. Vérifier que la sonde est alimentée en 3.3V propre.\n"
                "3. S'assurer de la présence d'une masse commune entre le capteur et l'ESP32."
            ),
            "Le robot perd régulièrement la connexion Wi-Fi au milieu du champ": (
                "Optimiser la couverture radio 2.4 GHz",
                "1. Les réseaux Wi-Fi 5 GHz ne sont pas gérés par l'ESP32. Forcer le routeur en 2.4 GHz (b/g/n).\n"
                "2. Installer une antenne externe sur l'ESP32-WROVER ou déployer un répéteur Wi-Fi solaire en bordure de parcelle."
            ),
            "L'électrovanne ne déclenche pas l'arrosage malgré l'ordre": (
                "Tester le module relais et l'alimentation 12V hydraulique",
                "1. Écouter le 'clic' mécanique du relais lors de l'envoi de l'ordre.\n"
                "2. Vérifier la pression hydraulique en amont de la vanne (les électrovannes à membrane nécessitent un minimum de 0.5 bar)."
            )
        }

        titre_diag, desc_diag = solutions[incident]
        st.info(f"**Diagnostic :** {titre_diag}\n\n{desc_diag}")

    elif doc_section == "Feuille de Route d'Évolution (Roadmap)":
        st.markdown("### Trajectoire d'Évolution Technologique (Versions Futures)")
        r1, r2, r3 = st.columns(3)
        with r1:
            st.markdown("""
            <div style="background:#162235; border:1px solid #10B981; border-radius:12px; padding:16px; height:100%;">
                <div style="color:#10B981; font-weight:800; font-size:1.1rem;">Version 1.0 (Actuelle)</div>
                <div style="font-size:0.85rem; color:#94A3B8; margin-top:6px;">Socle Opérationnel</div>
                <hr style="border-color:#24354D;">
                <ul style="font-size:0.85rem; color:#CBD5E1; padding-left:16px;">
                    <li>Base PostgreSQL Supabase managée</li>
                    <li>Superviseur Web Streamlit interactif</li>
                    <li>Télécommande directionnelle temps réel</li>
                    <li>Règle d'arrosage automatique (&lt; 30%)</li>
                    <li>Firmware ESP32 HTTP Polling</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

        with r2:
            st.markdown("""
            <div style="background:#162235; border:1px solid #3B82F6; border-radius:12px; padding:16px; height:100%;">
                <div style="color:#3B82F6; font-weight:800; font-size:1.1rem;">Version 2.0 (Court Terme)</div>
                <div style="font-size:0.85rem; color:#94A3B8; margin-top:6px;">Autonomie Énergétique & WebSockets</div>
                <hr style="border-color:#24354D;">
                <ul style="font-size:0.85rem; color:#CBD5E1; padding-left:16px;">
                    <li>Panneau solaire 50W + Régulateur MPPT</li>
                    <li>Supabase Realtime WebSockets (&lt; 80ms)</li>
                    <li>Capteurs NPK (Azote, Phosphore, Potassium)</li>
                    <li>Gestion multi-robots en essaim</li>
                    <li>Conteneurisation Docker & CI/CD</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

        with r3:
            st.markdown("""
            <div style="background:#162235; border:1px solid #F59E0B; border-radius:12px; padding:16px; height:100%;">
                <div style="color:#F59E0B; font-weight:800; font-size:1.1rem;">Version 3.0 (Moyen Terme)</div>
                <div style="font-size:0.85rem; color:#94A3B8; margin-top:6px;">Autonomie Totale</div>
                <hr style="border-color:#24354D;">
                <ul style="font-size:0.85rem; color:#CBD5E1; padding-left:16px;">
                    <li>Caméra Edge AI (YOLOv8-Nano)</li>
                    <li>Détection précoce du mildiou & adventices</li>
                    <li>Navigation centimétrique par GPS RTK</li>
                    <li>Désherbage mécanique ultra-ciblé</li>
                    <li>Modélisation prédictive d'évapotranspiration</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

    elif doc_section == "Téléchargement du Dossier Technique Complet":
        st.markdown("### Dossier d'Architecture Technique & Guides de Déploiement")
        st.markdown("Téléchargez l'intégralité de la documentation technique, des schémas et des codes sources pour vos archives ou rapports de projet :")

        doc_col1, doc_col2, doc_col3 = st.columns(3)

        # Lecture du dossier technique s'il existe
        dat_content = ""
        if os.path.exists("DOCUMENTATION_TECHNIQUE.md"):
            with open("DOCUMENTATION_TECHNIQUE.md", "r", encoding="utf-8") as f:
                dat_content = f.read()

        sql_content = ""
        if os.path.exists("supabase_schema.sql"):
            with open("supabase_schema.sql", "r", encoding="utf-8") as f:
                sql_content = f.read()

        ino_content = ""
        if os.path.exists("robot_esp32.ino"):
            with open("robot_esp32.ino", "r", encoding="utf-8") as f:
                ino_content = f.read()

        with doc_col1:
            st.download_button(
                "Télécharger le DAT (Markdown)",
                dat_content,
                "RoboAgri_Kin_Dossier_Technique.md",
                "text/markdown",
                use_container_width=True
            )
        with doc_col2:
            st.download_button(
                "Télécharger le Schéma SQL",
                sql_content,
                "supabase_schema.sql",
                "text/sql",
                use_container_width=True
            )
        with doc_col3:
            st.download_button(
                "Télécharger le Firmware ESP32",
                ino_content,
                "robot_esp32.ino",
                "text/plain",
                use_container_width=True
            )

        st.markdown("---")
        with st.expander("Consulter le Dossier Technique en ligne (Vue Intégrale)"):
            st.markdown(dat_content)



# =============================================================================
# PIED DE PAGE : SIGNATURE D'INGÉNIERIE
# =============================================================================
st.markdown("---")
st.markdown("""
    <div style="text-align: center; color: #64748B; font-size: 0.85rem; padding: 10px;">
        <strong>Projet RoboAgri-Kin</strong> • Architecture IoT & Cloud Supabase (PostgreSQL 15) • Développé pour l'AgriTech Congolaise (N'sele / Kinshasa)
    </div>
""", unsafe_allow_html=True)
