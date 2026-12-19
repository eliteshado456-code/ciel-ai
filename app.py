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

    @media (max-width: 768px) {
        h1 { font-size: 1.4rem !important; }
        h2 { font-size: 1.2rem !important; }
        .stButton>button { padding: 0.5rem 1rem; font-size: 11px; }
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

    conteo["Coma (,)"] = texto_sin_fences.count(",")
    conteo["Punto y coma (;)"] = texto_sin_fences.count(";")
    conteo["Dos puntos (:)"] = texto_sin_fences.count(":")
    conteo["Signos de interrogación (¿ ?)"] = texto_sin_fences.count("¿") + texto_sin_fences.count("?")
    conteo["Signos de exclamación (¡ !)"] = texto_sin_fences.count("¡") + texto_sin_fences.count("!")
    conteo["Paréntesis (( ))"] = texto_sin_fences.count("(") + texto_sin_fences.count(")")
    conteo["Corchetes ([ ])"] = texto_sin_fences.count("[") + texto_sin_fences.count("]")
    conteo["Llaves ({ })"] = texto_sin_fences.count("{") + texto_sin_fences.count("}")

    conteo["Comillas dobles"] = sum(texto_sin_fences.count(c) for c in ['"', "“", "”", "«", "»"])
    comillas_simples_raw = sum(texto_sin_fences.count(c) for c in ["'", "‘", "’"])
    apostrofos = len(re.findall(r"(?<=\w)['’](?=\w)", texto_sin_fences))
    conteo["Apóstrofo"] = apostrofos
    conteo["Comillas simples"] = max(0, comillas_simples_raw - apostrofos)

    conteo["Raya (— / –)"] = texto_sin_fences.count("—") + texto_sin_fences.count("–")
    conteo["Guion (-)"] = len(re.findall(r"(?<!-)-(?!-)", texto_sin_fences))
    conteo["Guion bajo (_)"] = texto_sin_fences.count("_")
    conteo["Barra inversa (\\)"] = texto_sin_fences.count("\\")
    conteo["Asterisco (*)"] = texto_sin_fences.count("*")

    conteo["Tilde / acento"] = len(re.findall(r"[áéíóúÁÉÍÓÚ´]", texto_sin_fences))
    conteo["Diéresis (¨ / ü)"] = len(re.findall(r"[üÜ¨]", texto_sin_fences))
    conteo["Punto volado (·)"] = texto_sin_fences.count("·")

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
        df_signos = pd.DataFrame([{"Signo": k, "Cantidad": v} for k, v in hallazgos.items()])
        st.dataframe(df_signos, use_container_width=True, hide_index=True, key=f"df_signos_{key_sufijo}")


# ==========================================
# FUNCIONES NÚCLEO DE AUDIO, IA Y ASISTENCIA QR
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


def mostrar_respuesta_y_voz(texto: str, texto_voz: str | None = None, encabezado: str | None = None) -> bytes | None:
    if encabezado:
        st.markdown(encabezado)
    st.markdown(texto)
    audio_bytes = generar_audio_bytes(texto_voz or texto) if activar_voz else None
    if audio_bytes:
        st.audio(audio_bytes, format="audio/mp3")
    return audio_bytes


def _invocar_gemini_rapido(modelo: str, prompt_usuario: str) -> str:
    ultimo = None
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
            ultimo = e
            msg = str(e)
            if "404" in msg or "403" in msg or "400" in msg:
                raise
            if "503" not in msg and "UNAVAILABLE" not in msg and "429" not in msg:
                raise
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


def preparar_dataframe_asistencia(df_base: pd.DataFrame) -> pd.DataFrame:
    df = df_base.copy()
    if "Asistencia" not in df.columns:
        df["Asistencia"] = "Ausente"
    if "Hora_Registro" not in df.columns:
        df["Hora_Registro"] = "--:--:--"
    df["Identificacion"] = df["Identificacion"].astype(str).str.strip()
    return df


def registrar_asistencia_qr(id_escaneado: str) -> tuple[str, str]:
    df = st.session_state.df_asistencia
    if df is None:
        return "⚠️ Primero carga una lista o archivo de asistencia.", "warning"

    id_limpio = str(id_escaneado).strip()
    df["Identificacion"] = df["Identificacion"].astype(str).str.strip()
    coincidencias = df.index[df["Identificacion"] == id_limpio].tolist()

    if coincidencias:
        idx = coincidencias[0]
        nombre_alumno = df.at[idx, "Nombre"]
        if df.at[idx, "Asistencia"] == "Presente":
            return f"🔁 {nombre_alumno} ya registrado.", "info"

        hora_actual = datetime.now().strftime("%H:%M:%S")
        df.at[idx, "Asistencia"] = "Presente"
        df.at[idx, "Hora_Registro"] = hora_actual
        st.session_state.df_asistencia = df
        return f"✅ {nombre_alumno} registrado a las {hora_actual}.", "success"

    return f"❌ ID '{id_limpio}' no está en la lista.", "error"


def decodificar_qr_imagen(imagen_pil: Image.Image) -> str:
    detector = cv2.QRCodeDetector()
    img_bgr = cv2.cvtColor(np.array(imagen_pil.convert("RGB")), cv2.COLOR_RGB2BGR)
    datos, _, _ = detector.detectAndDecode(img_bgr)
    if datos:
        return datos.strip()
    gris = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    datos_gris, _, _ = detector.detectAndDecode(gris)
    return datos_gris.strip() if datos_gris else ""


def procesar_lectura_qr(dato_qr: str, origen_token: str) -> None:
    token_actual = f"{origen_token}:{dato_qr}"
    if token_actual != st.session_state.ultimo_qr_token:
        st.session_state.ultimo_qr_token = token_actual
        mensaje, nivel = registrar_asistencia_qr(dato_qr)
        st.session_state["ultimo_resultado_qr"] = (mensaje, nivel)
        st.session_state["ultimo_audio_qr"] = generar_audio_bytes(mensaje) if activar_voz else None

    resultado = st.session_state.get("ultimo_resultado_qr")
    if resultado:
        mensaje, nivel = resultado
        getattr(st, nivel)(mensaje)
        audio_qr = st.session_state.get("ultimo_audio_qr")
        if activar_voz and audio_qr:
            st.audio(audio_qr, format="audio/mp3")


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

# ==========================================
# 2. AYUDANTE ESTELAR (Inscripción Paso a Paso)
# ==========================================
elif modo == "🌟 Ayudante Estelar":
    st.title("🌟 Ayudante Estelar — Guía de Inscripción")
    st.markdown("<p style='color: #94a3b8;'>Orientación paso a paso para facilitar tus trámites y procesos de inscripción universitaria sin complicaciones.</p>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        universidad = st.text_input("Universidad o Sistema Web (Ej. UNEFA / SICEU):")
    with col2:
        paso_actual = st.text_input("¿En qué parte o paso tienes dudas?:")

    if st.button("🚀 Generar Guía Paso a Paso"):
        if universidad and paso_actual:
            with st.spinner("Ciel está preparando tu ruta de inscripción estelar..."):
                prompt_inscripcion = (
                    f"El estudiante necesita ayuda con su proceso de inscripción en la universidad "
                    f"o sistema '{universidad}', específicamente en este punto: '{paso_actual}'. "
                    f"Explícale paso a paso qué debe hacer."
                )
                respuesta = consultar_gemini_rapido(prompt_inscripcion)
                mostrar_respuesta_y_voz(respuesta, encabezado="### 🌟 Orientación de Ciel:")
        else:
            st.warning("Por favor, completa ambos campos para que Ciel pueda guiarte con precisión.")

# ==========================================
# 3. MODO PLAN DE ESTUDIO
# ==========================================
elif modo == "📅 Modo Plan de Estudio":
    st.title("📅 Planificador Cuántico")
    st.markdown("<p style='color: #94a3b8;'>Optimización temporal y distribución de cargas de estudio.</p>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        materia = st.text_input("Materia o Examen:")
        fecha_examen = st.text_input("¿Para cuándo es?:")
    with col2:
        horas_disponibles = st.slider("Horas de estudio diarias:", 1, 8, 2)

    if st.button("✨ Iniciar Secuencia de Planificación"):
        if materia:
            with st.spinner("Calculando ruta temporal óptima..."):
                prompt_plan = (
                    f"Crea un plan detallado para la materia '{materia}'. "
                    f"El examen es {fecha_examen} y cuenta con {horas_disponibles} horas diarias."
                )
                respuesta = consultar_gemini_rapido(prompt_plan)
                mostrar_respuesta_y_voz(respuesta)
        else:
            st.warning("Debe ingresar la materia o examen.")

# ==========================================
# 4. MODO LECTOR DE DATOS Y ARCHIVO ESTELAR
# ==========================================
elif modo == "📄 Modo Lector de Documentos":
    st.title("📄 Lector de datos y archivo estelar")
    st.markdown("<p style='color: #94a3b8;'>Análisis estelar de contenido documental (PDF / TXT).</p>", unsafe_allow_html=True)

    uploaded_file = st.file_uploader("Cargue su archivo de texto o PDF", type=["pdf", "txt"])

    if uploaded_file is not None:
        st.success(f"¡Archivo '{uploaded_file.name}' sincronizado con éxito!")
        pregunta_doc = st.text_input("¿Qué parámetro o análisis requiere extraer del documento?")

        if st.button("🔍 Ejecutar Análisis Documental"):
            if pregunta_doc:
                with st.spinner("Extrayendo información del documento..."):
                    try:
                        if uploaded_file.name.lower().endswith(".pdf"):
                            reader = PdfReader(uploaded_file)
                            texto_extraido = "\n".join((page.extract_text() or "") for page in reader.pages)
                        else:
                            texto_extraido = uploaded_file.getvalue().decode("utf-8", errors="replace")

                        if len(texto_extraido) > 8000:
                            st.info("El documento supera los 8,000 caracteres; se analizarán los primeros 8,000 caracteres.")

                        texto_corto = texto_extraido[:8000]
                        prompt_doc = f"Basado en este documento:\n{texto_corto}\n\nResponde: {pregunta_doc}"
                        respuesta = consultar_gemini_rapido(prompt_doc)
                        mostrar_respuesta_y_voz(respuesta, encabezado="### 💡 Diagnóstico de Ciel:")
                    except Exception as e:
                        st.error(f"Error al procesar el archivo: {e}")
            else:
                st.warning("Ingrese una consulta sobre el documento.")

# ==========================================
# 5. SIMULADOR DE PRUEBA CÓSMICO
# ==========================================
elif modo == "📝 Modo Creador de Exámenes":
    st.title("📝 Simulador de prueba cósmico")
    st.markdown("<p style='color: #94a3b8;'>Generación avanzada de reactivos y evaluaciones cronometradas.</p>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        tema_examen = st.text_input("¿Sobre qué área temática se evaluará?")
        dificultad = st.selectbox("Nivel de calibración:", ["Básico", "Intermedio", "Universitario / Avanzado"])
    with col2:
        num_preguntas = st.slider("Cantidad de reactivos:", 3, 10, 5)
        tiempo_limite = st.slider("Tiempo límite para resolver (minutos):", 1, 30, 10)
        tipo_preguntas = st.selectbox("Formato de evaluación:", ["Opción múltiple", "Verdadero o Falso", "Preguntas de Desarrollo"])

    if st.button("🚀 Iniciar Evaluación Cronometrada"):
        if tema_examen:
            with st.spinner("Generando evaluación y calibrando temporizador estelar..."):
                prompt_examen = (
                    f"Crea un examen cronometrado de {num_preguntas} preguntas tipo '{tipo_preguntas}' "
                    f"sobre '{tema_examen}' con un límite de tiempo de {tiempo_limite} minutos "
                    f"(Dificultad: {dificultad})."
                )
                respuesta = consultar_gemini_rapido(prompt_examen)
                mostrar_respuesta_y_voz(
                    respuesta,
                    texto_voz=f"Evaluación iniciada. Cuentas con {tiempo_limite} minutos para resolverla.",
                    encabezado=f"### ⏱️ Evaluación Estelar Activa (Límite: {tiempo_limite} minutos)",
                )
        else:
            st.warning("¡Debe especificar el tema de la evaluación!")

# ==========================================
# 6. MODO ESCÁNER QR DE ASISTENCIA
# ==========================================
elif modo == "📷 Modo Escáner QR":
    st.title("📷 Control de Asistencia QR — Ciel AI")
    st.markdown("<p style='color: #94a3b8;'>Carga tu listado en Excel, escanea códigos QR desde cámara o imagen y descarga el reporte actualizado.</p>", unsafe_allow_html=True)

    col_izq, col_der = st.columns(2)

    with col_izq:
        st.subheader("1. Gestión de Listados (.xlsx)")
        archivo_excel = st.file_uploader(
            "Sube una Lista Oficial o una Asistencia Existente (.xlsx)",
            type=["xlsx"],
            key="uploader_asistencia_xlsx",
        )

        if archivo_excel is not None:
            try:
                df_leido = pd.read_excel(archivo_excel)
                if not {"Identificacion", "Nombre"}.issubset(df_leido.columns):
                    st.error("El archivo debe contener las columnas 'Identificacion' y 'Nombre'.")
                elif st.session_state.get("ultimo_excel_cargado") != archivo_excel.name:
                    st.session_state.df_asistencia = preparar_dataframe_asistencia(df_leido)
                    st.session_state.nombre_archivo_qr = f"asistencia_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
                    st.session_state.ultimo_excel_cargado = archivo_excel.name
                    st.success(f"Listado '{archivo_excel.name}' cargado correctamente.")
            except Exception as e:
                st.error(f"No se pudo leer el archivo Excel: {e}")

    with col_der:
        st.subheader("2. Estado del Sistema")
        if st.session_state.df_asistencia is not None:
            df_actual = st.session_state.df_asistencia
            presentes = int((df_actual["Asistencia"] == "Presente").sum())
            ausentes = int((df_actual["Asistencia"] == "Ausente").sum())
            st.success(f"Trabajando en: {st.session_state.nombre_archivo_qr}")
            m1, m2 = st.columns(2)
            m1.metric("Presentes", presentes)
            m2.metric("Ausentes", ausentes)
        else:
            st.warning("No se ha cargado ningún listado todavía.")

    st.markdown("---")
    st.subheader("3. Escaneo de Código QR o Registro Manual")

    if st.session_state.df_asistencia is not None:
        tab_camara, tab_imagen, tab_manual = st.tabs([
            "📸 Cámara del Dispositivo",
            "🖼️ Subir Imagen QR",
            "⌨️ Ingresar ID Manual",
        ])

        with tab_camara:
            foto_camara = st.camera_input("Apunta tu cámara al código QR")
            if foto_camara is not None:
                dato_qr = decodificar_qr_imagen(Image.open(foto_camara))
                if dato_qr:
                    procesar_lectura_qr(dato_qr, f"cam:{foto_camara.size}")
                else:
                    st.info("No se detectó un código QR claro en la captura.")

        with tab_imagen:
            imagen_qr_subida = st.file_uploader("Sube una foto o captura con el código QR", type=["png", "jpg", "jpeg"])
            if imagen_qr_subida is not None:
                img_subida = Image.open(imagen_qr_subida)
                st.image(img_subida, caption="Imagen cargada", width=250)
                dato_qr_img = decodificar_qr_imagen(img_subida)
                if dato_qr_img:
                    procesar_lectura_qr(dato_qr_img, f"img:{imagen_qr_subida.name}")
                else:
                    st.warning("No se pudo leer ningún código QR en la imagen.")

        with tab_manual:
            id_manual = st.text_input("Escribe o pega el valor de Identificación del QR:")
            if st.button("✅ Registrar ID"):
                if id_manual.strip():
                    procesar_lectura_qr(id_manual.strip(), f"manual:{datetime.now().timestamp()}")
                else:
                    st.warning("Ingresa un ID válido.")

        st.markdown("---")
        st.subheader("4. Listado Actual y Descarga de Excel")
        st.dataframe(st.session_state.df_asistencia, use_container_width=True)

        buffer_excel = BytesIO()
        with pd.ExcelWriter(buffer_excel, engine="openpyxl") as writer:
            st.session_state.df_asistencia.to_excel(writer, index=False, sheet_name="Asistencia")
        buffer_excel.seek(0)

        st.download_button(
            label="📥 Descargar Reporte de Asistencia (.xlsx)",
            data=buffer_excel,
            file_name=st.session_state.nombre_archivo_qr,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    else:
        st.info("Carga primero un archivo `.xlsx` con las columnas `Identificacion` y `Nombre` para habilitar el registro de asistencia.")
