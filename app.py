import os
import re
import json
import inspect
import sqlite3
import datetime
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

EXPANDER_SUPPORTS_KEY = "key" in inspect.signature(st.expander).parameters

# ==========================================
# CONSTANTES Y CONFIGURACIONES
# ==========================================
DB_DIR = Path("data")
DB_FILE = DB_DIR / "entrenamientos.db"

COLORES_BOULDER = ["Amarillo", "Blanco", "Verde", "Azul", "Rojo", "Rosa", "Marrón"]
HEX_COLORES_BOULDER = {
    "Amarillo": "#FFD700",
    "Blanco": "#E0E0E0",
    "Verde": "#2ECC71",
    "Azul": "#3498DB",
    "Rojo": "#E74C3C",
    "Rosa": "#FF69B4",
    "Marrón": "#8B4513"
}

GRADOS_CUERDA = ["4", "4+", "5a", "5b", "5c", "6a", "6a+", "6b", "6b+", "6c", "6c+", "7a", "7a+", "7b"]

RESULTADOS_BOULDER = [
    "Flash (1er intento)",
    "Encadenado (Top)",
    "Proyecto (Intentos)",
    "Panel Volumen / ARC"
]

RESULTADOS_CUERDA = [
    "A vista",
    "Flash",
    "Encadenada (Punto Rojo)",
    "Top-Rope / Autoasegurador",
    "Con cuelgues (Proyecto)",
    "Serie 4x4 / ARC"
]

SENSACIONES_BOULDER = [
    "Destrepe controlado - Lumbar OK",
    "Caída suave - Lumbar OK",
    "Antebrazos cargados",
    "Tensión en dedos/poleas",
    "Molestia L5-S1 (Parar)"
]

SENSACIONES_CUERDA = [
    "Fluido - Buen reposo activo",
    "Pump moderado en antebrazos",
    "Antebrazos como piedras (Pump alto)",
    "Manos cansadas / Se abren",
    "Molestia L5-S1"
]

OPCIONES_LUMBAR_GYM = [
    "OK - Sin molestia",
    "Fatiga leve",
    "Tensión lumbar",
    "Molestia (Parar)"
]

# Guía visual y de técnica con foco en protección L5-S1
GUIA_EJERCICIOS = {
    "Deadbug Estático": {
        "image": "assets/exercises/deadbug_estatico.jpg",
        "focus": "Anti-extensión lumbar profunda y control de pelvis",
        "lumbar_tip": "Presiona activamente la zona lumbar contra la colchoneta. Imagina aplastar una uva con la espalda baja. Si notas que la zona lumbar se despega, no bajes tanto las piernas."
    },
    "Bird-Dog Controlado": {
        "image": "assets/exercises/bird_dog_controlado.jpg",
        "focus": "Estabilidad rotacional, multífidos y glúteos",
        "lumbar_tip": "Mantén la pelvis completamente paralela al suelo. No busques elevar mucho el pie o la mano para no arquear la columna; enfócate en alargarte hacia los extremos."
    },
    "Plancha Lateral": {
        "image": "assets/exercises/plancha_lateral.jpg",
        "focus": "Cuadrado lumbar y oblicuos (estabilidad lateral)",
        "lumbar_tip": "Alinea cabeza, hombros, cadera y tobillos. Empuja el suelo con el codo para no colapsar el hombro y mantén la cadera alta y fija."
    },
    "Jalón al Pecho": {
        "image": "assets/exercises/jalon_al_pecho.jpg",
        "focus": "Dorsal ancho y tracción vertical",
        "lumbar_tip": "Mantén el torso casi vertical (máximo 10-15° de inclinación). Tracciona desde los codos hacia abajo sin dar tirones lumbares hacia atrás."
    },
    "Dominadas Asistidas": {
        "image": "assets/exercises/dominadas_asistidas.jpg",
        "focus": "Tracción vertical y brazos",
        "lumbar_tip": "Mantén las piernas ligeramente adelantadas (posición hollow) para fijar el abdomen y evitar arquear la zona lumbar al subir."
    },
    "Jalón Estrecho": {
        "image": "assets/exercises/jalon_estrecho.jpg",
        "focus": "Dorsal medio, braquial y bíceps",
        "lumbar_tip": "Mantén el pecho erguido y las costillas hacia abajo. La estabilidad nace de los muslos bloqueados en los rodillos, no de compensar con la columna."
    },
    "Press Hombros Sentado Mancuernas": {
        "image": "assets/exercises/press_hombros_sentado_mancuernas.jpg",
        "focus": "Deltoides anterior y medio",
        "lumbar_tip": "Ajusta el respaldo entre 75° y 80° (no a 90°). Pega bien el sacro y la zona dorsal al respaldo; los pies firmes en el suelo evitan la hiperextensión lumbar."
    },
    "Press Máquina": {
        "image": "assets/exercises/press_maquina.jpg",
        "focus": "Empuje vertical guiado",
        "lumbar_tip": "Regula el asiento para que los agarres queden a la altura de las clavículas. El apoyo lumbar continuo en la máquina protege totalmente L5-S1."
    },
    "Press Half-Kneeling": {
        "image": "assets/exercises/press_half_kneeling.jpg",
        "focus": "Deltoides y estabilidad de core unilateral",
        "lumbar_tip": "Aprieta con fuerza el glúteo de la rodilla apoyada en el suelo; esto 'bloquea' la cadera en posición neutra e impide que la espalda baja se arquee."
    },
    "Remo Mancuerna Apoyado": {
        "image": "assets/exercises/remo_mancuerna_apoyado.jpg",
        "focus": "Dorsal ancho, romboides y retractores",
        "lumbar_tip": "Apoya una mano y rodilla sobre el banco plano. La columna debe quedar paralela al suelo, relajada pero recta, sin cargas axiales."
    },
    "Remo Polea Baja": {
        "image": "assets/exercises/remo_polea_baja.jpg",
        "focus": "Tracción horizontal y densidad de espalda",
        "lumbar_tip": "Mantén las rodillas ligeramente flexionadas. El tronco debe permanecer erguido y estable: evita balancearte hacia adelante y atrás con la espalda baja."
    },
    "Remo Pecho Apoyado": {
        "image": "assets/exercises/remo_pecho_apoyado.jpg",
        "focus": "Tracción horizontal con cero carga espinal",
        "lumbar_tip": "¡La mejor opción para discopatías! Al estar el pecho totalmente apoyado en el banco a 30-45°, la columna lumbar no sufre ninguna carga de compresión."
    },
    "Sentadilla Búlgara": {
        "image": "assets/exercises/sentadilla_bulgara.jpg",
        "focus": "Fuerza unilateral de cuádriceps y glúteo",
        "lumbar_tip": "Inclina levemente el torso hacia adelante en bloque (manteniendo la espalda neutra). Esto descarga los flexores de cadera y la zona lumbar."
    },
    "Zancada Atrás": {
        "image": "assets/exercises/zancada_atras.jpg",
        "focus": "Pierna unilateral con desaceleración suave",
        "lumbar_tip": "El paso hacia atrás es mucho más seguro para la cadera y rodillas que hacia adelante. Mantén el core firme y baja en vertical."
    },
    "Prensa Unilateral": {
        "image": "assets/exercises/prensa_unilateral.jpg",
        "focus": "Piernas sin presión axial en columna",
        "lumbar_tip": "Coloca el pie en la parte media-alta de la placa. No bajes tanto como para que el glúteo o sacro se despeguen del asiento."
    },
    "Goblet Squat": {
        "image": "assets/exercises/goblet_squat.jpg",
        "focus": "Sentadilla funcional segura",
        "lumbar_tip": "Sostén la mancuerna pegada al esternón: hace de contrapeso natural, facilitando que el torso baje recto sin flexionar la zona lumbar."
    },
    "Prensa Horizontal": {
        "image": "assets/exercises/prensa_horizontal.jpg",
        "focus": "Cuádriceps y glúteos con soporte guiado",
        "lumbar_tip": "Asegúrate de que la espalda baja permanezca bien pegada al respaldo durante todo el recorrido. Detén el descenso antes del retroceso pélvico."
    },
    "Sentadilla Fitball": {
        "image": "assets/exercises/sentadilla_fitball.jpg",
        "focus": "Readaptación motora de sentadilla",
        "lumbar_tip": "La pelota en la pared soporta el peso del torso y masajea la zona lumbar. Perfecta en días de sobrecarga para mantener movilidad sin riesgo."
    },
    "Extensión Banco 45º": {
        "image": "assets/exercises/extension_banco_45.jpg",
        "focus": "Isquiosurales, glúteos y erectores",
        "lumbar_tip": "La bisagra debe ser de CADERA, no lumbar. Sube solo hasta que el cuerpo forme una línea recta diagonal. NUNCA hiperextiendas hacia atrás."
    },
    "Puente Glúteos": {
        "image": "assets/exercises/puente_gluteos.jpg",
        "focus": "Extensión de cadera y activación de glúteo mayor",
        "lumbar_tip": "Empuja el suelo a través de los talones. Al llegar arriba, aprieta los glúteos y mantén las costillas bajas para no usar la espalda baja como bisagra."
    },
    "Patada Glúteo Polea": {
        "image": "assets/exercises/patada_gluteo_polea.jpg",
        "focus": "Glúteo aislado",
        "lumbar_tip": "Sujétate bien a la torre con el torso ligeramente inclinado. La pierna viaja hacia atrás por acción pura del glúteo; no arquees la espalda al patear."
    },
    # --- Ciclo 2 Meses: Agarre, Antebrazos, Piernas y Antagonistas L5-S1 ---
    "Press Pallof en Polea": {
        "image": "assets/exercises/press_pallof.jpg",
        "focus": "Core anti-rotación y estabilidad pélvica",
        "lumbar_tip": "Rodillas semiflexionadas y glúteos activos. Resiste el giro de la polea al extender los brazos sin rotar ni arquear la zona lumbar."
    },
    "Step-Up Alto al Cajón": {
        "image": "assets/exercises/step_up_alto.jpg",
        "focus": "Fuerza-resistencia unilateral de pie alto en escalada",
        "lumbar_tip": "Empuja desde el talón de la pierna elevada sin impulsarte con el pie de abajo ni redondear la espalda baja al subir."
    },
    "Curl Femoral Sentado": {
        "image": "assets/exercises/curl_femoral_sentado.jpg",
        "focus": "Isquiotibiales específicos para taloneos (heel hooks)",
        "lumbar_tip": "Pega bien la zona lumbar al respaldo y bloquea la almohadilla sobre los muslos; ofrece cero fuerza de cizalla en L5-S1."
    },
    "Puente Glúteo Unilateral": {
        "image": "assets/exercises/puente_gluteo_unilateral.jpg",
        "focus": "Cadera, isquios y potencia en taloneos unilaterales",
        "lumbar_tip": "Empuja el suelo con el talón manteniendo la pelvis completamente nivelada. Sube hasta alinear cadera y tronco sin hiperextender la espalda baja."
    },
    "Gemelos en Prensa": {
        "image": "assets/exercises/gemelos_prensa.jpg",
        "focus": "Resistencia de gemelo y sóleo para regletas de pie",
        "lumbar_tip": "Espalda y sacro pegados al asiento en todo momento, rodillas casi extendidas pero sin bloquear; carga nula sobre la columna."
    },
    "Gemelos Sentado": {
        "image": "assets/exercises/gemelos_sentado.jpg",
        "focus": "Sóleo para pies pequeños en placa y adherencia",
        "lumbar_tip": "Mantén el torso erguido sin encorvarte hacia adelante; realiza una pausa de 1 segundo arriba y abajo sin rebotes."
    },
    "Press Inclinado Mancuernas": {
        "image": "assets/exercises/press_inclinado_mancuernas.jpg",
        "focus": "Empuje antagonista para salud de pectoral y hombro",
        "lumbar_tip": "Banco inclinado a 30° con los pies firmes en el suelo. Mantén las costillas bajas para evitar despegar la zona lumbar del respaldo."
    },
    "Flexiones Controladas": {
        "image": "assets/exercises/flexiones_controladas.jpg",
        "focus": "Empuje antagonista y estabilidad escapular (serrato)",
        "lumbar_tip": "Aprieta abdomen y glúteos en bloque desde los talones hasta la cabeza; no dejes que la cadera caiga hacia L5-S1."
    },
    "Face Pull en Polea": {
        "image": "assets/exercises/face_pull.jpg",
        "focus": "Rotadores externos y salud de hombros de escalador",
        "lumbar_tip": "Lleva la cuerda hacia la frente separando las manos. Costillas abajo y abdomen firme para no compensar arqueando la lumbar."
    },
    "Cuelgue Activo en Barra (Dead Hang)": {
        "image": "assets/exercises/cuelgue_activo_barra.jpg",
        "focus": "Resistencia de agarre abierto y descompresión lumbar",
        "lumbar_tip": "Hombros ligeramente deprimidos (activos) y piernas suavemente adelantadas (hollow). ¡Excelente para descomprimir el disco L5-S1!"
    },
    "Paseo del Granjero (Farmer's Walk)": {
        "image": "assets/exercises/paseo_granjero.jpg",
        "focus": "Resistencia de antebrazos/manos y estabilidad lateral",
        "lumbar_tip": "Usa carga moderada y simétrica en ambas manos. Camina con pasos cortos, pecho alto y abdomen bloqueado sin inclinarte a los lados."
    },
    "Pinza de Discos (Plate Pinch)": {
        "image": "assets/exercises/pinza_discos.jpg",
        "focus": "Fuerza-resistencia de pulgar y mano en pinzas/volúmenes",
        "lumbar_tip": "Sostén dos discos lisos juntos a los lados con hombros encajados atrás y postura neutra, evitando inclinar el tronco."
    },
    "Curl de Dedos (Finger Curls)": {
        "image": "assets/exercises/curl_dedos.jpg",
        "focus": "Flexores profundos de dedos y antebrazo",
        "lumbar_tip": "Sentado con antebrazos apoyados en los muslos o banco (cero tensión lumbar). Deja rodar la mancuerna hasta las puntas y cierra controlado."
    },
    "Curl de Muñeca Flexores": {
        "image": "assets/exercises/curl_muneca_flexores.jpg",
        "focus": "Resistencia de flexores de antebrazo",
        "lumbar_tip": "Antebrazos totalmente apoyados sobre el banco plano con espalda recta; sube y baja la carga de forma lenta sin tirones."
    },
    "Extensión de Muñeca (Antagonista)": {
        "image": "assets/exercises/extension_muneca_antagonista.jpg",
        "focus": "Extensores antagonistas anti-pump y prevención de epicondilitis",
        "lumbar_tip": "Peso ligero con antebrazos apoyados en banco; eleva el dorso de la mano controlado manteniendo la espalda neutra."
    },
    "Curl Martillo Mancuernas": {
        "image": "assets/exercises/curl_martillo.jpg",
        "focus": "Braquiorradial y estabilidad del codo en bloqueos",
        "lumbar_tip": "Realízalo sentado con respaldo o de pie con glúteos y abdomen firmes; cero balanceo lumbar para subir las mancuernas."
    },
    "Curl Inverso (Braquiorradial)": {
        "image": "assets/exercises/curl_inverso.jpg",
        "focus": "Braquiorradial y extensores de antebrazo",
        "lumbar_tip": "Agarre prono ligero con codos pegados a los costados. Mantén la pelvis neutra y evita hiperextender la espalda baja."
    },
    "Rodillo de Muñeca (Wrist Roller)": {
        "image": "assets/exercises/rodillo_muneca.jpg",
        "focus": "Capilarización y resistencia extrema al pump de antebrazos",
        "lumbar_tip": "Mantén los codos cerca del cuerpo (o apoyados en un rack) para no fatigar hombros ni compensar arqueando la lumbar."
    }
}

