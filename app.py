from collections import Counter
from datetime import datetime
from io import BytesIO
import os
import re
import secrets
import time

from google import genai
from gtts import gTTS
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st
import cv2

try:
    from pypdf import PdfReader
except ImportError:
    from PyPDF2 import PdfReader

# ==========================================
# CONFIGURACIÓN DE PÁGINA E ÍCONO
# ==========================================
for _ruta_icono in ("icono_ciel.png", "icono_ciel.png.jfif"):
    if os.path.exists(_ruta_icono):
        icono_ciel = Image.open(_ruta_icono)
        break
else:
    icono_ciel = "🌟"

st.set_page_config(page_title="Ciel - Tu Asistente Estelar", page_icon=icono_ciel, layout="wide")

# ==========================================
# LLAVE DE ACCESO (DESDE ENTORNO O GENERADA)
# ==========================================
if "llave_acceso_activa" not in st.session_state:
    st.session_state.llave_acceso_activa = (
        os.environ.get("CIEL_ACCESS_KEY")
        or os.environ.get("MASTER_API_KEY")
        or secrets.token_urlsafe(16)
    )

# ==========================================
# ESTADO DE NAVEGACIÓN Y ASISTENCIA QR
# ==========================================
if "modo" not in st.session_state:
    st.session_state.modo = "🤖 Modo IA (Tutor)"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "df_asistencia" not in st.session_state:
    st.session_state.df_asistencia = None

if "nombre_archivo_qr" not in st.session_state:
    st.session_state.nombre_archivo_qr = f"asistencia_{datetime.now().strftime('%Y-%m-%d')}.xlsx"

if "ultimo_qr_token" not in st.session_state:
    st.session_state.ultimo_qr_token = ""

# ==========================================
# CONFIGURACIÓN DE API GOOGLE GEMINI
# ==========================================
gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODEL_NAME = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
client = genai.Client(api_key=gemini_key) if gemini_key else None

