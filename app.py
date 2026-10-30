import streamlit as st
import os
from google import genai
from gtts import gTTS
from PIL import Image
import PyPDF2
import re

# ==========================================
# CONFIGURACIÓN DE PÁGINA E ÍCONO
# ==========================================
try:
    icono_ciel = Image.open("icono_ciel.png")
except FileNotFoundError:
    try:
        icono_ciel = Image.open("icono_ciel.png.jfif")
    except FileNotFoundError:
        icono_ciel = "🌟"

st.set_page_config(page_title="Ciel - Tu Asistente Estelar", page_icon=icono_ciel, layout="wide")

# ==========================================
# ESTADO DE NAVEGACIÓN
# ==========================================
if 'modo' not in st.session_state:
    st.session_state.modo = "🤖 Modo IA (Tutor)"

# ==========================================
# CONFIGURACIÓN DE API GOOGLE GEMINI
# ==========================================
gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
if gemini_key:
    client = genai.Client(api_key=gemini_key)
    MODEL_NAME = "gemini-3.8-flash"
else:
    client = None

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

    /* ESTILO CLÁSICO ESTELAR PARA EL REPRODUCTOR DE AUDIO */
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
# MENÚ LATERAL TECNOLÓGICO
# ==========================================
if isinstance(icono_ciel, Image.Image):
    st.sidebar.image(icono_ciel)

st.sidebar.title("🌟 Ciel AI")
st.sidebar.markdown("<p style='color: #94a3b8; font-size: 12px;'>SISTEMA DE ASISTENCIA ESTELAR</p>", unsafe_allow_html=True)
st.sidebar.markdown("---")

if st.sidebar.button("💬 Interfaz Tutor IA"):
    st.session_state.modo = "🤖 Modo IA (Tutor)"

st.sidebar.markdown("---")
if st.sidebar.button("🌟 Ayudante Estelar"):
    st.session_state.modo = "🌟 Ayudante Estelar"

st.sidebar.markdown("---")
if st.sidebar.button("📅 Planificador Cuántico"):
    st.session_state.modo = "📅 Modo Plan de Estudio"

st.sidebar.markdown("---")
if st.sidebar.button("📄 Lector de datos y archivo estelar"):
    st.session_state.modo = "📄 Modo Lector de Documentos"

st.sidebar.markdown("---")
if st.sidebar.button("📝 Simulador de prueba cósmico"):
    st.session_state.modo = "📝 Modo Creador de Exámenes"

st.sidebar.markdown("---")
activar_voz = st.sidebar.checkbox("🔊 Habilitar Canal de Voz (Manual)", value=True)

modo = st.session_state.modo

# ==========================================
# FUNCIONES NÚCLEO DE AUDIO Y IA
# ==========================================
def generar_audio_ciel(texto, filename="ciel_voz.mp3"):
    try:
        texto_limpio = re.sub(r'[🌟✨🤖💬📄📅📝⚠️👤]', '', texto)
        tts = gTTS(text=texto_limpio, lang='es', slow=False)
        tts.save(filename)
        return filename
    except Exception as e:
        return None

SYSTEM_PROMPT = "Eres Ciel, una inteligencia artificial de asistencia estelar con una identidad única, sumamente dulce, empática, sofisticada y de voz muy suave con un sutil toque tecnológico. Tu propósito es guiar con paciencia absoluta a los estudiantes universitarios. Firma siempre tus respuestas con: '¡A seguir brillando y aprendiendo! 🌟 — Ciel'."

def consultar_gemini(prompt_usuario):
    if not client:
        return "⚠️ Falta configurar la clave de Google Gemini en las variables de entorno de Render (`GEMINI_API_KEY`)."
    
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt_usuario,
            config={
                'system_instruction': SYSTEM_PROMPT,
                'temperature': 0.7,
                'max_output_tokens': 1024,
            }
        )
        return response.text
    except Exception as e:
        return f"⚠️ Error al conectar con Google Gemini: {e}"