def obtener_info_ejercicio(nombre_ej):
    """
    Busca la información técnica y visual de un ejercicio con coincidencia inteligente:
    1. Coincidencia exacta
    2. Coincidencia por palabras clave (ej: 'Jalón neutro' -> 'Jalón al Pecho')
    3. Consejo lumbar general adaptado si es un ejercicio nuevo
    """
    if not nombre_ej:
        return None

    if nombre_ej in GUIA_EJERCICIOS:
        return GUIA_EJERCICIOS[nombre_ej]

    nom_lower = nombre_ej.lower()

    # Búsqueda por subcadenas en las claves del diccionario
    for k, v in GUIA_EJERCICIOS.items():
        if k.lower() in nom_lower or nom_lower in k.lower():
            return v

    # Patrones frecuentes de ejercicios (orden específico antes que genérico)
    if any(w in nom_lower for w in ["pallof"]):
        return GUIA_EJERCICIOS.get("Press Pallof en Polea")
    if any(w in nom_lower for w in ["deadbug", "dead bug"]):
        return GUIA_EJERCICIOS.get("Deadbug Estático")
    if any(w in nom_lower for w in ["bird", "dog", "cuadrupedia", "superman"]):
        return GUIA_EJERCICIOS.get("Bird-Dog Controlado")
    if any(w in nom_lower for w in ["plancha", "plank", "side bridge"]):
        return GUIA_EJERCICIOS.get("Plancha Lateral")
    if any(w in nom_lower for w in ["cuelgue", "dead hang", "hang"]):
        return GUIA_EJERCICIOS.get("Cuelgue Activo en Barra (Dead Hang)")
    if any(w in nom_lower for w in ["granjero", "farmer"]):
        return GUIA_EJERCICIOS.get("Paseo del Granjero (Farmer's Walk)")
    if any(w in nom_lower for w in ["pinza", "pinch"]):
        return GUIA_EJERCICIOS.get("Pinza de Discos (Plate Pinch)")
    if any(w in nom_lower for w in ["dedos", "finger"]):
        return GUIA_EJERCICIOS.get("Curl de Dedos (Finger Curls)")
    if any(w in nom_lower for w in ["extensión de muñeca", "extension de muneca", "extensor"]):
        return GUIA_EJERCICIOS.get("Extensión de Muñeca (Antagonista)")
    if any(w in nom_lower for w in ["rodillo", "roller"]):
        return GUIA_EJERCICIOS.get("Rodillo de Muñeca (Wrist Roller)")
    if any(w in nom_lower for w in ["muñeca", "muneca", "wrist"]):
        return GUIA_EJERCICIOS.get("Curl de Muñeca Flexores")
    if any(w in nom_lower for w in ["martillo", "hammer"]):
        return GUIA_EJERCICIOS.get("Curl Martillo Mancuernas")
    if any(w in nom_lower for w in ["inverso", "reverse curl"]):
        return GUIA_EJERCICIOS.get("Curl Inverso (Braquiorradial)")
    if any(w in nom_lower for w in ["face pull", "facepull", "rotador"]):
        return GUIA_EJERCICIOS.get("Face Pull en Polea")
    if any(w in nom_lower for w in ["flexión", "flexion", "flexiones", "push-up", "pushup"]):
        return GUIA_EJERCICIOS.get("Flexiones Controladas")
    if "inclinado" in nom_lower or ("pecho" in nom_lower and "press" in nom_lower):
        return GUIA_EJERCICIOS.get("Press Inclinado Mancuernas")
    if any(w in nom_lower for w in ["step", "cajón", "cajon"]):
        return GUIA_EJERCICIOS.get("Step-Up Alto al Cajón")
    if any(w in nom_lower for w in ["femoral", "leg curl"]):
        return GUIA_EJERCICIOS.get("Curl Femoral Sentado")
    if any(w in nom_lower for w in ["gemelo", "calf", "sóleo", "soleo", "talón", "talon"]):
        return GUIA_EJERCICIOS.get("Gemelos en Prensa")
    if any(w in nom_lower for w in ["jalón", "jalon", "pulldown", "lat pull"]):
        return GUIA_EJERCICIOS.get("Jalón al Pecho")
    if any(w in nom_lower for w in ["dominada", "pull-up", "chin-up"]):
        return GUIA_EJERCICIOS.get("Dominadas Asistidas")
    if any(w in nom_lower for w in ["remo", "row"]):
        return GUIA_EJERCICIOS.get("Remo Pecho Apoyado")
    if any(w in nom_lower for w in ["press", "militar", "overhead", "hombro"]):
        return GUIA_EJERCICIOS.get("Press Hombros Sentado Mancuernas")
    if any(w in nom_lower for w in ["búlgara", "bulgara", "split squat", "zancada", "lunge"]):
        return GUIA_EJERCICIOS.get("Sentadilla Búlgara")
    if any(w in nom_lower for w in ["prensa", "leg press"]):
        return GUIA_EJERCICIOS.get("Prensa Horizontal")
    if any(w in nom_lower for w in ["sentadilla", "squat"]):
        return GUIA_EJERCICIOS.get("Goblet Squat")
    if any(w in nom_lower for w in ["glúteo", "gluteo", "puente", "bridge", "thrust"]):
        return GUIA_EJERCICIOS.get("Puente Glúteos")
    if any(w in nom_lower for w in ["isquio", "extension", "extensión"]):
        return GUIA_EJERCICIOS.get("Extensión Banco 45º")

    # Si es un ejercicio nuevo sin imagen precargada, dar guía de seguridad L5-S1
    return {
        "image": None,
        "focus": "Fuerza y acondicionamiento lumbar-friendly",
        "lumbar_tip": "Mantén la columna en posición neutra. Activa el 'bracing' abdominal (apretar el abdomen como si fueras a recibir un golpe) y frena el movimiento si notas cualquier tensión o molestia en L5-S1."
    }


# ==========================================
# CONFIGURACIÓN DE PÁGINA STREAMLIT
# ==========================================
st.set_page_config(
    page_title="Climbing & Gym Tracker (L5-S1)",
    page_icon="🧗",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Inyección de CSS para UX móvil optimizada y modo oscuro
st.markdown("""
<style>
    /* Ocultar elementos innecesarios para parecer una app móvil nativa */
    #MainMenu, header, footer {
        visibility: hidden;
        height: 0;
        margin: 0;
        padding: 0;
    }

    /* Prevenir zoom no deseado al tocar inputs en iOS Safari */
    input, select, textarea, .stSelectbox, .stNumberInput {
        font-size: 16px !important;
    }

    /* Pestañas con scroll táctil suave en móviles */
    .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto !important;
        white-space: nowrap !important;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
        padding-bottom: 4px;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
        display: none;
    }

    /* Estilos móviles responsivos */
    @media (max-width: 768px) {
        .block-container {
            padding-top: 0.8rem !important;
            padding-left: 0.6rem !important;
            padding-right: 0.6rem !important;
            padding-bottom: 3rem !important;
        }
        .stButton>button {
            width: 100% !important;
            font-size: 1.05rem !important;
            padding: 0.75rem !important;
            border-radius: 12px !important;
            touch-action: manipulation;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
        }
        .stTabs [data-baseweb="tab"] {
            padding: 8px 12px !important;
            font-size: 0.9rem !important;
            border-radius: 8px;
        }
        .metric-card {
            padding: 10px 14px !important;
        }
        .metric-card .metric-value {
            font-size: 1.35rem !important;
        }
    }

    /* Acordeones de ejercicios táctiles */
    div[data-testid="stExpander"] {
        background-color: #161B26 !important;
        border: 1px solid #283142 !important;
        border-radius: 12px !important;
        margin-bottom: 8px !important;
    }
    div[data-testid="stExpander"] summary {
        font-weight: 600 !important;
        padding: 10px 14px !important;
        border-radius: 12px !important;
    }
    div[data-testid="stExpander"] summary:hover {
        background-color: #1E2533 !important;
    }

    /* Tarjetas y detalles visuales modo oscuro */
    .metric-card {
        background: #1A1F29;
        border: 1px solid #2D3748;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
    }
    .metric-card h4 {
        margin: 0;
        font-size: 0.85rem;
        color: #A0AEC0;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .metric-card .metric-value {
        font-size: 1.6rem;
        font-weight: 700;
        margin-top: 4px;
        color: #F7FAFC;
    }

    /* Badges de alerta de salud */
    .badge-ok {
        background-color: rgba(46, 204, 113, 0.2);
        color: #2ECC71;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-warning {
        background-color: rgba(243, 156, 18, 0.2);
        color: #F39C12;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-danger {
        background-color: rgba(231, 76, 60, 0.2);
        color: #E74C3C;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 700;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# GESTOR DE BASE DE DATOS (SQLite)
# ==========================================
def get_db_connection():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS registros_gym (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                tipo_sesion TEXT,
                bloque TEXT,
                ejercicio TEXT NOT NULL,
                serie INTEGER NOT NULL,
                reps_objetivo TEXT,
                reps_reales INTEGER,
                peso_kg REAL,
                rir INTEGER,
                notas_lumbar TEXT
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS registros_escalada (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                modalidad TEXT NOT NULL,
                grado TEXT NOT NULL,
                orden_dificultad INTEGER NOT NULL,
                intentos INTEGER NOT NULL,
                resultado TEXT NOT NULL,
                sensacion_fisica TEXT,
                notas TEXT
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS borrador_gym (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                dia_activo TEXT,
                fecha TEXT,
                tipo_sesion TEXT,
                rutina_id INTEGER,
                datos_json TEXT,
                actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cols_borrador = [row[1] for row in conn.execute("PRAGMA table_info(borrador_gym);").fetchall()]
        if "dia_activo" not in cols_borrador:
            conn.execute("ALTER TABLE borrador_gym ADD COLUMN dia_activo TEXT;")
    conn.close()

# Inicializar BD al arrancar
init_db()

def _limpiar_records_para_json(df_datos):
    """Convierte DataFrame a lista de dicts sin NaN para serialización JSON estricta."""
    records = []
    for row in df_datos.to_dict(orient="records"):
        clean_row = {}
        for k, v in row.items():
            if pd.isna(v):
                clean_row[k] = None
            elif hasattr(v, "item"):
                clean_row[k] = v.item()
            else:
                clean_row[k] = v
        records.append(clean_row)
    return records

def guardar_borrador_gym(fecha, tipo_sesion, rutina_id, df_datos, dia_activo=None):
    """Guarda automáticamente la rutina activa en la BD para que persista todo el día."""
    try:
        if dia_activo is None:
            dia_activo = str(datetime.date.today())
        conn = get_db_connection()
        datos_json = json.dumps(_limpiar_records_para_json(df_datos), ensure_ascii=False)
        with conn:
            conn.execute("""
                INSERT INTO borrador_gym (id, dia_activo, fecha, tipo_sesion, rutina_id, datos_json, actualizado_en)
                VALUES (1, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    dia_activo=excluded.dia_activo,
                    fecha=excluded.fecha,
                    tipo_sesion=excluded.tipo_sesion,
                    rutina_id=excluded.rutina_id,
                    datos_json=excluded.datos_json,
                    actualizado_en=CURRENT_TIMESTAMP;
            """, (str(dia_activo), str(fecha), str(tipo_sesion), int(rutina_id), datos_json))
        conn.close()
    except Exception:
        pass

def cargar_borrador_gym():
    """
    Recupera el borrador de entrenamiento del día de hoy desde SQLite.
    Si el borrador pertenece a un día anterior, archiva automáticamente las series
    marcadas como 'hecha' que no se hubieran guardado aún y limpia el borrador
    para que al día siguiente pregunte qué rutina cargar.
    """
    try:
        hoy = str(datetime.date.today())
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT dia_activo, fecha, tipo_sesion, rutina_id, datos_json FROM borrador_gym WHERE id = 1;")
        fila = cur.fetchone()
        conn.close()
        if not fila or not fila["datos_json"]:
            return None

        records = json.loads(fila["datos_json"])
        df = pd.DataFrame(records)
        if df.empty:
            limpiar_borrador_gym()
            return None

        if "guardado" not in df.columns:
            df["guardado"] = False
        else:
            df["guardado"] = df["guardado"].fillna(False).astype(bool)

        if "hecha" not in df.columns:
            df["hecha"] = df["guardado"].copy()
        else:
            df["hecha"] = df["hecha"].fillna(False).astype(bool)

        if "serie" in df.columns:
            df["serie"] = pd.to_numeric(df["serie"], errors="coerce").fillna(1).astype(int)
        if "reps_reales" in df.columns:
            df["reps_reales"] = pd.to_numeric(df["reps_reales"], errors="coerce").fillna(0).astype(int)
        if "peso_kg" in df.columns:
            df["peso_kg"] = pd.to_numeric(df["peso_kg"], errors="coerce").fillna(0.0).astype(float)
        if "rir" in df.columns:
            df["rir"] = pd.to_numeric(df["rir"], errors="coerce").fillna(2).astype(int)
        if "notas_lumbar" not in df.columns:
            df["notas_lumbar"] = "OK - Sin molestia"
        else:
            df["notas_lumbar"] = df["notas_lumbar"].fillna("OK - Sin molestia").astype(str)

        dia_guardado = fila["dia_activo"] or fila["fecha"]
        if dia_guardado != hoy:
            # Archivar series marcadas como hechas ayer que aún no se guardaron en registros_gym
            for (b_nom, ej_nom), grupo in df.groupby(["bloque", "ejercicio"], sort=False):
                hechas_grupo = grupo[grupo["hecha"] == True]
                if not hechas_grupo.empty and not bool(hechas_grupo["guardado"].all()):
                    series_data = [
                        {
                            "bloque": r["bloque"],
                            "ejercicio": r["ejercicio"],
                            "serie": int(r["serie"]),
                            "reps_objetivo": str(r["reps_objetivo"]),
                            "reps_reales": int(r["reps_reales"]),
                            "peso_kg": float(r["peso_kg"]),
                            "rir": int(r["rir"]),
                            "notas_lumbar": str(r["notas_lumbar"]),
                        }
                        for _, r in hechas_grupo.iterrows()
                    ]
                    guardar_ejercicio_gym_db(
                        fila["fecha"] or dia_guardado,
                        fila["tipo_sesion"] or "Entrenamiento Gimnasio",
                        b_nom,
                        ej_nom,
                        series_data,
                    )
            limpiar_borrador_gym()
            return None

        return (
            dia_guardado,
            fila["fecha"] or hoy,
            fila["tipo_sesion"] or "Rutina de Gimnasio",
            int(fila["rutina_id"] or 1),
            df
        )
    except Exception:
        return None

def limpiar_borrador_gym():
    """Elimina el borrador de la BD al guardar la sesión definitivamente o descartarla."""
    try:
        conn = get_db_connection()
        with conn:
            conn.execute("DELETE FROM borrador_gym WHERE id = 1;")
        conn.close()
    except Exception:
        pass

def guardar_ejercicio_gym_db(fecha, tipo_sesion, bloque, ejercicio, series_data):
    """Guarda o actualiza las series de un ejercicio específico en registros_gym sin duplicar."""
    try:
        conn = get_db_connection()
        with conn:
            conn.execute("""
                DELETE FROM registros_gym 
                WHERE fecha = ? AND tipo_sesion = ? AND ejercicio = ?
            """, (str(fecha), str(tipo_sesion), str(ejercicio)))
            for item in series_data:
                conn.execute("""
                    INSERT INTO registros_gym 
                    (fecha, tipo_sesion, bloque, ejercicio, serie, reps_objetivo, reps_reales, peso_kg, rir, notas_lumbar)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(fecha),
                    str(tipo_sesion),
                    item["bloque"],
                    item["ejercicio"],
                    item["serie"],
                    str(item["reps_objetivo"]),
                    int(item["reps_reales"]),
                    float(item["peso_kg"]),
                    int(item["rir"]),
                    str(item["notas_lumbar"])
                ))
        conn.close()
        return True
    except Exception:
        return False

def apply_plotly_dark_theme(fig, title=None, height=360):
    layout_kwargs = dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(26,31,41,0.7)",
        font=dict(color="#E2E8F0", family="sans-serif", size=12),
        margin=dict(l=15, r=15, t=55, b=35),
        height=height,
        hovermode="closest",
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)"
        )
    )
    if title:
        layout_kwargs["title"] = dict(text=title, font=dict(size=14))
    elif fig.layout.title and fig.layout.title.text:
        layout_kwargs["title"] = dict(font=dict(size=14))
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(255,255,255,0.08)", automargin=True)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.08)", automargin=True)
    return fig