# ==========================================
# CSS PERSONALIZADO: ESTELAR, MÓVIL Y REPRODUCTOR
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;800&family=Poppins:wght@300;400;600&display=swap');

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .stApp {
        background: radial-gradient(circle at 50% 50%, #0d1b2a 0%, #0b0914 70%, #030208 100%);
        color: #e2e8f0;
        font-family: 'Poppins', sans-serif !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(11, 15, 25, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%) !important;
        backdrop-filter: blur(15px);
        border-right: 1px solid rgba(56, 189, 248, 0.2);
        box-shadow: 5px 0 25px rgba(0, 0, 0, 0.5);
    }

    h1, h2, h3 {
        font-family: 'Orbitron', sans-serif !important;
        color: #38bdf8 !important;
        font-weight: 600;
        letter-spacing: 1px;
        text-shadow: 0 0 15px rgba(56, 189, 248, 0.4);
    }

    .stButton>button {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        color: #38bdf8 !important;
        border-radius: 12px;
        border: 1px solid rgba(56, 189, 248, 0.4);
        padding: 0.7rem 1.5rem;
        font-family: 'Orbitron', sans-serif;
        font-size: 13px;
        font-weight: 600;
        box-shadow: 0 0 10px rgba(56, 189, 248, 0.1);
        transition: all 0.3s ease !important;
        width: 100%;
    }
    .stButton>button:hover {
        background: linear-gradient(135deg, #38bdf8 100%, #6366f1 0%);
        color: #ffffff !important;
        border-color: #38bdf8;
        transform: translateY(-2px);
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.6);
    }

    .stTextInput>div>div>input, .stTextArea>div>div>textarea, .stSelectbox>div>div>div {
        background-color: rgba(15, 23, 42, 0.8);
        color: #38bdf8;
        border-radius: 12px;
        border: 1px solid rgba(56, 189, 248, 0.3);
        font-family: 'Poppins', sans-serif;
    }

    [data-testid="stChatMessage"] {
        background: rgba(15, 23, 42, 0.6);
        border-radius: 16px;
        padding: 16px;
        border: 1px solid rgba(56, 189, 248, 0.2);
        margin-bottom: 15px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        backdrop-filter: blur(4px);
    }

    [data-testid="stChatInput"] {
        background-color: rgba(15, 23, 42, 0.9) !important;
        border-radius: 16px !important;
        border: 1px solid rgba(56, 189, 248, 0.4) !important;
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.2) !important;
    }

    audio {
        width: 100%;
        height: 40px;
        border-radius: 12px;
        background-color: rgba(15, 23, 42, 0.95);
        border: 1px solid rgba(56, 189, 248, 0.4);
        box-shadow: 0 0 15px rgba(56, 189, 248, 0.25);
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# MENÚ LATERAL
# ==========================================
if isinstance(icono_ciel, Image.Image):
    st.sidebar.image(icono_ciel)

st.sidebar.title("🌟 Ciel AI")
st.sidebar.markdown("<p style='color: #94a3b8; font-size: 12px;'>SISTEMA DE ASISTENCIA ESTELAR</p>", unsafe_allow_html=True)
st.sidebar.markdown("---")

MODOS_MENU = [
    ("💬 Interfaz Tutor IA", "🤖 Modo IA (Tutor)"),
    ("🌟 Ayudante Estelar", "🌟 Ayudante Estelar"),
    ("📅 Planificador Cuántico", "📅 Modo Plan de Estudio"),
    ("📄 Lector de datos y archivo estelar", "📄 Modo Lector de Documentos"),
    ("📝 Simulador de prueba cósmico", "📝 Modo Creador de Exámenes"),
    ("📷 Escáner QR de Asistencia", "📷 Modo Escáner QR"),
]

for etiqueta_boton, valor_modo in MODOS_MENU:
    if st.sidebar.button(etiqueta_boton):
        st.session_state.modo = valor_modo
    st.sidebar.markdown("---")

activar_voz = st.sidebar.checkbox("🔊 Habilitar Canal de Voz (Manual)", value=False)
mostrar_auditoria_signos = st.sidebar.checkbox("🔎 Auditoría de Signos en Modo IA", value=True)

with st.sidebar.expander("🔑 Llave de Acceso del Núcleo"):
    st.caption("Configura `CIEL_ACCESS_KEY` en Render para fijar una llave permanente.")
    st.code(st.session_state.llave_acceso_activa, language="text")
    if st.button("🔄 Generar Nueva Llave Temporal"):
        st.session_state.llave_acceso_activa = secrets.token_urlsafe(16)
        st.rerun()

modo = st.session_state.modo

# ==========================================
# DETECTOR DE SIGNOS DE PUNTUACIÓN Y MARCAS
# ==========================================
def analizar_puntuacion_ciel(texto: str) -> dict[str, int]:
    """Detecta y contabiliza los signos de puntuación y marcas tipográficas solicitadas."""
    if not texto:
        return {}

    conteo = Counter()
    texto_sin_fences = re.sub(r"```.*?```", "", texto, flags=re.DOTALL)

    # Puntos: general, seguido, aparte y final
    puntos_totales = len(re.findall(r"(?<!\.)\.(?!\.)", texto_sin_fences))
    conteo["Punto (.)"] = puntos_totales

    parrafos = [p.strip() for p in re.split(r"\n\s*\n+", texto_sin_fences.strip()) if p.strip()]
    punto_seguido = 0
    punto_aparte = 0
    punto_final = 0

    for i, p in enumerate(parrafos):
        puntos_p = len(re.findall(r"(?<!\.)\.(?!\.)", p))
        if puntos_p > 0:
            if i < len(parrafos) - 1:
                punto_aparte += 1
                punto_seguido += max(0, puntos_p - 1)
            else:
                punto_final += 1
                punto_seguido += max(0, puntos_p - 1)

    conteo["Punto y seguido"] = punto_seguido
    conteo["Punto y aparte"] = punto_aparte
    conteo["Punto y final"] = punto_final

    # Signos básicos y compuestos
    conteo["Coma (,)"] = texto_sin_fences.count(",")
    conteo["Punto y coma (;)"] = texto_sin_fences.count(";")
    conteo["Dos puntos (:)"] = texto_sin_fences.count(":")
    conteo["Signos de interrogación (¿ ?)"] = texto_sin_fences.count("¿") + texto_sin_fences.count("?")
    conteo["Signos de exclamación (¡ !)"] = texto_sin_fences.count("¡") + texto_sin_fences.count("!")
    conteo["Paréntesis (( ))"] = texto_sin_fences.count("(") + texto_sin_fences.count(")")
    conteo["Corchetes ([ ])"] = texto_sin_fences.count("[") + texto_sin_fences.count("]")
    conteo["Llaves ({ })"] = texto_sin_fences.count("{") + texto_sin_fences.count("}")

    # Comillas dobles y simples
    comillas_dobles = sum(texto_sin_fences.count(c) for c in ['"', "“", "”", "«", "»"])
    conteo["Comillas dobles"] = comillas_dobles

    comillas_simples_raw = sum(texto_sin_fences.count(c) for c in ["'", "‘", "’"])
    apostrofos = len(re.findall(r"(?<=\w)['’](?=\w)", texto_sin_fences))
    conteo["Apóstrofo"] = apostrofos
    conteo["Comillas simples"] = max(0, comillas_simples_raw - apostrofos)

    # Rayas y guiones
    conteo["Raya (— / –)"] = texto_sin_fences.count("—") + texto_sin_fences.count("–")
    conteo["Guion (-)"] = len(re.findall(r"(?<!-)-(?!-)", texto_sin_fences))
    conteo["Guion bajo (_)"] = texto_sin_fences.count("_")
    conteo["Barra inversa (\\)"] = texto_sin_fences.count("\\")
    conteo["Asterisco (*)"] = texto_sin_fences.count("*")

    # Tildes/acentos, diéresis y punto volado
    conteo["Tilde / acento"] = len(re.findall(r"[áéíóúÁÉÍÓÚ´]", texto_sin_fences))
    conteo["Diéresis (¨ / ü)"] = len(re.findall(r"[üÜ¨]", texto_sin_fences))
    conteo["Punto volado (·)"] = texto_sin_fences.count("·")

    # Símbolos especiales
    conteo["Arroba (@)"] = texto_sin_fences.count("@")
    conteo["Numeral (#)"] = texto_sin_fences.count("#")
    conteo["Porcentaje (%)"] = texto_sin_fences.count("%")
    conteo["Signo de sección (§)"] = texto_sin_fences.count("§")
    conteo["Calderón / párrafo (¶)"] = texto_sin_fences.count("¶")

    return {k: v for k, v in conteo.items() if v > 0}


def render_auditoria_signos(texto: str, key_sufijo: str) -> None:
    hallazgos = analizar_puntuacion_ciel(texto)
    with st.expander(f"🔎 Signos detectados ({sum(hallazgos.values())} marcas)", expanded=False):
        if not hallazgos:
            st.caption("No se detectaron signos de la lista en este mensaje.")
            return
        df_signos = pd.DataFrame(
            [{"Signo": k, "Cantidad": v} for k, v in hallazgos.items()]
        )
        st.dataframe(df_signos, use_container_width=True, hide_index=True, key=f"df_signos_{key_sufijo}")


# ==========================================
# FUNCIONES NÚCLEO DE AUDIO E IA (RÁPIDAS)
# ==========================================
SYSTEM_PROMPT = (
    "Eres Ciel, una inteligencia artificial de asistencia estelar dulce, empática y concisa. "
    "Responde con claridad y brevedad para minimizar la latencia. "
    "Firma siempre con: '¡A seguir brillando y aprendiendo! 🌟 — Ciel'."
)


def generar_audio_bytes(texto: str) -> bytes | None:
    try:
        texto_limpio = re.sub(r"[🌟✨🤖💬📄📅📝⚠️👤📷✅🔁❌§¶·]", "", texto).strip()
        if not texto_limpio:
            return None
        buffer_audio = BytesIO()
        gTTS(text=texto_limpio[:600], lang="es", slow=False).write_to_fp(buffer_audio)
        buffer_audio.seek(0)
        return buffer_audio.read()
    except Exception:
        return None


def _invocar_gemini_rapido(modelo: str, prompt_usuario: str) -> str:
    # Máximo 2 reintentos cortos para evitar esperas de minutos
    for pausa in (0, 0.5, 1.0):
        if pausa:
            time.sleep(pausa)
        try:
            response = client.models.generate_content(
                model=modelo,
                contents=prompt_usuario,
                config={
                    "system_instruction": SYSTEM_PROMPT,
                    "temperature": 0.6,
                    "max_output_tokens": 768,
                },
            )
            return (response.text or "").strip() or "⚠️ Ciel no recibió contenido en la respuesta."
        except Exception as e:
            msg = str(e)
            if "404" in msg or "403" in msg or "400" in msg:
                raise
            if "503" not in msg and "UNAVAILABLE" not in msg and "429" not in msg:
                raise
            ultimo = e
    raise RuntimeError(str(ultimo))


def consultar_gemini_rapido(prompt_usuario: str) -> str:
    if not client:
        return "⚠️ Falta configurar `GEMINI_API_KEY` en Render."
    try:
        return _invocar_gemini_rapido(MODEL_NAME, prompt_usuario)
    except Exception as err:
        msg = str(err)
        if ("503" in msg or "UNAVAILABLE" in msg or "429" in msg) and FALLBACK_MODEL_NAME != MODEL_NAME:
            try:
                return _invocar_gemini_rapido(FALLBACK_MODEL_NAME, prompt_usuario)
            except Exception:
                pass
        return f"⚠️ Error al conectar con Google Gemini: {err}"


# ==========================================
# 1. MODO IA (Tutor Conversacional Rápido)
# ==========================================
if modo == "🤖 Modo IA (Tutor)":
    st.title("🌌 Ciel AI — Núcleo Estelar")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 20px;'>Modo IA optimizado para respuesta rápida y auditoría de puntuación.</p>", unsafe_allow_html=True)

    for i, msg in enumerate(st.session_state.messages):
        avatar_a_usar = icono_ciel if msg["role"] == "assistant" else "👤"
        with st.chat_message(msg["role"], avatar=avatar_a_usar):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                if mostrar_auditoria_signos:
                    render_auditoria_signos(msg["content"], f"hist_{i}")
                if activar_voz:
                    if msg.get("audio_bytes"):
                        st.audio(msg["audio_bytes"], format="audio/mp3")
                    elif st.button("🔊 Generar voz", key=f"voz_hist_{i}"):
                        audio_b = generar_audio_bytes(msg["content"])
                        if audio_b:
                            msg["audio_bytes"] = audio_b
                            st.rerun()

    if prompt := st.chat_input("Transmita su consulta o símbolo al núcleo de Ciel..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
            if mostrar_auditoria_signos:
                render_auditoria_signos(prompt, f"usr_{len(st.session_state.messages)}")

        with st.chat_message("assistant", avatar=icono_ciel):
            t0 = time.perf_counter()
            with st.spinner("Respondiendo..."):
                respuesta_texto = consultar_gemini_rapido(prompt)
            elapsed = time.perf_counter() - t0

            st.markdown(respuesta_texto)
            st.caption(f"⚡ Tiempo de respuesta: {elapsed:.2f}s")

            if mostrar_auditoria_signos:
                render_auditoria_signos(respuesta_texto, f"ast_{len(st.session_state.messages)}")

            audio_bytes = generar_audio_bytes(respuesta_texto) if activar_voz else None
            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")

            st.session_state.messages.append({
                "role": "assistant",
                "content": respuesta_texto,
                "audio_bytes": audio_bytes,
            })