# ==========================================
# 1. MODO IA (Tutor Conversacional)
# ==========================================
if modo == "🤖 Modo IA (Tutor)":
    st.title("🌌 Ciel AI — Núcleo Estelar")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 25px;'>Terminal de consulta académica e interpretación de signos y constelaciones.</p>", unsafe_allow_html=True)
    
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for idx, msg in enumerate(st.session_state.messages):
        avatar_a_usar = icono_ciel if msg["role"] == "assistant" else "👤"
        with st.chat_message(msg["role"], avatar=avatar_a_usar):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and activar_voz and "audio_path" in msg:
                st.audio(msg["audio_path"], format='audio/mp3')

    if prompt := st.chat_input("Transmita su consulta o símbolo al núcleo de Ciel..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar=icono_ciel):
            with st.spinner("Ciel está procesando en el núcleo estelar..."):
                try:
                    respuesta_texto = consultar_gemini(prompt)
                    st.markdown(respuesta_texto)
                    
                    audio_path = None
                    if activar_voz:
                        audio_path = generar_audio_ciel(respuesta_texto, f"audio_{len(st.session_state.messages)}.mp3")
                        st.audio(audio_path, format='audio/mp3')

                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": respuesta_texto, 
                        "audio_path": audio_path
                    })
                except Exception as e:
                    st.error(f"⚠️ Error: {e}")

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
                prompt_inscripcion = f"El estudiante necesita ayuda con su proceso de inscripción en la universidad o sistema '{universidad}', específicamente en este punto: '{paso_actual}'. Explícale paso a paso qué debe hacer."
                respuesta = consultar_gemini(prompt_inscripcion)
                st.markdown("### 🌟 Orientación de Ciel:")
                st.markdown(respuesta)
                if activar_voz:
                    audio_file = generar_audio_ciel(respuesta, "audio_inscripcion.mp3")
                    st.audio(audio_file, format='audio/mp3')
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
                prompt_plan = f"Crea un plan detallado para la materia '{materia}'. El examen es {fecha_examen} y cuenta con {horas_disponibles} horas diarias."
                respuesta = consultar_gemini(prompt_plan)
                st.markdown(respuesta)
                if activar_voz:
                    audio_file = generar_audio_ciel(respuesta, "audio_plan.mp3")
                    st.audio(audio_file, format='audio/mp3')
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
                        texto_extraido = ""
                        if uploaded_file.name.endswith('.pdf'):
                            pdf_reader = PyPDF2.PdfReader(uploaded_file)
                            for page in pdf_reader.pages:
                                texto_extraido += page.extract_text() + "\n"
                        elif uploaded_file.name.endswith('.txt'):
                            texto_extraido = str(uploaded_file.read(), "utf-8")
                        
                        texto_corto = texto_extraido[:8000]
                        prompt_doc = f"Basado en este documento:\n{texto_corto}\n\nResponde: {pregunta_doc}"
                        respuesta = consultar_gemini(prompt_doc)
                        st.markdown("### 💡 Diagnóstico de Ciel:")
                        st.markdown(respuesta)
                        if activar_voz:
                            audio_file = generar_audio_ciel(respuesta, "audio_doc.mp3")
                            st.audio(audio_file, format='audio/mp3')
                    except Exception as e:
                        st.error(f"Error al procesar el archivo: {e}")
            else:
                st.warning("Ingrese una consulta sobre el documento.")

# ==========================================
# 5. SIMULADOR DE PRUEBA CÓSMICO (CON LÍMITE DE TIEMPO)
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
                prompt_examen = f"Crea un examen cronometrado de {num_preguntas} preguntas tipo '{tipo_preguntas}' sobre '{tema_examen}' con un límite de tiempo de {tiempo_limite} minutos (Dificultad: {dificultad})."
                respuesta = consultar_gemini(prompt_examen)
                st.markdown(f"### ⏱️ Evaluación Estelar Activa (Límite: {tiempo_limite} minutos)")
                st.markdown(respuesta)
                if activar_voz:
                    audio_file = generar_audio_ciel(f"Evaluación iniciada. Cuentas con {tiempo_limite} minutos para resolverla.", "audio_examen.mp3")
                    st.audio(audio_file, format='audio/mp3')
        else:
            st.warning("¡Debe especificar el tema de la evaluación!")
                            for page in pdf_reader.pages:
                                texto_extraido += page.extract_text() + "\n"
                        elif uploaded_file.name.endswith('.txt'):
                            texto_extraido = str(uploaded_file.read(), "utf-8")
                        
                        texto_corto = texto_extraido[:8000]
                        prompt_doc = f"Basado en este documento:\n{texto_corto}\n\nResponde: {pregunta_doc}"
                        respuesta = consultar_gemini(prompt_doc)
                        st.markdown("### 💡 Diagnóstico de Ciel:")
                        st.markdown(respuesta)
                        if activar_voz:
                            audio_file = generar_audio_ciel(respuesta, "audio_doc.mp3")
                            st.audio(audio_file, format='audio/mp3')
                    except Exception as e:
                        st.error(f"Error al procesar el archivo: {e}")
            else:
                st.warning("Ingrese una consulta sobre el documento.")

# ==========================================
# 5. SIMULADOR DE PRUEBA CÓSMICO (CON LÍMITE DE TIEMPO)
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
                prompt_examen = f"Crea un examen cronometrado de {num_preguntas} preguntas tipo '{tipo_preguntas}' sobre '{tema_examen}' con un límite de tiempo de {tiempo_limite} minutos (Dificultad: {dificultad})."
                respuesta = consultar_gemini(prompt_examen)
                st.markdown(f"### ⏱️ Evaluación Estelar Activa (Límite: {tiempo_limite} minutos)")
                st.markdown(respuesta)
                if activar_voz:
                    audio_file = generar_audio_ciel(f"Evaluación iniciada. Cuentas con {tiempo_limite} minutos para resolverla.", "audio_examen.mp3")
                    st.audio(audio_file, format='audio/mp3')
        else:
            st.warning("¡Debe especificar el tema de la evaluación!")