# ==========================================
# RUTINA BASE POST-VACACIONES (L5-S1) Y GESTIÓN DE CARGAS
# ==========================================
def obtener_ultimo_peso_ejercicio(nombre_ej, serie_num=None):
    """
    Recupera el último peso y repeticiones registradas para un ejercicio en SQLite.
    Permite pre-rellenar la rutina con los pesos reales previos para sobrecarga progresiva.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if serie_num is not None:
            cursor.execute("""
                SELECT peso_kg, reps_reales, fecha, rir
                FROM registros_gym
                WHERE ejercicio = ? AND serie = ?
                ORDER BY fecha DESC, id DESC
                LIMIT 1
            """, (nombre_ej, serie_num))
            r = cursor.fetchone()
            if r and r["peso_kg"] is not None:
                conn.close()
                return dict(r)

        cursor.execute("""
            SELECT peso_kg, reps_reales, fecha, rir
            FROM registros_gym
            WHERE ejercicio = ?
            ORDER BY fecha DESC, id DESC
            LIMIT 1
        """, (nombre_ej,))
        r = cursor.fetchone()
        conn.close()
        if r and r["peso_kg"] is not None:
            return dict(r)
    except Exception:
        pass
    return None

def _generar_filas_ejercicio(bloque, nombre, series, reps_obj, reps_default, peso_default=0.0, usar_historial=True):
    """Construye las filas de series para un ejercicio con pre-relleno opcional desde el historial."""
    filas = []
    for s in range(1, series + 1):
        peso_final = float(peso_default)
        reps_final = int(reps_default)
        if usar_historial:
            ult = obtener_ultimo_peso_ejercicio(nombre, s)
            if ult:
                if ult.get("peso_kg") is not None and (peso_default == 0.0 or ult["peso_kg"] > 0):
                    peso_final = float(ult["peso_kg"])
                if ult.get("reps_reales") is not None and ult["reps_reales"] > 0:
                    reps_final = int(ult["reps_reales"])
        filas.append({
            "bloque": bloque,
            "ejercicio": nombre,
            "serie": s,
            "reps_objetivo": str(reps_obj),
            "reps_reales": reps_final,
            "peso_kg": peso_final,
            "rir": 2,
            "notas_lumbar": "OK - Sin molestia",
            "hecha": False,
            "guardado": False
        })
    return filas

def generar_rutina_base_l5s1(alternativas_seleccionadas):
    """
    Genera la estructura de filas para el Bloque 1 (Activación) y Bloque 2 (Fuerza),
    pre-cargando automáticamente los últimos pesos registrados por el usuario.
    """
    filas = []

    # Bloque 1: Activación Lumbar (Cuidado L5-S1)
    b1_ejercicios = [
        {"nombre": "Deadbug Estático", "series": 3, "reps_obj": "6", "reps_reales": 6, "peso_kg": 0.0},
        {"nombre": "Bird-Dog Controlado", "series": 3, "reps_obj": "6", "reps_reales": 6, "peso_kg": 0.0},
        {"nombre": "Plancha Lateral", "series": 3, "reps_obj": "25s", "reps_reales": 25, "peso_kg": 0.0}
    ]
    for ej in b1_ejercicios:
        filas.extend(_generar_filas_ejercicio(
            "Bloque 1 (Activación Lumbar)", ej["nombre"], ej["series"],
            ej["reps_obj"], ej["reps_reales"], ej["peso_kg"], usar_historial=False
        ))

    # Bloque 2: Fuerza con alternativas seguras y memoria de peso previo
    for cat, ej_nombre in alternativas_seleccionadas.items():
        filas.extend(_generar_filas_ejercicio(
            f"Bloque 2 ({cat})", ej_nombre, 3, "8-10", 10, 0.0, usar_historial=True
        ))

    return pd.DataFrame(filas)

def generar_rutina_ciclo_2_meses(alternativas_seleccionadas):
    """
    Genera la rutina Full Body de 2 meses orientada a fuerza-resistencia en escalada
    (énfasis especial en antebrazos, manos/agarre y piernas) con protección L5-S1.
    """
    filas = []

    # Bloque 1: Activación Core L5-S1
    filas.extend(_generar_filas_ejercicio(
        "Bloque 1 (Activación Core L5-S1)", "Press Pallof en Polea", 3, "10/lado", 10, 0.0, usar_historial=True
    ))
    filas.extend(_generar_filas_ejercicio(
        "Bloque 1 (Activación Core L5-S1)", "Deadbug Estático", 2, "8", 8, 0.0, usar_historial=False
    ))

    # Especificación por categoría: (bloque_titulo, reps_obj, reps_default)
    spec_categorias = {
        "Pierna Unilateral (Pie Alto)": ("Bloque 2 (Piernas Resistencia)", "12-15", 12),
        "Isquios y Glúteo (Taloneos)": ("Bloque 2 (Piernas Resistencia)", "12-15", 12),
        "Gemelos / Sóleo (Pies Pequeños)": ("Bloque 2 (Piernas Resistencia)", "15", 15),
        "Tracción (Espalda)": ("Bloque 3 (Torso & Antagonistas)", "10-12", 10),
        "Empuje (Antagonista)": ("Bloque 3 (Torso & Antagonistas)", "10-12", 10),
        "Hombros (Estabilidad)": ("Bloque 3 (Torso & Antagonistas)", "12-15", 12),
        "Resistencia de Agarre": ("Bloque 4 (Antebrazos y Manos)", "30-45s", 35),
        "Flexores Antebrazo / Dedos": ("Bloque 4 (Antebrazos y Manos)", "12-15", 12),
        "Antagonista Antebrazo (Codos)": ("Bloque 4 (Antebrazos y Manos)", "15", 15),
    }

    for cat, ej_nombre in alternativas_seleccionadas.items():
        bloque_tit, reps_obj, reps_def = spec_categorias.get(cat, ("Bloque General", "12", 12))
        filas.extend(_generar_filas_ejercicio(
            f"{bloque_tit} · {cat}", ej_nombre, 3, reps_obj, reps_def, 0.0, usar_historial=True
        ))

    return pd.DataFrame(filas)

def parsear_json_rutina(json_str):
    """
    Parsea el JSON según el esquema especificado, vinculando automáticamente
    los últimos pesos utilizados si el usuario ya tiene historial para ese ejercicio.
    """
    limpio = json_str.strip()
    match_fence = re.search(r"```(?:json)?\s*(.*?)```", limpio, re.DOTALL | re.IGNORECASE)
    if match_fence:
        limpio = match_fence.group(1).strip()

    data = json.loads(limpio)
    fecha = data.get("fecha", str(datetime.date.today()))
    tipo_sesion = data.get("tipo_sesion", "Sesión Personalizada")
    ejercicios = data.get("ejercicios", [])

    filas = []
    for ej in ejercicios:
        bloque = ej.get("bloque", "Fuerza")
        nombre = ej.get("nombre", "Ejercicio")
        series = int(ej.get("series", 3))
        reps_obj = str(ej.get("reps_obj", ej.get("reps_objetivo", "10")))
        
        # Intentar deducir reps_reales iniciales
        reps_reales = 0
        try:
            reps_reales = int(reps_obj)
        except ValueError:
            reps_reales = 10
            
        peso_json = float(ej.get("peso_kg", ej.get("peso_sugerido", 0.0)))

        # Soporte para que la IA proporcione imagen o consejo personalizado en el JSON
        img_custom = ej.get("imagen_url") or ej.get("imagen") or ej.get("image")
        tip_custom = ej.get("lumbar_tip") or ej.get("consejo_lumbar") or ej.get("tip")
        focus_custom = ej.get("focus") or ej.get("enfoque")
        if img_custom or tip_custom or focus_custom:
            info_prev = obtener_info_ejercicio(nombre) or {}
            GUIA_EJERCICIOS[nombre] = {
                "image": img_custom or info_prev.get("image"),
                "diagram": img_custom or info_prev.get("diagram"),
                "focus": focus_custom or info_prev.get("focus", "Fuerza y acondicionamiento"),
                "lumbar_tip": tip_custom or info_prev.get("lumbar_tip", "Mantener pelvis neutra y activar el core.")
            }

        filas.extend(_generar_filas_ejercicio(
            bloque, nombre, series, reps_obj, reps_reales, peso_json, usar_historial=True
        ))

    df = pd.DataFrame(filas)
    return fecha, tipo_sesion, df

APP_VERSION = "v1.05"

# ==========================================
# HEADER DE LA APP
# ==========================================
st.markdown(f"### 🧗 Climbing & Gym Tracker `{APP_VERSION}`")
st.caption("🛡️ **L5-S1 Edition** | Control de cargas, dolor lumbar y progresión en roca/resina")

# Si cambió de día con la pestaña abierta, archivar ayer y pedir nueva rutina hoy
hoy_str = str(datetime.date.today())
if st.session_state.get("gym_dia_activo") and st.session_state["gym_dia_activo"] != hoy_str:
    cargar_borrador_gym()
    for k_del in ["gym_editor_df", "gym_dia_activo", "gym_fecha", "gym_tipo_sesion", "gym_ejercicio_idx"]:
        st.session_state.pop(k_del, None)

# Restaurar borrador de entrenamiento del día actual si el usuario salió y volvió a entrar
if "gym_editor_df" not in st.session_state:
    borrador = cargar_borrador_gym()
    if borrador:
        b_dia, b_fecha, b_tipo, b_rutina_id, b_df = borrador
        st.session_state["gym_dia_activo"] = b_dia
        st.session_state["gym_fecha"] = b_fecha
        st.session_state["gym_tipo_sesion"] = b_tipo
        st.session_state["gym_rutina_id"] = b_rutina_id
        st.session_state["gym_editor_df"] = b_df
        # Abrir directamente la rutina del día
        if "seccion_activa" not in st.session_state:
            st.session_state["seccion_activa"] = "gym"

# Estado de navegación: por defecto muestra el menú de actividades
if "seccion_activa" not in st.session_state:
    st.session_state["seccion_activa"] = "menu"

seccion = st.session_state["seccion_activa"]

# PANTALLA PRINCIPAL: Selector de Actividades (Menú)
if seccion == "menu":
    st.markdown("##### 🎯 Elige una actividad:")
    hay_rutina_hoy = ("gym_editor_df" in st.session_state and not st.session_state["gym_editor_df"].empty)
    label_gym = "🏋️ Gimnasio (En curso)" if hay_rutina_hoy else "🏋️ Gimnasio"
    
    c_nav1, c_nav2 = st.columns(2)
    with c_nav1:
        if st.button(label_gym, width="stretch", type="primary"):
            st.session_state["seccion_activa"] = "gym"
            st.rerun()
    with c_nav2:
        if st.button("🧗 Rocódromo", width="stretch", type="primary"):
            st.session_state["seccion_activa"] = "climb"
            st.rerun()

    c_nav3, c_nav4 = st.columns(2)
    with c_nav3:
        if st.button("📈 Estadísticas", width="stretch", type="secondary"):
            st.session_state["seccion_activa"] = "stats"
            st.rerun()
    with c_nav4:
        if st.button("🗂️ Historial", width="stretch", type="secondary"):
            st.session_state["seccion_activa"] = "history"
            st.rerun()

    # Botón de ayuda para pedir rutinas a Gemini
    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
    if st.button("💡 ¿Cómo pedir una nueva rutina a Gemini?", width="stretch"):
        st.session_state["seccion_activa"] = "help_gemini"
        st.rerun()

    st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)
    st.caption("💡 Todo adaptado a móvil. Entra en tu sesión para registrar datos sin scroll vertical innecesario.")

else:
    # Barra de navegación interior: Botón para volver al selector de actividades
    c_back, c_space = st.columns([1.2, 1])
    with c_back:
        if st.button("⬅️ Cambiar de Actividad", width="stretch"):
            st.session_state["seccion_activa"] = "menu"
            st.rerun()
    
    st.markdown("<div style='border-top: 1px solid #283142; margin-top: 4px; margin-bottom: 8px;'></div>", unsafe_allow_html=True)

# ==========================================
# SECCIÓN 1: 🏋️ GIMNASIO
# ==========================================
if seccion == "gym":
    rutina_cargada = ("gym_editor_df" in st.session_state and not st.session_state["gym_editor_df"].empty)

    # 1. PANTALLA DE CARGA (Solo visible si NO hay rutina cargada)
    if not rutina_cargada:
        st.markdown("#### 🏋️ Cargar Rutina de Gimnasio")
        st.caption("Selecciona tu rutina base o pega un JSON generado por IA para comenzar.")

        col_opt1, col_opt2 = st.columns([1, 1])

        with col_opt1:
            plantilla_elegida = st.radio(
                "Elige tu plantilla de entrenamiento:",
                [
                    "🔥 Ciclo 2 Meses: Agarre, Antebrazos & Piernas (Recomendado)",
                    "⚡ Plantilla Base Post-Vacaciones (L5-S1)"
                ],
                index=0,
                key="gym_plantilla_selector"
            )

            if plantilla_elegida == "🔥 Ciclo 2 Meses: Agarre, Antebrazos & Piernas (Recomendado)":
                with st.expander("🔥 Ciclo 2 Meses: Full Body Resistencia Escalada (L5-S1)", expanded=True):
                    st.caption("Incluye Bloque 1 automático: **Press Pallof en Polea** (3×10/lado) + **Deadbug Estático** (2×8).")

                    st.markdown("**🦵 Bloque 2 · Piernas (Resistencia 12-15 reps):**")
                    c2m_pierna_uni = st.selectbox(
                        "1. Pierna Unilateral (Pie Alto):",
                        ["Step-Up Alto al Cajón", "Sentadilla Búlgara", "Zancada Atrás"],
                        index=0,
                        key="c2m_p_uni"
                    )
                    c2m_isquios = st.selectbox(
                        "2. Isquios y Glúteo (Taloneos):",
                        ["Curl Femoral Sentado", "Puente Glúteo Unilateral", "Extensión Banco 45º"],
                        index=0,
                        key="c2m_isq"
                    )
                    c2m_gemelos = st.selectbox(
                        "3. Gemelos / Sóleo (Pies Pequeños):",
                        ["Gemelos en Prensa", "Gemelos Sentado"],
                        index=0,
                        key="c2m_gem"
                    )

                    st.markdown("**🧗 Bloque 3 · Torso & Antagonistas:**")
                    c2m_traccion = st.selectbox(
                        "4. Tracción (Espalda):",
                        ["Remo Pecho Apoyado", "Jalón al Pecho", "Remo Polea Baja"],
                        index=0,
                        key="c2m_trac"
                    )
                    c2m_empuje = st.selectbox(
                        "5. Empuje (Antagonista):",
                        ["Press Inclinado Mancuernas", "Flexiones Controladas", "Press Máquina"],
                        index=0,
                        key="c2m_emp"
                    )
                    c2m_hombros = st.selectbox(
                        "6. Hombros (Estabilidad):",
                        ["Face Pull en Polea", "Press Half-Kneeling"],
                        index=0,
                        key="c2m_hom"
                    )

                    st.markdown("**✊ Bloque 4 · Antebrazos, Manos y Agarre:**")
                    c2m_agarre = st.selectbox(
                        "7. Resistencia de Agarre (30-45s):",
                        ["Cuelgue Activo en Barra (Dead Hang)", "Paseo del Granjero (Farmer's Walk)", "Pinza de Discos (Plate Pinch)"],
                        index=0,
                        key="c2m_aga"
                    )
                    c2m_flexores = st.selectbox(
                        "8. Flexores Antebrazo / Dedos (12-15 reps):",
                        ["Curl de Dedos (Finger Curls)", "Curl de Muñeca Flexores", "Rodillo de Muñeca (Wrist Roller)"],
                        index=0,
                        key="c2m_flex"
                    )
                    c2m_antag_ant = st.selectbox(
                        "9. Antagonista Antebrazo (Codos, 15 reps):",
                        ["Extensión de Muñeca (Antagonista)", "Curl Martillo Mancuernas", "Curl Inverso (Braquiorradial)"],
                        index=0,
                        key="c2m_ant"
                    )

                    if st.button("🚀 Cargar Rutina Ciclo 2 Meses", width="stretch", type="primary"):
                        sel_2m = {
                            "Pierna Unilateral (Pie Alto)": c2m_pierna_uni,
                            "Isquios y Glúteo (Taloneos)": c2m_isquios,
                            "Gemelos / Sóleo (Pies Pequeños)": c2m_gemelos,
                            "Tracción (Espalda)": c2m_traccion,
                            "Empuje (Antagonista)": c2m_empuje,
                            "Hombros (Estabilidad)": c2m_hombros,
                            "Resistencia de Agarre": c2m_agarre,
                            "Flexores Antebrazo / Dedos": c2m_flexores,
                            "Antagonista Antebrazo (Codos)": c2m_antag_ant,
                        }
                        df_2m = generar_rutina_ciclo_2_meses(sel_2m)
                        f_hoy = str(datetime.date.today())
                        t_ses = "Ciclo 2M: Agarre, Antebrazos & Piernas (L5-S1)"
                        r_id = st.session_state.get("gym_rutina_id", 0) + 1
                        st.session_state["gym_dia_activo"] = f_hoy
                        st.session_state["gym_fecha"] = f_hoy
                        st.session_state["gym_tipo_sesion"] = t_ses
                        st.session_state["gym_editor_df"] = df_2m
                        st.session_state["gym_rutina_id"] = r_id
                        guardar_borrador_gym(f_hoy, t_ses, r_id, df_2m, dia_activo=f_hoy)
                        st.rerun()
            else:
                with st.expander("⚡ Plantilla Base Post-Vacaciones (L5-S1)", expanded=True):
                    st.write("**Selector de Alternativas de Fuerza (Bloque 2):**")
                    
                    alt_tracc_vert = st.selectbox(
                        "1. Tracción Vertical:",
                        ["Jalón al Pecho", "Dominadas Asistidas", "Jalón Estrecho"],
                        index=0
                    )
                    alt_emp_vert = st.selectbox(
                        "2. Empuje Vertical:",
                        ["Press Hombros Sentado Mancuernas", "Press Máquina", "Press Half-Kneeling"],
                        index=0
                    )
                    alt_tracc_horiz = st.selectbox(
                        "3. Tracción Horizontal:",
                        ["Remo Mancuerna Apoyado", "Remo Polea Baja", "Remo Pecho Apoyado"],
                        index=0
                    )
                    alt_pierna_uni = st.selectbox(
                        "4. Pierna Unilateral:",
                        ["Sentadilla Búlgara", "Zancada Atrás", "Prensa Unilateral"],
                        index=0
                    )
                    alt_pierna_base = st.selectbox(
                        "5. Pierna Base:",
                        ["Goblet Squat", "Prensa Horizontal", "Sentadilla Fitball"],
                        index=0
                    )
                    alt_cadena_post = st.selectbox(
                        "6. Cadena Posterior:",
                        ["Extensión Banco 45º", "Puente Glúteos", "Patada Glúteo Polea"],
                        index=0
                    )

                    if st.button("🚀 Cargar Rutina Base Post-Vacaciones", width="stretch", type="primary"):
                        seleccionadas = {
                            "Tracción Vertical": alt_tracc_vert,
                            "Empuje Vertical": alt_emp_vert,
                            "Tracción Horizontal": alt_tracc_horiz,
                            "Pierna Unilateral": alt_pierna_uni,
                            "Pierna Base": alt_pierna_base,
                            "Cadena Posterior": alt_cadena_post
                        }
                        df_base = generar_rutina_base_l5s1(seleccionadas)
                        f_hoy = str(datetime.date.today())
                        t_ses = "Rutina Base Post-Vacaciones (L5-S1)"
                        r_id = st.session_state.get("gym_rutina_id", 0) + 1
                        st.session_state["gym_dia_activo"] = f_hoy
                        st.session_state["gym_fecha"] = f_hoy
                        st.session_state["gym_tipo_sesion"] = t_ses
                        st.session_state["gym_editor_df"] = df_base
                        st.session_state["gym_rutina_id"] = r_id
                        guardar_borrador_gym(f_hoy, t_ses, r_id, df_base, dia_activo=f_hoy)
                        st.rerun()

        with col_opt2:
            with st.expander("🤖 Importador JSON (Generado por IA)", expanded=False):
                json_ejemplo = json.dumps({
                    "fecha": str(datetime.date.today()),
                    "tipo_sesion": "Fuerza Lumbar-Friendly",
                    "ejercicios": [
                        {"bloque": "1. Activación", "nombre": "Deadbug Estático", "series": 3, "reps_obj": "6", "peso_kg": 0},
                        {"bloque": "2. Fuerza", "nombre": "Jalón al Pecho", "series": 3, "reps_obj": "10", "peso_kg": 45}
                    ]
                }, indent=2, ensure_ascii=False)

                json_input = st.text_area(
                    "Pega el JSON aquí:",
                    placeholder=json_ejemplo,
                    height=180
                )

                if st.button("📥 Importar JSON a la Sesión", width="stretch"):
                    if json_input.strip():
                        try:
                            f_json, t_json, df_json = parsear_json_rutina(json_input)
                            d_hoy = str(datetime.date.today())
                            r_id = st.session_state.get("gym_rutina_id", 0) + 1
                            st.session_state["gym_dia_activo"] = d_hoy
                            st.session_state["gym_fecha"] = f_json
                            st.session_state["gym_tipo_sesion"] = t_json
                            st.session_state["gym_editor_df"] = df_json
                            st.session_state["gym_rutina_id"] = r_id
                            guardar_borrador_gym(f_json, t_json, r_id, df_json, dia_activo=d_hoy)
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error al procesar JSON: {str(e)}")
                    else:
                        st.warning("Pega un JSON válido antes de importar.")

    # 2. PANTALLA DE ENTRENAMIENTO (Solo visible cuando la rutina ya está cargada)
    else:
        rutina_id = st.session_state.get("gym_rutina_id", 0)
        df_sesion = st.session_state["gym_editor_df"]
        dia_activo_ses = st.session_state.get("gym_dia_activo", str(datetime.date.today()))

        if "guardado" not in df_sesion.columns:
            df_sesion["guardado"] = False
        else:
            df_sesion["guardado"] = df_sesion["guardado"].fillna(False).astype(bool)

        if "hecha" not in df_sesion.columns:
            df_sesion["hecha"] = df_sesion["guardado"].copy()
        else:
            df_sesion["hecha"] = df_sesion["hecha"].fillna(False).astype(bool)

        col_hdr_l, col_hdr_r = st.columns([2, 1])
        with col_hdr_l:
            st.markdown(f"#### 🏋️ {st.session_state.get('gym_tipo_sesion', 'Rutina de Gimnasio')}")
        with col_hdr_r:
            if st.button("🔄 Cambiar Rutina", width="stretch"):
                limpiar_borrador_gym()
                for k_del in ["gym_editor_df", "gym_dia_activo", "gym_ejercicio_idx"]:
                    st.session_state.pop(k_del, None)
                st.rerun()

        c1, c2 = st.columns([1, 2])
        with c1:
            fecha_val_prev = datetime.datetime.strptime(st.session_state.get("gym_fecha", str(datetime.date.today())), "%Y-%m-%d").date()
            fecha_sesion = st.date_input(
                "📅 Fecha de la sesión",
                value=fecha_val_prev,
                key=f"gym_date_{rutina_id}"
            )
        with c2:
            tipo_sesion = st.text_input(
                "🏷️ Nombre de la sesión",
                value=st.session_state.get("gym_tipo_sesion", "Entrenamiento Gimnasio"),
                key=f"gym_name_{rutina_id}"
            )

        if str(fecha_sesion) != st.session_state.get("gym_fecha") or tipo_sesion != st.session_state.get("gym_tipo_sesion"):
            st.session_state["gym_fecha"] = str(fecha_sesion)
            st.session_state["gym_tipo_sesion"] = tipo_sesion
            guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)

        # Selector de vista para garantizar adaptación móvil perfecta
        st.markdown("##### 📝 Registro de Series")
        modo_vista = st.radio(
            "Formato de Entrada:",
            ["📱 Tarjetas Móviles (Recomendado)", "🎯 Paso a Paso (Uno a Uno)", "💻 Hoja de Cálculo"],
            horizontal=True,
            index=0,
            key="gym_modo_vista"
        )

        edited_df = None

        # Obtener lista ordenada y única de ejercicios
        ejercicios_unicos = []
        for _, r in df_sesion.iterrows():
            par = (r["bloque"], r["ejercicio"])
            if par not in ejercicios_unicos:
                ejercicios_unicos.append(par)

        if not ejercicios_unicos:
            st.info("No quedan ejercicios pendientes en esta sesión.")
            if st.button("🏁 Finalizar y volver al menú", type="primary"):
                limpiar_borrador_gym()
                for k_del in ["gym_editor_df", "gym_dia_activo", "gym_ejercicio_idx"]:
                    st.session_state.pop(k_del, None)
                st.session_state["seccion_activa"] = "menu"
                st.rerun()
        else:
            def sync_serie_change(idx_changed, indices_ejercicio, col_df, key_prefix, propagate_to_rest=False):
                nuevo_val = st.session_state[f"{key_prefix}_{rutina_id}_{idx_changed}"]
                df_sesion.at[idx_changed, col_df] = nuevo_val
                if propagate_to_rest:
                    for other_idx in indices_ejercicio:
                        if other_idx != idx_changed:
                            df_sesion.at[other_idx, col_df] = nuevo_val
                            st.session_state[f"{key_prefix}_{rutina_id}_{other_idx}"] = nuevo_val
                st.session_state["gym_editor_df"] = df_sesion
                guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)

            def estado_ejercicio_hechas(b_nom, ej_nom):
                mask = (df_sesion["bloque"] == b_nom) & (df_sesion["ejercicio"] == ej_nom)
                filas = df_sesion[mask]
                total_s = len(filas)
                hechas_s = sum(
                    1 for idx_r, r_r in filas.iterrows()
                    if bool(st.session_state.get(f"hecha_{rutina_id}_{idx_r}", bool(r_r.get("hecha", False))))
                )
                guardado_any = bool(filas["guardado"].any())
                guardado_count = int(filas["guardado"].sum())
                return total_s, hechas_s, guardado_any, guardado_count

            # Función auxiliar para renderizar los inputs y acciones de un ejercicio
            def render_series_ejercicio(b_nom, ej_nom, prefix):
                mask_ej = (df_sesion["bloque"] == b_nom) & (df_sesion["ejercicio"] == ej_nom)
                filas_ej = df_sesion[mask_ej]
                indices_ej = list(filas_ej.index)
                ej_total, ej_hechas, esta_guardado, ej_guardadas_cnt = estado_ejercicio_hechas(b_nom, ej_nom)

                info_ej = obtener_info_ejercicio(ej_nom)
                c_top1, c_top2 = st.columns([1.2, 1])
                with c_top1:
                    if info_ej:
                        with st.popover("ℹ️ Imagen y técnica", width="stretch"):
                            st.markdown(f"##### 📋 {ej_nom}")
                            img_path = info_ej.get("image")
                            if img_path and os.path.exists(img_path):
                                st.image(img_path, width="stretch")
                            elif "diagram" in info_ej:
                                st.image(info_ej["diagram"], width="stretch")
                            st.info(f"🛡️ **Protección Lumbar L5-S1:**\n\n{info_ej['lumbar_tip']}")
                with c_top2:
                    if ej_hechas < ej_total:
                        if st.button(f"✅ Marcar todas ({ej_total}/{ej_total})", key=f"mark_all_{prefix}_{rutina_id}_{b_nom}_{ej_nom}", width="stretch"):
                            for idx_r in indices_ej:
                                df_sesion.at[idx_r, "hecha"] = True
                                st.session_state[f"hecha_{rutina_id}_{idx_r}"] = True
                            st.session_state["gym_editor_df"] = df_sesion
                            guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)
                            st.rerun()
                    else:
                        if st.button("↩️ Desmarcar todas", key=f"unmark_all_{prefix}_{rutina_id}_{b_nom}_{ej_nom}", width="stretch"):
                            for idx_r in indices_ej:
                                df_sesion.at[idx_r, "hecha"] = False
                                st.session_state[f"hecha_{rutina_id}_{idx_r}"] = False
                            st.session_state["gym_editor_df"] = df_sesion
                            guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)
                            st.rerun()

                for pos_s, (idx, row) in enumerate(filas_ej.iterrows()):
                    es_primera_serie = (pos_s == 0)
                    st.markdown("<div style='border-top: 1px solid #283142; margin-top: 6px; padding-top: 6px;'></div>", unsafe_allow_html=True)
                    ult_info = obtener_ultimo_peso_ejercicio(ej_nom, row['serie'])
                    ref_badge = ""
                    if ult_info and ult_info.get("peso_kg", 0) > 0:
                        ref_badge = f"&nbsp;<span style='color: #63B3ED; font-size: 0.78rem; background: rgba(99,179,237,0.12); padding: 2px 7px; border-radius: 4px; font-weight: 500;'>⚡ Última vez: {ult_info['peso_kg']:.1f} kg × {ult_info['reps_reales']} ({ult_info['fecha']})</span>"

                    saved_badge = ""
                    if bool(row.get("guardado", False)):
                        saved_badge = "&nbsp;<span style='color: #2ECC71; font-size: 0.74rem; background: rgba(46,204,113,0.14); padding: 2px 6px; border-radius: 4px; font-weight: 600;'>💾</span>"

                    copy_hint = " <span style='color: #718096; font-size: 0.75rem;'>(se copia al resto)</span>" if es_primera_serie and len(indices_ej) > 1 else ""
                    c_ser_l, c_ser_r = st.columns([2.2, 1])
                    with c_ser_l:
                        st.markdown(f"<span style='color: #2ECC71; font-weight: 700; font-size: 0.95rem;'>Serie {row['serie']}</span> <span style='color: #A0AEC0; font-size: 0.85rem;'>(Obj: {row['reps_objetivo']})</span>{ref_badge}{saved_badge}{copy_hint}", unsafe_allow_html=True)
                    with c_ser_r:
                        key_chk = f"hecha_{rutina_id}_{idx}"
                        if key_chk not in st.session_state:
                            st.session_state[key_chk] = bool(row.get("hecha", False))
                        st.checkbox(
                            "✅ Hecha",
                            key=key_chk,
                            on_change=sync_serie_change,
                            args=(idx, indices_ej, "hecha", "hecha", False)
                        )

                    c_rep, c_kg, c_rir = st.columns(3)
                    with c_rep:
                        k_rep = f"reps_{rutina_id}_{idx}"
                        if k_rep not in st.session_state:
                            st.session_state[k_rep] = int(row["reps_reales"])
                        st.number_input(
                            "Reps",
                            min_value=0,
                            max_value=300,
                            step=1,
                            key=k_rep,
                            on_change=sync_serie_change,
                            args=(idx, indices_ej, "reps_reales", "reps", es_primera_serie)
                        )

                    with c_kg:
                        k_kg = f"peso_{rutina_id}_{idx}"
                        if k_kg not in st.session_state:
                            st.session_state[k_kg] = float(row["peso_kg"])
                        st.number_input(
                            "Kg",
                            min_value=0.0,
                            max_value=500.0,
                            step=0.5,
                            format="%.1f",
                            key=k_kg,
                            on_change=sync_serie_change,
                            args=(idx, indices_ej, "peso_kg", "peso", es_primera_serie)
                        )

                    with c_rir:
                        k_rir = f"rir_{rutina_id}_{idx}"
                        if k_rir not in st.session_state:
                            st.session_state[k_rir] = int(row["rir"])
                        st.number_input(
                            "RIR",
                            min_value=0,
                            max_value=5,
                            step=1,
                            key=k_rir,
                            help="Repeticiones en Reserva",
                            on_change=sync_serie_change,
                            args=(idx, indices_ej, "rir", "rir", es_primera_serie)
                        )

                    k_lum = f"lumbar_{rutina_id}_{idx}"
                    if k_lum not in st.session_state or st.session_state[k_lum] not in OPCIONES_LUMBAR_GYM:
                        st.session_state[k_lum] = row["notas_lumbar"] if row["notas_lumbar"] in OPCIONES_LUMBAR_GYM else OPCIONES_LUMBAR_GYM[0]
                    st.selectbox(
                        "🛡️ Control Lumbar L5-S1",
                        options=OPCIONES_LUMBAR_GYM,
                        key=k_lum,
                        on_change=sync_serie_change,
                        args=(idx, indices_ej, "notas_lumbar", "lumbar", es_primera_serie)
                    )

                st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
                col_b1, col_b2 = st.columns([2, 1])

                with col_b1:
                    cnt_label = f"{ej_hechas}/{ej_total}" if ej_hechas > 0 else f"{ej_total}/{ej_total}"
                    btn_txt = f"💾 Guardar {ej_nom} ({cnt_label})" if not esta_guardado else f"🔄 Actualizar {ej_nom} ({cnt_label})"
                    btn_type = "primary" if not esta_guardado else "secondary"
                    if st.button(btn_txt, key=f"save_btn_{prefix}_{rutina_id}_{b_nom}_{ej_nom}", type=btn_type, width="stretch"):
                        # Si el usuario no marcó ninguna serie individualmente, asumimos que completó todas las series
                        guardar_todas = (ej_hechas == 0)
                        series_guardar = []
                        for idx_r, r_data in filas_ej.iterrows():
                            r_hecha = True if guardar_todas else bool(st.session_state.get(f"hecha_{rutina_id}_{idx_r}", r_data.get("hecha", False)))
                            r_reales = st.session_state.get(f"reps_{rutina_id}_{idx_r}", r_data["reps_reales"])
                            p_kg = st.session_state.get(f"peso_{rutina_id}_{idx_r}", r_data["peso_kg"])
                            r_rir = st.session_state.get(f"rir_{rutina_id}_{idx_r}", r_data["rir"])
                            n_lumbar = st.session_state.get(f"lumbar_{rutina_id}_{idx_r}", r_data["notas_lumbar"])

                            df_sesion.at[idx_r, "reps_reales"] = int(r_reales)
                            df_sesion.at[idx_r, "peso_kg"] = float(p_kg)
                            df_sesion.at[idx_r, "rir"] = int(r_rir)
                            df_sesion.at[idx_r, "notas_lumbar"] = str(n_lumbar)
                            df_sesion.at[idx_r, "hecha"] = r_hecha
                            df_sesion.at[idx_r, "guardado"] = r_hecha
                            if guardar_todas:
                                st.session_state[f"hecha_{rutina_id}_{idx_r}"] = True

                            if r_hecha:
                                series_guardar.append({
                                    "bloque": r_data["bloque"],
                                    "ejercicio": r_data["ejercicio"],
                                    "serie": int(r_data["serie"]),
                                    "reps_objetivo": str(r_data["reps_objetivo"]),
                                    "reps_reales": int(r_reales),
                                    "peso_kg": float(p_kg),
                                    "rir": int(r_rir),
                                    "notas_lumbar": str(n_lumbar)
                                })

                        guardar_ejercicio_gym_db(fecha_sesion, tipo_sesion, b_nom, ej_nom, series_guardar)
                        st.session_state["gym_editor_df"] = df_sesion
                        guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)
                        st.toast(f"✅ ¡{ej_nom} ({len(series_guardar)}/{ej_total} series) guardado!", icon="💾")

                        alertas = [item for item in series_guardar if item["notas_lumbar"] in ["Tensión lumbar", "Molestia (Parar)"]]
                        if alertas:
                            st.warning(f"⚠️ Atención: Has registrado {len(alertas)} serie(s) con tensión/molestia lumbar en {ej_nom}. Recuerda aplicar calor y no forzar.")
                        st.rerun()

                with col_b2:
                    if st.button("⏭️ Omitir", key=f"skip_btn_{prefix}_{rutina_id}_{b_nom}_{ej_nom}", help="Quitar este ejercicio de la sesión de hoy sin guardarlo", width="stretch"):
                        df_nuevo = df_sesion[~mask_ej].reset_index(drop=True)
                        st.session_state["gym_editor_df"] = df_nuevo
                        guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_nuevo, dia_activo=dia_activo_ses)
                        st.toast(f"Ejercicio '{ej_nom}' omitido de la sesión.", icon="⏭️")
                        st.rerun()

                if esta_guardado:
                    st.markdown(
                        f"<div style='background: rgba(46, 204, 113, 0.12); border-left: 3px solid #2ECC71; padding: 6px 10px; border-radius: 4px; margin-top: 8px; font-size: 0.82rem; color: #2ECC71;'>✅ <b>Guardado en BD ({ej_guardadas_cnt}/{ej_total} series).</b> Puedes marcar más series y pulsar 'Actualizar'.</div>",
                        unsafe_allow_html=True
                    )

            total_ejercicios = len(ejercicios_unicos)
            num_guardados = sum(1 for b, e in ejercicios_unicos if bool(df_sesion[(df_sesion["bloque"] == b) & (df_sesion["ejercicio"] == e)]["guardado"].any()))

            # MODO 1: 🎯 Paso a Paso (Uno a Uno)
            if modo_vista == "🎯 Paso a Paso (Uno a Uno)":
                st.caption("Marca solo las series que completes (ej. 2 de 3) y pulsa Guardar en cada ejercicio.")

                if "gym_ejercicio_idx" not in st.session_state:
                    st.session_state["gym_ejercicio_idx"] = 0

                idx_actual = max(0, min(st.session_state["gym_ejercicio_idx"], total_ejercicios - 1))
                st.session_state["gym_ejercicio_idx"] = idx_actual

                # Barra de progreso y estado
                st.progress(num_guardados / total_ejercicios)
                st.caption(f"📊 Progreso: **{num_guardados} de {total_ejercicios}** ejercicios guardados en BD")

                # Barra de navegación entre ejercicios
                def label_ej(i):
                    b, e = ejercicios_unicos[i]
                    tot_s, hech_s, g_any, g_cnt = estado_ejercicio_hechas(b, e)
                    ic = "✅" if g_any and hech_s == tot_s else ("🔶" if hech_s > 0 or g_any else "⏳")
                    return f"{ic} {i+1}. {e} ({hech_s}/{tot_s})"

                c_sel, c_prev, c_next = st.columns([2, 1, 1])
                k_sel_step = f"gym_select_step_{rutina_id}"
                st.session_state[k_sel_step] = idx_actual

                def _on_step_select():
                    st.session_state["gym_ejercicio_idx"] = st.session_state[k_sel_step]

                def _on_step_delta(delta):
                    nuevo_i = max(0, min(st.session_state["gym_ejercicio_idx"] + delta, total_ejercicios - 1))
                    st.session_state["gym_ejercicio_idx"] = nuevo_i
                    st.session_state[k_sel_step] = nuevo_i

                with c_sel:
                    st.selectbox(
                        "Ir al ejercicio:",
                        options=range(total_ejercicios),
                        format_func=label_ej,
                        key=k_sel_step,
                        on_change=_on_step_select
                    )

                with c_prev:
                    st.write("")
                    st.button("⬅️ Anterior", disabled=(idx_actual == 0), width="stretch", key="step_prev_btn", on_click=_on_step_delta, args=(-1,))

                with c_next:
                    st.write("")
                    st.button("Siguiente ➡️", disabled=(idx_actual >= total_ejercicios - 1), width="stretch", key="step_next_btn", on_click=_on_step_delta, args=(1,))

                # Renderizado del ejercicio seleccionado
                b_curr, ej_curr = ejercicios_unicos[idx_actual]
                tot_c, hech_c, g_curr, _ = estado_ejercicio_hechas(b_curr, ej_curr)
                st.markdown(f"#### {'✅' if g_curr else '🏋️'} {ej_curr}  <span style='color: #A0AEC0; font-size: 0.9rem;'>({b_curr})</span>", unsafe_allow_html=True)
                
                render_series_ejercicio(b_curr, ej_curr, prefix="step")

            # MODO 2: 📱 Tarjetas Móviles (Recomendado)
            elif modo_vista == "📱 Tarjetas Móviles (Recomendado)":
                st.caption("Marca ✅ Hecha en cada serie que completes (ej. 2 de 3) y guarda cada ejercicio individualmente.")

                st.progress(num_guardados / total_ejercicios)
                st.caption(f"📊 Progreso: **{num_guardados} de {total_ejercicios}** ejercicios guardados en BD")

                for b_nom, ej_nom in ejercicios_unicos:
                    ej_tot, ej_hech, g_any, g_cnt = estado_ejercicio_hechas(b_nom, ej_nom)
                    if g_any and ej_hech < ej_tot:
                        tag_estado = f"✅ [{g_cnt}/{ej_tot} guardadas]"
                    elif g_any:
                        tag_estado = "✅ [Guardado]"
                    elif ej_hech > 0:
                        tag_estado = f"🔶 [{ej_hech}/{ej_tot} hechas]"
                    else:
                        tag_estado = "⬜"

                    exp_label = f"{tag_estado} 🏋️ {ej_nom}  ·  {ej_tot} series ({b_nom})"
                    exp_kwargs = {"expanded": False}
                    if EXPANDER_SUPPORTS_KEY:
                        exp_kwargs["key"] = f"exp_{rutina_id}_{b_nom}_{ej_nom}"
                    with st.expander(exp_label, **exp_kwargs):
                        render_series_ejercicio(b_nom, ej_nom, prefix="card")

            # MODO 3: 💻 Hoja de Cálculo
            else:
                st.caption("Marca '✅ Hecha' en las series completadas, ajusta reps/kg/RIR y estado lumbar directamente.")
                column_config = {
                    "hecha": st.column_config.CheckboxColumn("✅ Hecha", default=False),
                    "guardado": st.column_config.CheckboxColumn("Guardado en BD", disabled=True),
                    "bloque": st.column_config.TextColumn("Bloque", disabled=True),
                    "ejercicio": st.column_config.TextColumn("Ejercicio", disabled=True),
                    "serie": st.column_config.NumberColumn("Serie", disabled=True, format="%d"),
                    "reps_objetivo": st.column_config.TextColumn("Obj.", disabled=True),
                    "reps_reales": st.column_config.NumberColumn("Reps Reales", min_value=0, step=1, required=True),
                    "peso_kg": st.column_config.NumberColumn("Peso (kg)", min_value=0.0, step=0.5, format="%.1f kg", required=True),
                    "rir": st.column_config.NumberColumn("RIR", min_value=0, max_value=5, step=1, help="Repeticiones en Reserva"),
                    "notas_lumbar": st.column_config.SelectboxColumn(
                        "Control Lumbar L5-S1",
                        options=OPCIONES_LUMBAR_GYM,
                        required=True,
                        help="Elige tu nivel de confort lumbar para esta serie"
                    )
                }

                edited_df = st.data_editor(
                    df_sesion,
                    column_config=column_config,
                    column_order=["hecha", "guardado", "bloque", "ejercicio", "serie", "reps_objetivo", "reps_reales", "peso_kg", "rir", "notas_lumbar"],
                    width="stretch",
                    num_rows="dynamic",
                    hide_index=True,
                    key=f"gym_live_editor_{rutina_id}"
                )
                if not edited_df.equals(df_sesion):
                    st.session_state["gym_editor_df"] = edited_df
                    df_sesion = edited_df
                    guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)

            # Acciones Globales al final de la sesión
            st.markdown("<div style='border-top: 2px solid #283142; margin-top: 20px; margin-bottom: 14px;'></div>", unsafe_allow_html=True)
            
            col_save_all, col_finish, col_clear = st.columns([1.5, 1.5, 1])

            with col_save_all:
                if num_guardados < total_ejercicios:
                    if st.button("💾 Guardar todos los pendientes", type="secondary", width="stretch", help="Guarda en la BD los ejercicios pendientes (respetando las series marcadas como 'Hecha')"):
                        try:
                            if modo_vista == "💻 Hoja de Cálculo" and edited_df is not None:
                                df_sesion = edited_df

                            for b_nom, ej_nom in ejercicios_unicos:
                                m = (df_sesion["bloque"] == b_nom) & (df_sesion["ejercicio"] == ej_nom)
                                if not df_sesion[m]["guardado"].any():
                                    filas_m = df_sesion[m]
                                    alguna_hecha = any(
                                        bool(st.session_state.get(f"hecha_{rutina_id}_{idx_r}", r_d.get("hecha", False)))
                                        if modo_vista != "💻 Hoja de Cálculo" else bool(r_d.get("hecha", False))
                                        for idx_r, r_d in filas_m.iterrows()
                                    )
                                    series_pend = []
                                    for idx_r, r_data in filas_m.iterrows():
                                        if modo_vista != "💻 Hoja de Cálculo":
                                            r_hecha = True if not alguna_hecha else bool(st.session_state.get(f"hecha_{rutina_id}_{idx_r}", r_data.get("hecha", False)))
                                            r_reales = st.session_state.get(f"reps_{rutina_id}_{idx_r}", r_data["reps_reales"])
                                            p_kg = st.session_state.get(f"peso_{rutina_id}_{idx_r}", r_data["peso_kg"])
                                            r_rir = st.session_state.get(f"rir_{rutina_id}_{idx_r}", r_data["rir"])
                                            n_lumbar = st.session_state.get(f"lumbar_{rutina_id}_{idx_r}", r_data["notas_lumbar"])
                                        else:
                                            r_hecha = True if not alguna_hecha else bool(r_data.get("hecha", False))
                                            r_reales = r_data["reps_reales"]
                                            p_kg = r_data["peso_kg"]
                                            r_rir = r_data["rir"]
                                            n_lumbar = r_data["notas_lumbar"]

                                        df_sesion.at[idx_r, "reps_reales"] = int(r_reales)
                                        df_sesion.at[idx_r, "peso_kg"] = float(p_kg)
                                        df_sesion.at[idx_r, "rir"] = int(r_rir)
                                        df_sesion.at[idx_r, "notas_lumbar"] = str(n_lumbar)
                                        df_sesion.at[idx_r, "hecha"] = r_hecha
                                        df_sesion.at[idx_r, "guardado"] = r_hecha

                                        if r_hecha:
                                            series_pend.append({
                                                "bloque": r_data["bloque"],
                                                "ejercicio": r_data["ejercicio"],
                                                "serie": int(r_data["serie"]),
                                                "reps_objetivo": str(r_data["reps_objetivo"]),
                                                "reps_reales": int(r_reales),
                                                "peso_kg": float(p_kg),
                                                "rir": int(r_rir),
                                                "notas_lumbar": str(n_lumbar)
                                            })

                                    guardar_ejercicio_gym_db(fecha_sesion, tipo_sesion, b_nom, ej_nom, series_pend)

                            st.session_state["gym_editor_df"] = df_sesion
                            guardar_borrador_gym(fecha_sesion, tipo_sesion, rutina_id, df_sesion, dia_activo=dia_activo_ses)
                            st.toast("✅ ¡Todos los ejercicios pendientes guardados!", icon="💾")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error al guardar ejercicios pendientes: {str(e)}")
                else:
                    st.markdown("<div style='text-align: center; padding-top: 8px; color: #2ECC71; font-weight: 600;'>✅ Todos los ejercicios guardados</div>", unsafe_allow_html=True)

            with col_finish:
                btn_fin_type = "primary" if num_guardados > 0 else "secondary"
                if st.button("🏁 Finalizar Sesión", type=btn_fin_type, width="stretch", help="Concluye la sesión. Los ejercicios no realizados no se guardan en la BD."):
                    if num_guardados > 0:
                        limpiar_borrador_gym()
                        for k_del in ["gym_editor_df", "gym_dia_activo", "gym_ejercicio_idx"]:
                            st.session_state.pop(k_del, None)
                        st.toast(f"🎉 ¡Sesión finalizada! Se guardaron {num_guardados} ejercicio(s).", icon="🏁")
                        st.session_state["seccion_activa"] = "menu"
                        st.rerun()
                    else:
                        st.warning("⚠️ No has guardado ningún ejercicio todavía. Pulsa 'Guardar' en los que hayas hecho, o 'Descartar' si no vas a entrenar hoy.")

            with col_clear:
                if st.button("🗑️ Descartar", width="stretch", help="Descarta el borrador completo de la rutina sin guardar"):
                    limpiar_borrador_gym()
                    for k_del in ["gym_editor_df", "gym_dia_activo", "gym_ejercicio_idx"]:
                        st.session_state.pop(k_del, None)
                    st.rerun()

# ==========================================
# SECCIÓN 2: 🧗 ROCÓDROMO
# ==========================================
elif seccion == "climb":
    st.markdown("#### 🧗 Registro Rápido en Rocódromo")
    st.caption("Añade cada vía o bloque sobre la marcha con control de impacto y L5-S1.")

    col_m1, col_m2 = st.columns([1, 1])
    with col_m1:
        fecha_climb = st.date_input("📅 Fecha", value=datetime.date.today(), key="climb_date_picker")
    with col_m2:
        modalidad = st.radio("🧗 Modalidad", ["Boulder", "Cuerda"], horizontal=True, key="climb_modalidad")

    # Función auxiliar para guardar registros de escalada
    def registrar_escalada(fecha_val, mod_val, grd_val, orden_val, ints_val, res_val, sens_val, nots_val):
        try:
            conn_climb = get_db_connection()
            with conn_climb:
                conn_climb.execute("""
                    INSERT INTO registros_escalada 
                    (fecha, modalidad, grado, orden_dificultad, intentos, resultado, sensacion_fisica, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(fecha_val),
                    mod_val,
                    grd_val,
                    int(orden_val),
                    int(ints_val),
                    res_val,
                    sens_val,
                    str(nots_val)
                ))
            conn_climb.close()
            st.success(f"✅ ¡{mod_val} '{grd_val}' ({res_val}) registrado con éxito!")
            if "Molestia L5-S1" in sens_val:
                st.error("🚨 ALERTA L5-S1: Has reportado molestia lumbar. Evita caídas al colchón y considera terminar la sesión de hoy.")
            st.rerun()
        except Exception as e_reg:
            st.error(f"Error al registrar: {str(e_reg)}")

    # Selector de formato de entrada
    st.markdown("##### 📝 Registro de Pegues")
    modo_entrada_climb = st.radio(
        "Formato de Entrada:",
        ["📱 Tarjetas de Grados (Recomendado)", "📝 Formulario Simple"],
        horizontal=True,
        index=0,
        key="climb_modo_entrada"
    )

    EMOJI_COLORES_BOULDER = {
        "Amarillo": "🟡",
        "Blanco": "⚪",
        "Verde": "🟢",
        "Azul": "🔵",
        "Rojo": "🔴",
        "Rosa": "🌸",
        "Marrón": "🟤"
    }

    if modo_entrada_climb == "📱 Tarjetas de Grados (Recomendado)":
        st.caption("Toca en el color o grado que acabas de escalar para desplegar la introducción de datos.")
        
        if modalidad == "Boulder":
            for idx_b, color_nom in enumerate(COLORES_BOULDER, start=1):
                emoji_c = EMOJI_COLORES_BOULDER.get(color_nom, "🧗")
                with st.expander(f"{emoji_c} Bloque {color_nom}  ·  (Nivel {idx_b})", expanded=False):
                    col_b1, col_b2 = st.columns(2)
                    with col_b1:
                        ints_b = st.number_input("🔁 Pegues / Intentos:", min_value=1, max_value=50, value=1, step=1, key=f"int_b_{color_nom}")
                        res_b = st.selectbox("🎯 Resultado / Estilo:", RESULTADOS_BOULDER, index=1, key=f"res_b_{color_nom}")
                    with col_b2:
                        sens_b = st.selectbox("🛡️ Control Físico / L5-S1:", SENSACIONES_BOULDER, index=0, key=f"sens_b_{color_nom}")
                        not_b = st.text_input("💬 Notas (opcional):", placeholder="Ej: desplome con talón", key=f"not_b_{color_nom}")

                    if st.button(f"➕ Registrar Bloque {color_nom}", key=f"btn_b_{color_nom}", type="primary", width="stretch"):
                        registrar_escalada(fecha_climb, "Boulder", color_nom, idx_b, ints_b, res_b, sens_b, not_b)
        else:
            for idx_c, grado_nom in enumerate(GRADOS_CUERDA, start=1):
                with st.expander(f"🧗 Vía Grado {grado_nom}  ·  (Dificultad {idx_c})", expanded=False):
                    col_c1, col_c2 = st.columns(2)
                    with col_c1:
                        ints_c = st.number_input("🔁 Pegues / Intentos:", min_value=1, max_value=50, value=1, step=1, key=f"int_c_{grado_nom}")
                        res_c = st.selectbox("🎯 Resultado / Estilo:", RESULTADOS_CUERDA, index=2, key=f"res_c_{grado_nom}")
                    with col_c2:
                        sens_c = st.selectbox("🛡️ Control Físico / L5-S1:", SENSACIONES_CUERDA, index=0, key=f"sens_c_{grado_nom}")
                        not_c = st.text_input("💬 Notas (opcional):", placeholder="Ej: reposo en chapa 3", key=f"not_c_{grado_nom}")

                    if st.button(f"➕ Registrar Vía {grado_nom}", key=f"btn_c_{grado_nom}", type="primary", width="stretch"):
                        registrar_escalada(fecha_climb, "Cuerda", grado_nom, idx_c, ints_c, res_c, sens_c, not_c)
    else:
        # Formulario estándar
        with st.form("form_escalada", clear_on_submit=True):
            col_f1, col_f2 = st.columns([1, 1])
            if modalidad == "Boulder":
                with col_f1:
                    grado = st.selectbox("🎨 Color / Grado Boulder:", COLORES_BOULDER, index=2)
                    orden_dificultad = COLORES_BOULDER.index(grado) + 1
                    intentos = st.number_input("🔁 Pegues / Intentos:", min_value=1, max_value=50, value=1, step=1)
                with col_f2:
                    resultado = st.selectbox("🎯 Resultado / Estilo:", RESULTADOS_BOULDER, index=1)
                    sensacion_fisica = st.selectbox("🛡️ Control Físico / L5-S1:", SENSACIONES_BOULDER, index=0)
            else:
                with col_f1:
                    grado = st.selectbox("🔢 Grado Francés:", GRADOS_CUERDA, index=5)
                    orden_dificultad = GRADOS_CUERDA.index(grado) + 1
                    intentos = st.number_input("🔁 Pegues / Intentos:", min_value=1, max_value=50, value=1, step=1)
                with col_f2:
                    resultado = st.selectbox("🎯 Resultado / Estilo:", RESULTADOS_CUERDA, index=2)
                    sensacion_fisica = st.selectbox("🛡️ Control Físico / L5-S1:", SENSACIONES_CUERDA, index=0)

            notas_climb = st.text_input("💬 Notas opcionales:", placeholder="Ej: vía con crux al final")
            submitted = st.form_submit_button("➕ Registrar Pegue / Vía", type="primary", width="stretch")

            if submitted:
                registrar_escalada(fecha_climb, modalidad, grado, orden_dificultad, intentos, resultado, sensacion_fisica, notas_climb)

    st.markdown("---")

    # Resumen de la sesión del día actual
    conn = get_db_connection()
    df_hoy = pd.read_sql_query(
        "SELECT id, modalidad, grado, orden_dificultad, intentos, resultado, sensacion_fisica, notas FROM registros_escalada WHERE fecha = ? ORDER BY id DESC",
        conn,
        params=(str(fecha_climb),)
    )
    conn.close()

    col_res_tit, col_res_opt = st.columns([1.5, 1])
    with col_res_tit:
        st.markdown(f"##### 📋 Resumen de la Sesión ({fecha_climb})")
    with col_res_opt:
        modo_resumen_climb = st.radio(
            "Vista:",
            ["📱 Tarjetas", "💻 Tabla"],
            horizontal=True,
            index=0,
            key="climb_modo_resumen",
            label_visibility="collapsed"
        )

    if not df_hoy.empty:
        # Métricas en cuadrícula 2x2 para smartphone
        m1, m2 = st.columns(2)
        total_vias = len(df_hoy)
        total_intentos = int(df_hoy["intentos"].sum())
        tops = len(df_hoy[df_hoy["resultado"].fillna("").astype(str).str.contains("Flash|Top|Encadenad", case=False, na=False)])
        alertas_l5 = len(df_hoy[df_hoy["sensacion_fisica"].fillna("").astype(str).str.contains("Molestia L5-S1", case=False, na=False)])

        with m1:
            st.markdown(f"""<div class="metric-card"><h4>Pegues Totales</h4><div class="metric-value">{total_vias}</div></div>""", unsafe_allow_html=True)
        with m2:
            st.markdown(f"""<div class="metric-card"><h4>Encadenes</h4><div class="metric-value">{tops}</div></div>""", unsafe_allow_html=True)

        m3, m4 = st.columns(2)
        with m3:
            st.markdown(f"""<div class="metric-card"><h4>Intentos Acum.</h4><div class="metric-value">{total_intentos}</div></div>""", unsafe_allow_html=True)
        with m4:
            color_badge = "badge-danger" if alertas_l5 > 0 else "badge-ok"
            st.markdown(f"""<div class="metric-card"><h4>Estado L5-S1</h4><div class="metric-value"><span class="{color_badge}">{"⚠️ Molestia" if alertas_l5 > 0 else "OK"}</span></div></div>""", unsafe_allow_html=True)

        if modo_resumen_climb == "📱 Tarjetas":
            for _, r_climb in df_hoy.iterrows():
                id_item = r_climb["id"]
                mod_item = str(r_climb.get("modalidad") or "")
                grd_item = str(r_climb.get("grado") or "")
                res_item = str(r_climb.get("resultado") or "")
                int_item = int(r_climb.get("intentos") or 1)
                sen_item = str(r_climb.get("sensacion_fisica") or "")
                not_item = r_climb.get("notas", "")

                color_hex = HEX_COLORES_BOULDER.get(grd_item, "#3498DB") if mod_item == "Boulder" else "#2ECC71"
                icono_item = "🧗 Boulder" if mod_item == "Boulder" else "🧗 Cuerda"
                pegues_str = f"{int_item} pegue" if int_item == 1 else f"{int_item} pegues"

                with st.expander(f"{icono_item}: {grd_item} · {res_item} ({pegues_str})", expanded=False):
                    c_det1, c_det2 = st.columns(2)
                    with c_det1:
                        st.markdown(f"**Modalidad:** {mod_item}")
                        st.markdown(f"**Grado / Color:** <span style='color:{color_hex}; font-weight:bold;'>● {grd_item}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Intentos:** {int_item}")
                    with c_det2:
                        st.markdown(f"**Resultado:** {res_item}")
                        badge_cls = "badge-danger" if "Molestia" in sen_item else ("badge-warning" if "Piedras" in sen_item or "cargados" in sen_item else "badge-ok")
                        st.markdown(f"**Sensación:** <span class='{badge_cls}'>{sen_item}</span>", unsafe_allow_html=True)

                    if not_item and str(not_item).strip():
                        st.markdown(f"**Notas:** *{not_item}*")

                    if st.button("🗑️ Eliminar este pegue", key=f"del_pegue_{id_item}", width="stretch"):
                        try:
                            conn_d = get_db_connection()
                            with conn_d:
                                conn_d.execute("DELETE FROM registros_escalada WHERE id = ?", (int(id_item),))
                            conn_d.close()
                            st.success("Pegue eliminado.")
                            st.rerun()
                        except Exception as e_del:
                            st.error(f"Error al eliminar: {str(e_del)}")
        else:
            st.dataframe(
                df_hoy.drop(columns=["orden_dificultad"]),
                width="stretch",
                hide_index=True
            )
    else:
        st.info(f"No hay bloques ni vías registradas para el día {fecha_climb}.")

# ==========================================
# SECCIÓN 3: 📈 ESTADÍSTICAS Y GRÁFICAS
# ==========================================
elif seccion == "stats":
    st.markdown("#### 📈 Panel de Estadísticas y Progresión")

    conn = get_db_connection()
    df_gym_all = pd.read_sql_query("SELECT * FROM registros_gym ORDER BY fecha ASC", conn)
    df_climb_all = pd.read_sql_query("SELECT * FROM registros_escalada ORDER BY fecha ASC, orden_dificultad ASC", conn)
    conn.close()

    # --- Resumen de Salud Lumbar y Pump ---
    st.markdown("##### 🛡️ Monitor de Salud Lumbar y Fatiga de Antebrazos")
    
    # Contabilizar alertas de forma segura frente a nulos
    alertas_lumbar_gym = 0
    if not df_gym_all.empty and "notas_lumbar" in df_gym_all.columns:
        alertas_lumbar_gym = len(df_gym_all[df_gym_all["notas_lumbar"].fillna("").astype(str).isin(["Tensión lumbar", "Molestia (Parar)"])])

    alertas_lumbar_climb = 0
    alertas_pump_climb = 0
    if not df_climb_all.empty and "sensacion_fisica" in df_climb_all.columns:
        sens_str = df_climb_all["sensacion_fisica"].fillna("").astype(str)
        alertas_lumbar_climb = len(df_climb_all[sens_str.str.contains("Molestia L5-S1", case=False, na=False)])
        alertas_pump_climb = len(df_climb_all[sens_str.str.contains("Antebrazos como piedras", case=False, na=False)])

    total_alertas_l5 = alertas_lumbar_gym + alertas_lumbar_climb

    c_s1, c_s2, c_s3 = st.columns(3)
    with c_s1:
        st.markdown(f"""
        <div class="metric-card">
            <h4>Alertas L5-S1 Totales</h4>
            <div class="metric-value">
                <span class="{'badge-danger' if total_alertas_l5 > 0 else 'badge-ok'}">{total_alertas_l5}</span>
            </div>
            <small style="color: #718096;">Gym: {alertas_lumbar_gym} | Escalada: {alertas_lumbar_climb}</small>
        </div>
        """, unsafe_allow_html=True)

    with c_s2:
        st.markdown(f"""
        <div class="metric-card">
            <h4>Pump Extremo (Piedras)</h4>
            <div class="metric-value">
                <span class="{'badge-warning' if alertas_pump_climb > 0 else 'badge-ok'}">{alertas_pump_climb}</span>
            </div>
            <small style="color: #718096;">Sesiones con fatiga máxima</small>
        </div>
        """, unsafe_allow_html=True)

    with c_s3:
        sesiones_seguras = (len(df_gym_all) + len(df_climb_all)) - (total_alertas_l5 + alertas_pump_climb)
        st.markdown(f"""
        <div class="metric-card">
            <h4>Series/Vías Sin Dolor</h4>
            <div class="metric-value">
                <span class="badge-ok">{max(0, sesiones_seguras)}</span>
            </div>
            <small style="color: #718096;">Ejecución limpia</small>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # --- SECCIÓN GIMNASIO ---
    st.markdown("##### 🏋️ Evolución en Gimnasio")
    if not df_gym_all.empty:
        df_gym_clean = df_gym_all.copy()
        df_gym_clean["ejercicio"] = df_gym_clean["ejercicio"].fillna("Sin nombre").astype(str)
        df_gym_clean["fecha"] = df_gym_clean["fecha"].fillna("").astype(str)
        df_gym_clean["peso_kg"] = pd.to_numeric(df_gym_clean["peso_kg"], errors="coerce").fillna(0.0)
        df_gym_clean["reps_reales"] = pd.to_numeric(df_gym_clean["reps_reales"], errors="coerce").fillna(0)

        ejercicios_disponibles = sorted(df_gym_clean["ejercicio"].unique().tolist())
        # Seleccionar por defecto un ejercicio con carga (>0 kg) o más registros para mostrar progresión real al entrar
        default_ej_idx = 0
        resumen_ej = df_gym_clean.groupby("ejercicio").agg(max_p=("peso_kg", "max"), cnt=("id", "count"))
        con_peso = resumen_ej[resumen_ej["max_p"] > 0].sort_values(by=["cnt", "max_p"], ascending=False)
        if not con_peso.empty:
            ej_top = con_peso.index[0]
            if ej_top in ejercicios_disponibles:
                default_ej_idx = ejercicios_disponibles.index(ej_top)

        ej_seleccionado = st.selectbox(
            "Selecciona Ejercicio para Analizar:",
            ejercicios_disponibles,
            index=default_ej_idx,
            key="stats_ej_select"
        )

        df_ej = df_gym_clean[df_gym_clean["ejercicio"] == ej_seleccionado].copy()
        plotly_cfg = {"displayModeBar": False, "responsive": True}

        try:
            # Gráfica 1: Peso Máximo por fecha
            df_max_peso = df_ej.groupby("fecha", as_index=False)["peso_kg"].max().sort_values("fecha")
            fig_peso = px.line(
                df_max_peso,
                x="fecha",
                y="peso_kg",
                markers=True,
                title=f"Evolución Peso Máximo (kg) - {ej_seleccionado}",
                labels={"fecha": "Fecha", "peso_kg": "Peso Máximo (kg)"}
            )
            fig_peso.update_traces(
                line=dict(color="#2ECC71", width=3),
                marker=dict(size=9, color="#2ECC71", symbol="circle")
            )
            apply_plotly_dark_theme(fig_peso)
            fig_peso.update_xaxes(type="category")
            st.plotly_chart(fig_peso, width="stretch", theme=None, config=plotly_cfg)

            # Gráfica 2: Volumen Total (si hay peso) o Repeticiones Totales (si es peso corporal = 0 kg)
            if df_ej["peso_kg"].max() > 0:
                df_ej["volumen"] = df_ej["peso_kg"] * df_ej["reps_reales"]
                df_volumen = df_ej.groupby("fecha", as_index=False)["volumen"].sum().sort_values("fecha")
                y_col = "volumen"
                y_label = "Volumen (kg)"
                tit_vol = f"Volumen Total por Sesión (Peso × Reps) - {ej_seleccionado}"
            else:
                df_volumen = df_ej.groupby("fecha", as_index=False)["reps_reales"].sum().sort_values("fecha")
                y_col = "reps_reales"
                y_label = "Repeticiones / Segundos"
                tit_vol = f"Repeticiones / Tiempo Total por Sesión - {ej_seleccionado}"

            fig_vol = px.bar(
                df_volumen,
                x="fecha",
                y=y_col,
                title=tit_vol,
                labels={"fecha": "Fecha", y_col: y_label}
            )
            fig_vol.update_traces(marker_color="#3498DB")
            apply_plotly_dark_theme(fig_vol)
            fig_vol.update_xaxes(type="category")
            st.plotly_chart(fig_vol, width="stretch", theme=None, config=plotly_cfg)
        except Exception as e_g:
            st.error(f"Error al generar gráficas de gimnasio: {str(e_g)}")
    else:
        st.info("Aún no hay registros de gimnasio para mostrar gráficas.")

    st.markdown("---")

    # --- SECCIÓN ROCÓDROMO ---
    st.markdown("##### 🧗 Rendimiento en Escalada")
    plotly_cfg_climb = {"displayModeBar": False, "responsive": True}

    vista_climb_stats = st.radio(
        "Gráfica de Escalada:",
        ["🧗 Boulder (Pirámide de Colores)", "🧗 Cuerda (Grados Franceses)"],
        horizontal=True,
        key="stats_climb_mode"
    )

    if vista_climb_stats == "🧗 Boulder (Pirámide de Colores)":
        df_boulder = df_climb_all[df_climb_all["modalidad"] == "Boulder"].copy()
        if not df_boulder.empty:
            try:
                conteos = df_boulder["grado"].fillna("").astype(str).value_counts()
                boulder_counts = pd.DataFrame({
                    "Color": COLORES_BOULDER,
                    "Cantidad": [int(conteos.get(c, 0)) for c in COLORES_BOULDER]
                })

                bar_colors = [HEX_COLORES_BOULDER.get(c, "#888888") for c in boulder_counts["Color"]]

                fig_boulder = go.Figure(
                    data=[
                        go.Bar(
                            x=boulder_counts["Color"].tolist(),
                            y=boulder_counts["Cantidad"].tolist(),
                            marker=dict(
                                color=bar_colors,
                                line=dict(color="#FFFFFF", width=1)
                            ),
                            text=boulder_counts["Cantidad"].tolist(),
                            textposition="auto"
                        )
                    ]
                )
                fig_boulder.update_layout(
                    title="Pirámide de Bloques por Color (Dificultad Creciente →)",
                    xaxis_title="Color del Bloque",
                    yaxis_title="Cantidad Escalada",
                    xaxis=dict(categoryorder="array", categoryarray=COLORES_BOULDER)
                )
                apply_plotly_dark_theme(fig_boulder)
                st.plotly_chart(fig_boulder, width="stretch", theme=None, config=plotly_cfg_climb)
            except Exception as e_b:
                st.error(f"Error al generar gráfica Boulder: {str(e_b)}")
        else:
            st.info("Aún no hay bloques de Boulder registrados.")
    else:
        df_cuerda = df_climb_all[df_climb_all["modalidad"] == "Cuerda"].copy()
        if not df_cuerda.empty:
            try:
                df_cuerda["grado"] = df_cuerda["grado"].fillna("?").astype(str)
                df_cuerda["resultado"] = df_cuerda["resultado"].fillna("Sin especificar").astype(str)
                df_cuerda["orden_dificultad"] = pd.to_numeric(df_cuerda["orden_dificultad"], errors="coerce").fillna(0)
                cuerda_group = df_cuerda.groupby(["grado", "orden_dificultad", "resultado"]).size().reset_index(name="cantidad")
                cuerda_group = cuerda_group.sort_values(by="orden_dificultad")

                fig_cuerda = px.bar(
                    cuerda_group,
                    x="grado",
                    y="cantidad",
                    color="resultado",
                    title="Vías de Cuerda por Grado y Resultado",
                    labels={"grado": "Grado Francés", "cantidad": "Número de Vías", "resultado": "Estilo / Resultado"},
                    category_orders={"grado": GRADOS_CUERDA}
                )
                apply_plotly_dark_theme(fig_cuerda)
                fig_cuerda.update_layout(barmode="stack")
                st.plotly_chart(fig_cuerda, width="stretch", theme=None, config=plotly_cfg_climb)
            except Exception as e_c:
                st.error(f"Error al generar gráfica Cuerda: {str(e_c)}")
        else:
            st.info("Aún no hay vías de Cuerda registradas.")

# ==========================================
# SECCIÓN 4: 🗂️ HISTORIAL Y BACKUPS
# ==========================================
elif seccion == "history":
    st.markdown("#### 🗂️ Historial de Registros y Copias de Seguridad")

    conn = get_db_connection()
    df_gym = pd.read_sql_query("SELECT * FROM registros_gym ORDER BY id DESC", conn)
    df_climb = pd.read_sql_query("SELECT * FROM registros_escalada ORDER BY id DESC", conn)
    conn.close()

    subtab_h_gym, subtab_h_climb, subtab_manage = st.tabs([
        "🏋️ Historial Gimnasio",
        "🧗 Historial Escalada",
        "⚙️ Gestión & Exportación"
    ])

    with subtab_h_gym:
        st.write(f"**Total series registradas:** {len(df_gym)}")
        st.dataframe(df_gym, width="stretch", hide_index=True)

    with subtab_h_climb:
        st.write(f"**Total vías/bloques registrados:** {len(df_climb)}")
        st.dataframe(df_climb, width="stretch", hide_index=True)

    with subtab_manage:
        st.markdown("##### 📥 Descargar Copias de Seguridad (.CSV)")
        c_csv1, c_csv2 = st.columns(2)
        today_str = datetime.date.today().strftime("%Y%m%d")

        with c_csv1:
            csv_gym = df_gym.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Descargar Gimnasio (.csv)",
                data=csv_gym,
                file_name=f"gym_backup_{today_str}.csv",
                mime="text/csv",
                width="stretch"
            )

        with c_csv2:
            csv_climb = df_climb.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Descargar Escalada (.csv)",
                data=csv_climb,
                file_name=f"escalada_backup_{today_str}.csv",
                mime="text/csv",
                width="stretch"
            )

        st.markdown("---")
        st.markdown("##### 🗑️ Eliminar Registro Erróneo por ID")
        del_col1, del_col2, del_col3 = st.columns([1, 1, 1])

        with del_col1:
            tabla_del = st.selectbox("Seleccionar Tabla:", ["registros_gym", "registros_escalada"])
        with del_col2:
            id_del = st.number_input("ID del registro a eliminar:", min_value=1, step=1)
        with del_col3:
            st.write("")
            st.write("")
            if st.button("🗑️ Eliminar Registro", type="secondary", width="stretch"):
                try:
                    conn = get_db_connection()
                    with conn:
                        cursor = conn.execute(f"DELETE FROM {tabla_del} WHERE id = ?", (int(id_del),))
                        afectados = cursor.rowcount
                    conn.close()
                    if afectados > 0:
                        st.success(f"Registro con ID {id_del} eliminado de '{tabla_del}'.")
                        st.rerun()
                    else:
                        st.warning(f"No se encontró ningún registro con ID {id_del} en '{tabla_del}'.")
                except Exception as e:
                    st.error(f"Error al eliminar: {str(e)}")

        st.markdown("---")
        st.caption(f"📁 Ruta de base de datos activa: `{DB_FILE.resolve()}` | Persistido en volumen Docker.")

# ==========================================
# SECCIÓN 5: 💡 GUÍA & AYUDA: PEDIR RUTINAS A GEMINI
# ==========================================
if seccion == "help_gemini":
    st.markdown("#### 💡 Cómo pedir una nueva rutina a Gemini")
    st.caption("Copia este prompt, pégalo en Gemini y obtendrás el JSON 100% compatible con la app.")

    st.markdown("""
    > [!TIP]
    > **Gemini generará un código JSON exacto**. Solo tendrás que copiarlo, entrar en **🏋️ Gimnasio**, pegarlo en la caja de texto y pulsar **Cargar Rutina desde JSON**.
    """)

    st.markdown("##### 1. Prompt listo para copiar:")
    prompt_texto = """Actúa como un entrenador personal de fuerza especializado en escalada y biomecánica con protección estricta de la columna lumbar (patología L5-S1 / discopatía).

Quiero una rutina para hoy con las siguientes características:
- Objetivo: [Fuerza / Hipertrofia / Torso / Pierna / Antagonistas para escalada]
- Nivel de fatiga actual: [Bajo / Moderado / Alto]
- Restricciones L5-S1: Cero compresión axial pesada sobre la columna. Nada de sentadillas con barra trasnuca ni peso muerto convencional pesado. Preferencia por ejercicios con apoyo de pecho, unilaterales y trabajo de core anti-movimiento.

Genera la respuesta ÚNICAMENTE con un bloque de código JSON con esta estructura exacta para que pueda importarlo directamente en mi aplicación:

```json
{
  "fecha": "2026-10-18",
  "tipo_sesion": "Gym - Torso & Antagonistas L5-S1",
  "ejercicios": [
    {
      "bloque": "Calentamiento & Activación",
      "nombre": "Deadbug Estático",
      "series": 3,
      "reps_objetivo": 10,
      "peso_sugerido": 0.0,
      "lumbar_tip": "Presionar la zona lumbar plana contra el suelo; sin arco."
    },
    {
      "bloque": "Fuerza Principal",
      "nombre": "Remo con Pecho Apoyado",
      "series": 4,
      "reps_objetivo": 8,
      "peso_sugerido": 45.0,
      "lumbar_tip": "Pecho firme contra el banco a 30-45°. Cero tirón lumbar."
    },
    {
      "bloque": "Accesorios",
      "nombre": "Press Militar Half-Kneeling",
      "series": 3,
      "reps_objetivo": 10,
      "peso_sugerido": 16.0,
      "lumbar_tip": "Glúteo de la pierna retrasada bloqueado para fijar la pelvis."
    }
  ]
}
```
Solo responde con el bloque JSON, sin texto de saludo adicional."""

    st.code(prompt_texto, language="markdown")

    st.markdown("##### 2. ¿Cómo importarlo en la App?")
    st.markdown("""
    1. **Copia el JSON** que te devuelva Gemini.
    2. Vuelve al menú y pulsa **🏋️ Gimnasio**.
    3. Pulsa en **📋 Cargar Rutina desde JSON**.
    4. Pega el texto y pulsa **Cargar Rutina desde JSON**.
    5. La app comprobará automáticamente si ya tienes pesos previos registrados para esos ejercicios y te los rellenará solos.
    """)

