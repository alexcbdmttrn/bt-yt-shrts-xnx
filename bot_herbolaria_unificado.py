# -*- coding: utf-8 -*-
"""
BOT HERBOLARIA UNIFICADO - SEO ELITE NIVEL 2
============================================
Un solo archivo que maneja:
  - SHORTS (25-30s, vertical 9:16) → diario 12:00 CDMX
  - LARGOS (3-4min, horizontal 16:9) → cada 2 días 19:00 CDMX

Modos de ejecución:
  - BOT_MODE=short   → ejecuta solo el bot de shorts
  - BOT_MODE=largo   → ejecuta solo el bot de largos
  - BOT_MODE=auto    → detecta por hora actual (12:00 = short, 19:00 = largo)

Archivos de estado separados para no interferir entre modos.
"""
import asyncio
import base64
import io
import json
import os
import random
import re
import sys
import time
import unicodedata
from datetime import datetime

import numpy as np
import pandas as pd
import pytz
import requests
import urllib3
import edge_tts
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from moviepy.editor import (
    AudioFileClip, AudioClip, CompositeAudioClip, CompositeVideoClip,
    ImageClip, concatenate_audioclips, concatenate_videoclips,
)
from PIL import (Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont,
                 ImageOps)
from rembg import remove

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================================================================
# CONFIGURACIÓN GLOBAL
# ================================================================
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
YOUTUBE_USER_TOKEN = (json.loads(os.getenv("YOUTUBE_USER_TOKEN"))
                      if os.getenv("YOUTUBE_USER_TOKEN") else {})

CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "")
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN", "")

WHATSAPP_NUMBER = "+52 3123395334"
TELEFONO_NUMBER = "3123395334"
TELEGRAM_BOT = "@alex_xanax_bot"
TELEGRAM_PASSWORD = "A"

# Archivos de estado (separados por tipo)
ESTADO_SHORT_FILE = "estado_herbolaria.json"
ESTADO_LARGO_FILE = "estado_largos_herbolaria.json"
INGREDIENTES_SHORT_FILE = "ingredientes_usados.json"
INGREDIENTES_LARGO_FILE = "ingredientes_largos_usados.json"
TITULOS_SHORT_FILE = "titulos_herbolaria_publicados.json"
TITULOS_LARGO_FILE = "titulos_largos_publicados.json"
VIDEOS_LARGOS_RECIENTES_FILE = "videos_largos_recientes.json"
PENDIENTES_FILE = "pendientes.md"
AC_CACHE_FILE = "autocompletado_cache.json"
MINIATURAS_HIST_FILE = "miniaturas_largos_historial.json"

EXCEL_FILE = "catalogo_xanax.xlsx"
CATALOGO_INGREDIENTES = "catalogo_ingredientes.json"
CATALOGO_CURIOSIDADES = "catalogo_curiosidades_salud.json"

MAX_SHORTS_DIA = 1
MAX_LARGOS_DIA = 1
INTERVALO_LARGO_MIN_HORAS = 44  # cada ~2 días
INTERVALO_LARGO_MAX_HORAS = 52
INTERVALO_SHORT_MIN_HORAS = 3
INTERVALO_SHORT_MAX_HORAS = 5
RETRASO_MAX_MINUTOS = 30
PAUSA_ENTRE_SEGMENTOS = 0.5

HORA_EXCLUIR_INICIO = 0
HORA_EXCLUIR_FIN = 4

ACTIVAR_DISCLOSURE_IA = True
DISCLOSURE_TEXT = "\n🤖 Contenido generado con inteligencia artificial (voz e imágenes) con fines educativos."

FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ================================================================
# 🛡️ PALABRAS PROHIBIDAS (compartidas)
# ================================================================
PALABRAS_PROHIBIDAS_TITULO = [
    "cura", "curar", "cura milagrosa", "curación", "milagrosa", "milagroso",
    "milagro", "milagros", "sana", "sanar", "sanación", "sanarlo", "sanarte",
    "erradica", "erradicar", "desaparece por completo", "desaparecer por completo",
    "remedio definitivo", "tratamiento definitivo", "fin del", "fin de",
    "termina con", "acaba con", "adiós al", "adiós definitivo",
    "adiós para siempre", "nunca más", "para siempre", "de raíz",
    "desde la raíz", "elimina de raíz", "científicamente comprobado",
    "cientificamente comprobado", "comprobado científicamente",
    "comprobado cientificamente", "clínicamente probado", "clinicamente probado",
    "avalado por médicos", "aprobado por médicos", "recomendado por médicos",
    "avalado por doctores", "aprobado por la FDA", "aprobado por fda",
    "respaldado por estudios", "estudios lo confirman", "eficacia probada",
    "efectividad probada", "funciona siempre", "sin fallar", "sin excepciones",
    "100% efectivo", "100 % efectivo", "cien por ciento efectivo", "garantizado",
    "garantía de resultados", "revolucionario", "breakthrough",
    "descubrimiento médico", "innovación médica", "patentado médicamente",
    "reemplaza", "reemplaza medicamentos", "reemplaza tu tratamiento",
    "sustituye", "sustituye medicamentos", "sustituye tu tratamiento",
    "no necesitas médico", "sin ir al médico", "olvida al doctor",
    "mejor que las pastillas", "mejor que los medicamentos", "olvida la medicina",
    "tira tus pastillas", "deja tu tratamiento", "sin fármacos",
    "sin medicamentos", "sin receta médica", "alternativa a medicamentos",
    "en vez de medicamentos", "en 24 horas", "en un día", "hoy mismo",
    "en 3 días", "en tres días", "en 7 días", "en una semana", "en siete días",
    "en un mes", "en 30 días", "esta noche", "mañana mismo", "al instante",
    "inmediatamente", "instantáneo", "instantanea", "resultados inmediatos",
    "efecto inmediato", "rápido y fácil", "exprés", "express", "peligroso",
    "peligrosa", "mortal", "mortales", "asesino silencioso", "asesina silenciosa",
    "te está matando", "te mata", "te matará", "veneno", "tóxico",
    "toxina mortal", "muerte", "fatal", "terminal", "urgente", "emergencia",
    "alerta roja", "impactante", "shock", "shocking", "revelación", "revelador",
    "increíble", "asombroso", "alucinante", "conspiración", "lo que te ocultan",
    "la verdad oculta", "ellos no quieren que sepas", "te mienten",
    "transforma tu cuerpo", "transforma tu vida", "cambia tu vida", "nuevo tú",
    "nueva tú", "antes y después", "resultados increíbles", "pierde 10 kilos",
    "baja 10 kilos", "pierde peso rápido", "quema grasa milagrosa",
    "quema grasa express", "derrite la grasa", "elimina grasa localizada",
    "adelgaza sin dieta", "sin dieta", "sin ejercicio", "sin esfuerzo",
    "come lo que quieras", "barriga plana", "abdomen plano en días",
    "rejuvenece 20 años", "rejuvenece 10 años", "eterna juventud",
    "juventud eterna", "inmortal", "no vas a creer", "no lo vas a creer",
    "te sorprenderá", "te dejará impactado", "quedarás impactado",
    "quedarás asombrado", "brutal", "bestial", "top", "los 10 mejores",
    "los 5 peores", "lo que nadie dice", "lo que nadie sabe",
    "el mejor del mundo", "el peor del mundo", "definitivo", "perfecto",
    "cáncer", "cancer", "tumor", "tumores", "VIH", "SIDA", "sida",
    "alzheimer", "parkinson", "esclerosis", "leucemia", "infarto",
    "derrame cerebral", "ictus", "metástasis", "solución", "elimina",
    "limpiar tu cuerpo", "limpieza total del cuerpo",
]

# ================================================================
# 🔥 KEYWORDS VIRALES + TEMAS (compartidos)
# ================================================================
KEYWORDS_VIRALES = {
    "generales_alto_volumen": [
        {"kw": "remedios naturales", "peso": 10},
        {"kw": "remedios caseros", "peso": 10},
        {"kw": "salud natural", "peso": 10},
        {"kw": "medicina natural", "peso": 10},
        {"kw": "herbolaria mexicana", "peso": 9},
        {"kw": "hierbas medicinales", "peso": 9},
        {"kw": "plantas medicinales", "peso": 9},
        {"kw": "tips de salud", "peso": 8},
        {"kw": "consejos naturales", "peso": 8},
        {"kw": "bienestar natural", "peso": 8},
    ],
    "patrones_busqueda": [
        {"kw": "para qué sirve", "peso": 10},
        {"kw": "beneficios de", "peso": 10},
        {"kw": "propiedades de", "peso": 9},
        {"kw": "cómo usar", "peso": 9},
        {"kw": "cómo preparar", "peso": 8},
        {"kw": "sabías que", "peso": 8},
        {"kw": "lo que no sabías", "peso": 8},
        {"kw": "secreto ancestral", "peso": 7},
        {"kw": "tradición mexicana", "peso": 7},
        {"kw": "usos tradicionales", "peso": 7},
    ],
    "sintomas_alta_busqueda": [
        {"kw": "dolor articular", "peso": 9},
        {"kw": "inflamación", "peso": 9},
        {"kw": "colesterol alto", "peso": 9},
        {"kw": "presión alta", "peso": 9},
        {"kw": "azúcar en sangre", "peso": 9},
        {"kw": "dormir mejor", "peso": 8},
        {"kw": "insomnio", "peso": 8},
        {"kw": "estrés y ansiedad", "peso": 8},
        {"kw": "defensas bajas", "peso": 8},
        {"kw": "digestión pesada", "peso": 8},
        {"kw": "gastritis", "peso": 8},
        {"kw": "várices", "peso": 8},
        {"kw": "circulación", "peso": 8},
        {"kw": "energía y vitalidad", "peso": 7},
        {"kw": "menopausia", "peso": 7},
        {"kw": "próstata", "peso": 7},
    ],
    "engagement": [
        {"kw": "bienestar diario", "peso": 7},
        {"kw": "vida saludable", "peso": 7},
        {"kw": "aliado natural", "peso": 7},
        {"kw": "apoyo tradicional", "peso": 7},
        {"kw": "estilo de vida", "peso": 6},
    ],
}

TEMAS_VIRALES_SALUD = [
    {"tema": "beneficios_ocultos", "keywords_cortas": ["beneficios", "propiedades", "remedios naturales", "para qué sirve"], "ctr_potencial": 9.2},
    {"tema": "remedio_casero", "keywords_cortas": ["remedios caseros", "natural", "tradición", "hierbas medicinales"], "ctr_potencial": 9.5},
    {"tema": "dato_cientifico", "keywords_cortas": ["ciencia", "estudio", "evidencia"], "ctr_potencial": 10.5},
    {"tema": "alivio_natural", "keywords_cortas": ["alivio natural", "bienestar", "medicina natural", "plantas medicinales"], "ctr_potencial": 10.8},
    {"tema": "secreto_ancestral", "keywords_cortas": ["secreto", "ancestral", "herbolaria mexicana", "tradición"], "ctr_potencial": 9.8},
]

# ================================================================
# 🎤 VOCES (compartidas)
# ================================================================
VOCES_DISPONIBLES = [
    {"voz": "es-MX-DaliaNeural", "velocidad": "+10%", "estilo": "claro México"},
    {"voz": "es-MX-JorgeNeural", "velocidad": "+8%", "estilo": "profesional México"},
    {"voz": "es-ES-ElviraNeural", "velocidad": "+12%", "estilo": "entusiasta España"},
    {"voz": "es-ES-AlvaroNeural", "velocidad": "+10%", "estilo": "profesional España"},
    {"voz": "es-CO-SalomeNeural", "velocidad": "+10%", "estilo": "natural Colombia"},
    {"voz": "es-AR-ElenaNeural", "velocidad": "+9%", "estilo": "cálido Argentina"},
    {"voz": "es-US-PalomaNeural", "velocidad": "+10%", "estilo": "neutral USA"},
    {"voz": "es-MX-BeatrizNeural", "velocidad": "+11%", "estilo": "amigable México"},
]

# ================================================================
# ⚡ FÓRMULAS DE TÍTULOS POWER (compartidas)
# ================================================================
EMOJIS_TITULO = ["🌿", "✨", "💪", "🔥", "🫀", "🧠", "🌱", "☀️", "🍵",
                 "🦴", "💚", "⚡", "🌸", "🫁"]

FORMULAS_POWER_SHORT = [
    "{e1} {ingrediente}: {num} SECRETOS para {problema} {e2}",
    "{e1} ¿{problema_cap}? {ingrediente} lo cambia todo {e2}",
    "{e1} El PODER oculto de {ingrediente} {e2}",
    "{e1} {ingrediente}: {num} beneficios que nadie te contó {e2}",
    "{e1} La VERDAD sobre {ingrediente} {e2}",
    "{e1} {ingrediente} activa tu bienestar {e2}",
    "{e1} ¿Usas {ingrediente}? Esto te sorprende {e2}",
    "{e1} {ingrediente}: el aliado que tu cuerpo pedía {e2}",
    "{e1} {problema_cap}: {ingrediente} al rescate {e2}",
    "{e1} Lo que los abuelos sabían de {ingrediente} {e2}",
    "{e1} {ingrediente} + tradición: el duo perfecto {e2}",
    "{e1} Descubre {ingrediente} en {num} pasos {e2}",
    "{e1} {ingrediente}: la joya de la herbolaria {e2}",
    "{e1} ¿Conoces {ingrediente}? Esto te impactará {e2}",
    "{e1} {num} razones para usar {ingrediente} hoy {e2}",
    "{e1} {ingrediente}: el remedio que tu abuela amaba {e2}",
]

FORMULAS_POWER_LARGO = [
    "{e1} {ingrediente}: {num} SECRETOS para {problema} que pocos conocen {e2}",
    "{e1} ¿{problema_cap}? Esto es lo que {ingrediente} hace en tu cuerpo {e2}",
    "{e1} {ingrediente}: {num} beneficios reales según la herbolaria {e2}",
    "{e1} El poder oculto de {ingrediente} para {problema} {e2}",
    "{e1} {problema_cap}: así apoya {ingrediente} tu bienestar {e2}",
    "{e1} {ingrediente} + tradición: {num} usos que debes conocer {e2}",
    "{e1} Lo que los abuelos sabían de {ingrediente} para {problema} {e2}",
    "{e1} ¿Usas {ingrediente}? {num} cosas que nadie te explicó {e2}",
    "{e1} {ingrediente} para {problema}: mito o tradición real {e2}",
    "{e1} {num} razones por las que {ingrediente} sigue vigente {e2}",
    "{e1} {ingrediente}: el aliado ancestral para {problema} {e2}",
    "{e1} {ingrediente} por dentro: {num} efectos en tu bienestar {e2}",
]

FORMULAS_TITULOS_VARIADAS = {
    "busqueda": [
        "Para qué sirve {ingrediente} en remedios naturales",
        "Para qué sirve {ingrediente} y cómo usarlo",
        "Qué es {ingrediente} y por qué lo necesitas",
    ],
    "pregunta": [
        "¿Sabías que {ingrediente} ayuda con {problema}?",
        "¿Conocías este uso del {ingrediente}?",
        "¿Por qué tu abuela usaba {ingrediente}?",
        "¿{ingrediente} realmente funciona para {problema}?",
        "¿Qué pasa si usas {ingrediente} todos los días?",
    ],
    "secreto": [
        "El secreto ancestral del {ingrediente} para {problema}",
        "Lo que nadie te contó sobre el {ingrediente}",
        "El poder oculto del {ingrediente} en tu salud",
        "La verdad sobre {ingrediente} que pocos conocen",
        "{ingrediente}: secreto de la herbolaria mexicana",
    ],
    "problema_solucion": [
        "{problema}: el remedio natural con {ingrediente}",
        "Si sufres de {problema}, prueba {ingrediente}",
        "{ingrediente}: el aliado natural contra {problema}",
        "Adiós {problema}: descubre {ingrediente}",
        "¿Cansado de {problema}? Conoce {ingrediente}",
    ],
    "beneficios": [
        "5 formas en que {ingrediente} mejora tu salud",
        "{ingrediente}: 3 beneficios que cambiarán tu vida",
        "Los beneficios del {ingrediente} que debes conocer",
        "Cómo {ingrediente} transforma tu bienestar diario",
    ],
    "tradicional": [
        "Por qué los abuelos confiaban en el {ingrediente}",
        "{ingrediente}: la herencia de la medicina tradicional",
        "La sabiduría ancestral del {ingrediente} para tu salud",
        "{ingrediente}: remedio tradicional mexicano",
    ],
    "como_usar": [
        "Cómo usar {ingrediente} correctamente para {problema}",
        "La forma correcta de aprovechar {ingrediente}",
        "{ingrediente}: guía completa de uso tradicional",
        "Prepara {ingrediente} así y siente la diferencia",
    ],
    "cientifico": [
        "Lo que dice la ciencia sobre {ingrediente}",
        "{ingrediente}: entre la tradición y la evidencia",
        "Por qué {ingrediente} es reconocido en herbolaria",
    ],
    "verdad": [
        "Lo que debes saber antes de usar {ingrediente}",
        "Errores comunes al usar {ingrediente}",
        "La verdad sobre {ingrediente} en remedios caseros",
    ],
}

# ================================================================
# 🏷️ TAGS DE VOLUMEN REAL (compartidos)
# ================================================================
TAGS_MEGA_VOLUMEN = [
    "remedios naturales", "remedios caseros", "plantas medicinales",
    "hierbas medicinales", "medicina natural", "salud natural",
    "herbolaria mexicana", "beneficios de las plantas", "vida saludable",
    "salud y bienestar", "nutricion natural", "suplementos naturales",
    "remedios de la abuela", "herbolaria tradicional",
]

TAGS_SINTOMAS_VOLUMEN = {
    "circul": ["circulación sanguínea", "mejorar la circulación", "remedios para la circulación"],
    "presión": ["presión alta remedios", "bajar la presión naturalmente"],
    "insomnio": ["insomnio remedios", "dormir mejor naturalmente"],
    "sueño": ["dormir bien remedios", "insomnio remedios naturales"],
    "digest": ["mejorar la digestión", "digestión pesada remedios"],
    "gastritis": ["gastritis remedios naturales", "estómago sano remedios"],
    "estómago": ["dolor de estómago remedios", "estómago inflamado"],
    "colesterol": ["colesterol alto remedios", "bajar el colesterol naturalmente"],
    "energ": ["energía natural", "fatiga remedios naturales"],
    "cansancio": ["cansancio crónico remedios", "energía vital"],
    "defensas": ["defensas bajas remedios", "subir defensas naturalmente"],
    "inmunol": ["sistema inmunológico fuerte", "defensas naturales"],
    "estrés": ["estrés remedios naturales", "relajarse naturalmente"],
    "ansiedad": ["ansiedad remedios naturales", "calmar la ansiedad"],
    "nervios": ["nervios alterados remedios", "calmar los nervios naturalmente"],
    "azúcar": ["azúcar en sangre remedios", "controlar el azúcar naturalmente"],
    "diabetes": ["diabetes remedios naturales", "glucosa alta remedios"],
    "piel": ["cuidado de la piel natural", "piel sana remedios"],
    "acné": ["acné remedios naturales", "piel limpia remedios"],
    "cabello": ["cabello sano remedios", "caída del cabello remedios"],
    "uñas": ["uñas fuertes remedios", "uñas quebradizas remedios"],
    "várices": ["várices remedios naturales", "piernas cansadas remedios"],
    "hemorroides": ["hemorroides remedios naturales", "aliviar hemorroides"],
    "memoria": ["memoria y concentración", "mente clara remedios"],
    "cerebro": ["salud cerebral natural", "concentración remedios"],
    "inflam": ["desinflamar naturalmente", "inflamación remedios"],
    "dolor": ["dolor muscular remedios", "aliviar el dolor naturalmente"],
    "detox": ["desintoxicar el cuerpo", "riñones sanos remedios"],
    "menopausia": ["menopausia remedios naturales", "sofocos remedios"],
    "próstata": ["próstata sana remedios", "salud prostática natural"],
    "corazón": ["salud del corazón natural", "corazón sano remedios"],
    "cardio": ["salud cardiovascular natural", "corazón fuerte remedios"],
    "hígado": ["hígado sano remedios", "desintoxicar el hígado"],
    "pulmones": ["pulmones sanos remedios", "salud respiratoria natural"],
    "respir": ["bronquios remedios", "resfriado remedios naturales"],
    "gripe": ["gripe remedios naturales", "resfriado remedios"],
    "tos": ["tos remedios naturales", "aliviar la tos"],
    "alergia": ["alergia remedios naturales", "antihistamínico natural"],
    "artritis": ["artritis remedios naturales", "dolor articular remedios"],
    "articulaciones": ["articulaciones sanas remedios", "dolor de rodilla"],
    "envejecimiento": ["antienvejecimiento natural", "rejuvenecer naturalmente"],
    "quemaduras": ["quemaduras remedios naturales", "piel quemada remedios"],
    "laxante": ["estreñimiento remedios", "laxante natural"],
    "estreñimiento": ["estreñimiento remedios naturales", "digestión lenta"],
    "obesidad": ["control de peso natural", "bajar de peso naturalmente"],
    "adelgaz": ["perder peso naturalmente", "remedios para adelgazar"],
    "retención": ["retención de líquidos remedios", "desinflamar líquidos"],
    "sudor": ["sudoración excesiva remedios", "mal olor corporal"],
    "olor": ["mal olor remedios", "desodorante natural"],
}

# ================================================================
# 🎯 CLASIFICADOR DE INGREDIENTES
# ================================================================
def clasificar_ingrediente(ingrediente):
    ing_lower = ingrediente.lower()
    if any(k in ing_lower for k in ["mentol", "alcanfor", "eucaliptol", "terpeno", "extracto", "aceite esencial", "resina"]):
        return "compuesto"
    if any(k in ing_lower for k in ["omega", "dha", "epa", "ácido graso", "aceite de pescado", "aceite de krill", "linaza", "chía", "linoleico"]):
        return "lipido"
    if any(k in ing_lower for k in ["colágeno", "colageno", "proteína", "proteina", "aminoácido", "whey", "creatina", "bcaa"]):
        return "proteina"
    if any(k in ing_lower for k in ["vitamina", "ácido fólico", "biotina", "retinol", "tiamina", "riboflavina"]):
        return "micronutriente"
    if any(k in ing_lower for k in ["magnesio", "zinc", "hierro", "calcio", "potasio", "selenio", "cromo", "yodo"]):
        return "micronutriente"
    if any(k in ing_lower for k in ["naranja", "limón", "fresa", "manzana", "plátano", "piña", "mango", "papaya", "uva", "sandía", "kiwi", "guayaba", "granada", "coco", "jitomate", "tamarindo"]):
        return "fruta"
    if any(k in ing_lower for k in ["hongo", "reishi", "shiitake", "melena de león", "cordyceps", "levadura", "probiótico", "lactobacillus"]):
        return "probiotico"
    if any(k in ing_lower for k in ["cúrcuma", "jengibre", "ginseng", "maca", "ashwagandha", "valeriana", "regaliz", "alcachofa", "betabel", "camote"]):
        return "raiz"
    return "planta"

# ================================================================
# 🧠 UTILIDADES DE ESTADO (compartidas)
# ================================================================
def _leer_json(ruta, defecto):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto

def _escribir_json(ruta, data):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def cargar_estado(modo):
    ruta = ESTADO_SHORT_FILE if modo == "short" else ESTADO_LARGO_FILE
    return _leer_json(ruta, {"publicaciones_hoy": 0, "fecha": None, "ultima_publicacion": None})

def guardar_estado(estado, modo):
    ruta = ESTADO_SHORT_FILE if modo == "short" else ESTADO_LARGO_FILE
    _escribir_json(ruta, estado)

def cargar_ingredientes_usados(modo):
    ruta = INGREDIENTES_SHORT_FILE if modo == "short" else INGREDIENTES_LARGO_FILE
    d = _leer_json(ruta, {"ingredientes": [], "fecha_reinicio": None})
    return d if isinstance(d, dict) else {"ingredientes": []}

def guardar_ingrediente_usado(ingrediente, producto, modo):
    data = cargar_ingredientes_usados(modo)
    hoy = datetime.now().date().isoformat()
    if modo == "short" and data.get("fecha_reinicio") != hoy:
        data["ingredientes"] = []
        data["fecha_reinicio"] = hoy
    entry = f"{ingrediente}|{producto}"
    lst = data.get("ingredientes", [])
    if entry not in lst:
        lst.append(entry)
    if modo == "largo" and len(lst) > 80:
        lst = lst[-80:]
    data["ingredientes"] = lst
    ruta = INGREDIENTES_SHORT_FILE if modo == "short" else INGREDIENTES_LARGO_FILE
    _escribir_json(ruta, data)

def reiniciar_ingredientes(modo):
    ruta = INGREDIENTES_SHORT_FILE if modo == "short" else INGREDIENTES_LARGO_FILE
    _escribir_json(ruta, {"ingredientes": [], "fecha_reinicio": datetime.now().date().isoformat()})

def cargar_titulos(modo):
    ruta = TITULOS_SHORT_FILE if modo == "short" else TITULOS_LARGO_FILE
    d = _leer_json(ruta, {"titulos": []})
    return d.get("titulos", []) if isinstance(d, dict) else []

def guardar_titulo(titulo, modo):
    lista = cargar_titulos(modo)
    if titulo not in lista:
        lista.append(titulo)
        if len(lista) > 100:
            lista = lista[-100:]
    ruta = TITULOS_SHORT_FILE if modo == "short" else TITULOS_LARGO_FILE
    _escribir_json(ruta, {"titulos": lista})

def cargar_videos_largos_recientes():
    return _leer_json(VIDEOS_LARGOS_RECIENTES_FILE, [])

def guardar_video_largo_reciente(video_id, titulo, ingrediente, problema):
    lista = cargar_videos_largos_recientes()
    lista.insert(0, {
        "video_id": video_id,
        "titulo": titulo,
        "ingrediente": ingrediente,
        "problema": problema,
        "fecha": datetime.now(pytz.timezone("America/Mexico_City")).isoformat()
    })
    _escribir_json(VIDEOS_LARGOS_RECIENTES_FILE, lista[:30])

# ================================================================
# 🕐 VENTANA HORARIA Y ANTI-REPETICIÓN
# ================================================================
def deberia_publicar_ahora(estado, modo):
    tz = pytz.timezone("America/Mexico_City")
    ahora = datetime.now(tz)
    hoy = ahora.date().isoformat()
    if estado.get("fecha") != hoy:
        estado["fecha"] = hoy
        estado["publicaciones_hoy"] = 0
    limite = MAX_SHORTS_DIA if modo == "short" else MAX_LARGOS_DIA
    if estado.get("publicaciones_hoy", 0) >= limite:
        print(f"✅ Límite diario de {modo}s alcanzado.")
        return False

    forzar = os.getenv("FORZAR_PUBLICACION", "0") == "1"
    if not forzar and HORA_EXCLUIR_INICIO <= ahora.hour < HORA_EXCLUIR_FIN:
        print(f"🌙 Madrugada ({ahora.hour}h CDMX). No publico.")
        return False

    ultima = estado.get("ultima_publicacion")
    if ultima:
        diff = (ahora - datetime.fromisoformat(ultima)).total_seconds() / 3600
        if modo == "largo":
            intervalo = random.uniform(INTERVALO_LARGO_MIN_HORAS, INTERVALO_LARGO_MAX_HORAS)
        else:
            intervalo = random.uniform(INTERVALO_SHORT_MIN_HORAS, INTERVALO_SHORT_MAX_HORAS)
        if diff < intervalo:
            print(f"⏳ Esperando {intervalo:.1f}h entre {modo}s (han pasado {diff:.1f}h).")
            return False
    if not forzar:
        retraso = random.randint(0, RETRASO_MAX_MINUTOS * 60)
        if retraso > 0:
            print(f"⏳ Retraso aleatorio: {retraso // 60} min...")
            time.sleep(retraso)
    return True

# ================================================================
# 🔥 SELECCIÓN DE PRODUCTO E INGREDIENTE
# ================================================================
def seleccionar_producto_e_ingrediente(modo):
    df = pd.read_excel(EXCEL_FILE, sheet_name="Productos")
    df = df[df["imagen_url"].notna() & (df["imagen_url"] != "")]
    df = df[df["ingredientes_clave"].notna() & (df["ingredientes_clave"] != "")]
    usados_data = cargar_ingredientes_usados(modo)
    usados = usados_data.get("ingredientes", [])

    max_intentos = 50 if modo == "short" else 60
    for _ in range(max_intentos):
        producto = df.sample(1).iloc[0].to_dict()
        nombre = producto.get("nombre", "")
        claves_raw = re.split(r'[,/;]|\s+y\s+', str(producto.get("ingredientes_clave", "")))
        claves = [c.strip() for c in claves_raw if c.strip() and len(c.strip()) > 3]
        claves = [c for c in claves if not c.lower().startswith("sabor")]
        if not claves:
            continue
        ingrediente = random.choice(claves)
        if modo == "short":
            if nombre not in [u.split("|")[1] for u in usados]:
                return producto, ingrediente
        else:
            if f"{ingrediente}|{nombre}" not in usados:
                print(f"✅ Par elegido: {ingrediente} → {nombre}")
                return producto, ingrediente

    print(f"🔄 Pool agotado ({modo}). Reiniciando historial...")
    reiniciar_ingredientes(modo)
    producto = df.sample(1).iloc[0].to_dict()
    claves_raw = re.split(r'[,/;]|\s+y\s+', str(producto.get("ingredientes_clave", "")))
    claves = [c.strip() for c in claves_raw if c.strip() and len(c.strip()) > 3]
    return producto, (claves[0] if claves else producto.get("nombre", ""))

# ================================================================
# 📚 CATÁLOGOS (solo para largos)
# ================================================================
def cargar_json_catalogo(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def obtener_info_ingrediente_catalogo(ingrediente):
    for item in cargar_json_catalogo(CATALOGO_INGREDIENTES):
        nombre = str(item.get("nombre", "")).lower()
        if nombre and (ingrediente.lower() in nombre or nombre in ingrediente.lower()):
            partes = []
            for clave in ["descripcion", "beneficios", "propiedades", "formas_de_uso", "caracteristicas_visuales", "datos_curiosos"]:
                val = item.get(clave)
                if val:
                    if isinstance(val, list):
                        val = ", ".join(map(str, val))
                    partes.append(f"{clave}: {val}")
            return " | ".join(partes)
    return ""

def obtener_curiosidad_catalogo(ingrediente):
    curios = cargar_json_catalogo(CATALOGO_CURIOSIDADES)
    if not curios:
        return ""
    relacionadas = [c for c in curios if ingrediente.lower() in json.dumps(c, ensure_ascii=False).lower()]
    elegida = random.choice(relacionadas) if relacionadas else random.choice(curios)
    return f"{elegida.get('titulo', '')} {elegida.get('dato_curioso', '')}".strip()

def obtener_keywords_aleatorias_virales(cantidad=5):
    todas = []
    for categoria, kws in KEYWORDS_VIRALES.items():
        todas.extend(kws)
    seleccionadas = []
    for _ in range(cantidad):
        if not todas:
            break
        pesos = [kw["peso"] for kw in todas]
        elegida = random.choices(todas, weights=pesos, k=1)[0]
        seleccionadas.append(elegida["kw"])
        todas.remove(elegida)
    return seleccionadas

# ================================================================
# 🎯 ANTI-REPETICIÓN DE TÍTULOS
# ================================================================
def firma_titulo(t):
    return " ".join(re.findall(r'\w+', t.lower())[:3])

def familia_titulo(t):
    tl = t.lower()
    if tl.startswith("para qué sirve") or tl.startswith("para que sirve"):
        return "para_que_sirve"
    if "secreto ancestral" in tl or tl.startswith("el secreto"):
        return "secreto_ancestral"
    if tl.startswith("¿"):
        return "pregunta"
    if "beneficios" in tl:
        return "beneficios"
    if "cómo usar" in tl or "como usar" in tl:
        return "como_usar"
    if "abuelos" in tl or "tradición" in tl or "tradicional" in tl:
        return "tradicional"
    if "verdad" in tl or "nadie te" in tl:
        return "verdad"
    return "power_otro"

def patron_saturado(titulo_candidato, modo, ventana=6, max_rep=2):
    titulos = cargar_titulos(modo)[-ventana:]
    fam = familia_titulo(titulo_candidato)
    conteo = sum(1 for t in titulos if familia_titulo(t) == fam)
    return conteo >= max_rep

def titulo_ya_existe(titulo_candidato, modo):
    titulos_publicados = cargar_titulos(modo)
    candidato_lower = titulo_candidato.lower().strip()
    firmas_recientes = [firma_titulo(x) for x in titulos_publicados[-6:]]
    if firma_titulo(titulo_candidato) in firmas_recientes:
        return True
    for t_pub in titulos_publicados:
        t_pub_lower = t_pub.lower().strip()
        if candidato_lower == t_pub_lower:
            return True
        pc = set(re.findall(r'\w+', candidato_lower))
        pp = set(re.findall(r'\w+', t_pub_lower))
        if pc and pp and len(pc & pp) / len(pc | pp) > 0.85:
            return True
    return False

def generar_titulo_power(ingrediente, problema, modo):
    problemas = [p.strip() for p in str(problema or "").split(",") if p.strip()]
    prob = problemas[0].lower() if problemas else "tu bienestar"
    if len(prob) > (26 if modo == "largo" else 22):
        prob = prob[:26 if modo == "largo" else 22].rsplit(" ", 1)[0]
    num = random.choice([3, 4, 5, 7] if modo == "largo" else [3, 4, 5])
    e1, e2 = random.sample(EMOJIS_TITULO, 2)
    formulas = FORMULAS_POWER_LARGO if modo == "largo" else FORMULAS_POWER_SHORT
    variadas = [f for lst in FORMULAS_TITULOS_VARIADAS.values() for f in lst]
    max_chars = 70 if modo == "largo" else 55

    for _ in range(20):
        if random.random() < 0.8:
            formula = random.choice(formulas)
        else:
            formula = random.choice(variadas)
        try:
            t = formula.format(ingrediente=ingrediente, ing=ingrediente, problema=prob,
                               prob=prob, prob_cap=prob.capitalize(),
                               problema_cap=prob.capitalize(), num=num, e1=e1, e2=e2)
        except KeyError:
            continue
        t = re.sub(r'\s+', ' ', t).strip()
        if len(t) > max_chars:
            t = t[:max_chars - 3].rsplit(" ", 1)[0] + " " + e2
        if any(p in t.lower() for p in PALABRAS_PROHIBIDAS_TITULO):
            continue
        if patron_saturado(t, modo) or titulo_ya_existe(t, modo):
            continue
        return t
    return f"{e1} {ingrediente}: tradición natural {e2}"[:max_chars]

def optimizar_titulo(titulo_ia, ingrediente, problema, modo):
    t = (titulo_ia or "").strip()
    titulo_limpio = re.sub(r'#\w+', '', t).strip()
    lower = titulo_limpio.lower()

    if any(p in lower for p in PALABRAS_PROHIBIDAS_TITULO):
        print(f"🛡️ Palabra prohibida → generando POWER ({modo})...")
        titulo_limpio = ""

    tiene_emoji = any(e in titulo_limpio for e in EMOJIS_TITULO)
    tiene_numero = bool(re.search(r'\d', titulo_limpio))
    power_words = ["secreto", "poder", "verdad", "descubre", "sorprende", "impacta", "razones", "efectos", "aliado"]
    es_power = tiene_emoji or tiene_numero or any(pw in lower for pw in power_words)

    min_len = 25 if modo == "largo" else 20
    max_len = 70 if modo == "largo" else 60
    if titulo_limpio and es_power and min_len <= len(titulo_limpio) <= max_len:
        if not patron_saturado(titulo_limpio, modo) and not titulo_ya_existe(titulo_limpio, modo):
            print(f"✅ Respetando título POWER de la IA: {titulo_limpio}")
            return titulo_limpio

    print(f"⚡ Generando título POWER ({modo})...")
    return generar_titulo_power(ingrediente, problema, modo)

# ================================================================
# 🏷️ GENERADOR DE TAGS
# ================================================================
def generar_tags_alto_volumen(ingrediente, problema, titulo="", modo="short"):
    ing = ingrediente.lower().strip()
    tipo = clasificar_ingrediente(ingrediente)
    tags = [
        ing, f"{ing} beneficios", f"para qué sirve {ing}",
        f"beneficios de {ing}", f"{ing} propiedades",
        f"{ing} en remedios naturales",
    ]
    if modo == "largo":
        tags.append(f"cómo usar {ing}")

    if tipo == "planta":
        tags.extend([f"planta {ing}", f"hierba {ing}", f"remedio {ing}", f"{ing} medicinal"])
        if ing not in ["mentol", "alcanfor", "resina"]:
            tags.extend([f"té de {ing}", f"infusión de {ing}"])
    elif tipo == "compuesto":
        tags.extend([f"{ing} beneficios", f"{ing} natural", f"extracto {ing}", f"{ing} propiedades"])
    elif tipo in ("lipido", "proteina", "micronutriente", "probiotico"):
        tags.extend([f"suplemento {ing}", f"{ing} natural", f"{ing} para salud"])
    elif tipo == "fruta":
        tags.extend([f"fruta {ing}", f"jugo de {ing}", f"{ing} natural"])
    elif tipo == "raiz":
        tags.extend([f"raíz de {ing}", f"{ing} medicinal", f"remedio {ing}"])

    prob_txt = str(problema or "").lower()
    agregados = 0
    for clave, frases in TAGS_SINTOMAS_VOLUMEN.items():
        if clave in prob_txt and agregados < 10:
            for fr in frases[:2]:
                if len(fr) <= 29:
                    tags.append(fr)
                    agregados += 1

    for prob in [p.strip().lower() for p in str(problema or "").split(",") if p.strip()][:5]:
        if 3 < len(prob) <= 28:
            tags.append(prob)
        fr = f"remedios para {prob}"
        if len(fr) <= 29:
            tags.append(fr)

    tags.extend(TAGS_MEGA_VOLUMEN)

    if titulo:
        palabras = [p.lower() for p in re.findall(r'[a-záéíóúüñ]+', titulo.lower()) if len(p) > 4]
        for p in palabras[:3]:
            if p not in tags:
                tags.append(p)

    unicos, vistos = [], set()
    for tg in tags:
        tg = re.sub(r'\s+', ' ', tg.strip().lower())
        if len(tg) < 3 or len(tg) > 29 or tg in vistos:
            continue
        if not re.match(r'^[a-záéíóúüñ0-9\s]+$', tg):
            continue
        if any(p in tg for p in PALABRAS_PROHIBIDAS_TITULO[:30]):
            continue
        unicos.append(tg)
        vistos.add(tg)

    out, total = [], 0
    for tg in unicos:
        if total + len(tg) + 1 > 492:
            break
        out.append(tg)
        total += len(tg) + 1

    max_tags = 18 if modo == "short" else 30
    return ", ".join(out[:max_tags])

def generar_tags_emergencia(ingrediente):
    ing = ingrediente.lower().strip()
    seguros = [ing, f"{ing} beneficios", f"{ing} natural", "remedios naturales", "remedios caseros",
               "salud natural", "medicina natural", "bienestar natural", "herbolaria mexicana",
               "plantas medicinales", "hierbas medicinales", "salud y bienestar", "vida saludable"]
    out, total = [], 0
    for t in seguros:
        if len(t) > 29 or len(t) < 3:
            continue
        if total + len(t) + 1 > 490:
            break
        out.append(t)
        total += len(t) + 1
    return ", ".join(out[:15])

def validar_tags_youtube(tags_str):
    if not tags_str:
        return "remedios naturales, salud natural, bienestar"
    tags_validos = []
    for tag in [t.strip().lower() for t in tags_str.split(",") if t.strip()]:
        tl = re.sub(r'\s+', ' ', tag).strip()
        if len(tl) > 29 or len(tl) < 3 or "..." in tl:
            continue
        if not re.match(r'^[a-záéíóúüñ0-9\s]+$', tl):
            continue
        if tl not in tags_validos:
            tags_validos.append(tl)
    if len(tags_validos) < 3:
        tags_validos = ["remedios naturales", "salud natural", "bienestar"]
    out, total = [], 0
    for t in tags_validos[:30]:
        if total + len(t) + 1 > 495:
            break
        out.append(t)
        total += len(t) + 1
    return ", ".join(out)

# ================================================================
# 🎤 VOZ Y AUDIO
# ================================================================
async def _generar_audio_interno(texto, path, voz_config):
    texto_limpio = re.sub(r'[^\w\sáéíóúüñÁÉÍÓÚÜÑ0-9\s.,;:!?¿¡\'"]', '', texto)
    await edge_tts.Communicate(texto_limpio, voz_config["voz"], rate=voz_config["velocidad"]).save(path)

def validar_voz():
    for voz in VOCES_DISPONIBLES:
        try:
            print(f"🎤 Probando voz: {voz['voz']}...")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_generar_audio_interno("Prueba de voz.", "test_voz.mp3", voz))
            loop.close()
            if os.path.exists("test_voz.mp3") and os.path.getsize("test_voz.mp3") > 100:
                os.remove("test_voz.mp3")
                print(f"✅ Voz seleccionada: {voz['voz']}")
                return voz
        except Exception as e:
            print(f"⚠️ Voz {voz['voz']} no disponible: {str(e)[:80]}")
    return VOCES_DISPONIBLES[0]

def generar_audio_con_reintentos(texto, path, voz_principal, max_intentos=3):
    for intento in range(max_intentos):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_generar_audio_interno(texto, path, voz_principal))
            loop.close()
            if os.path.exists(path) and os.path.getsize(path) > 100:
                if intento > 0:
                    print(f"   ✅ Audio en intento {intento + 1}/{max_intentos}")
                return path
        except Exception as e:
            error_msg = str(e)
            print(f"   ⚠️ Audio intento {intento + 1}: {error_msg[:80]}")
            if intento < max_intentos - 1:
                time.sleep(2 ** intento)
    print(f"   🔄 Probando voces alternativas...")
    for voz_alt in VOCES_DISPONIBLES:
        if voz_alt["voz"] == voz_principal["voz"]:
            continue
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_generar_audio_interno(texto, path, voz_alt))
            loop.close()
            if os.path.exists(path) and os.path.getsize(path) > 100:
                print(f"   ✅ Audio con voz alternativa: {voz_alt['voz']}")
                return path
        except Exception as e:
            print(f"   ⚠️ Alternativa {voz_alt['voz']} falló: {str(e)[:60]}")
    return None

# ================================================================
# 🖼️ IMÁGENES: PEXELS + FLUX
# ================================================================
def buscar_imagen_pexels(query, intentos=3, orientacion="landscape"):
    if not PEXELS_API_KEY:
        return None
    for intento in range(intentos):
        try:
            params = {"query": f"{query} {random.choice(['natural', 'healthy', 'close up', 'cinematic'])}",
                      "orientation": orientacion, "per_page": 6, "page": random.randint(1, 5)}
            r = requests.get("https://api.pexels.com/v1/search",
                             headers={"Authorization": PEXELS_API_KEY}, params=params, timeout=15)
            if r.status_code == 200 and r.json().get("photos"):
                return random.choice(r.json()["photos"][:4])["src"]["large2x"]
        except Exception:
            pass
        time.sleep(3)
    return None

def descargar_imagen(url, salida, size=(1920, 1080)):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content))
    if img.mode != "RGB":
        fondo = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode in ("RGBA", "LA", "P"):
            rgba = img.convert("RGBA")
            fondo.paste(rgba, mask=rgba.split()[3])
            img = fondo
        else:
            img = img.convert("RGB")
    img = ImageOps.fit(img, size, Image.Resampling.LANCZOS)
    img.save(salida, "JPEG", quality=90)
    return salida

SEGMENTO_FLUX_SUFFIX_HORIZONTAL = (", ultra vivid saturated colors, dramatic cinematic lighting, high-contrast macro photography, "
                                   "lush botanical herbal theme, glossy dew textures, dark vignette edges with bright glowing subject, "
                                   "clean negative space in the lower third for text overlay, "
                                   "no text, no watermark, no people, widescreen 16:9")

SEGMENTO_FLUX_SUFFIX_VERTICAL = (", photorealistic photography, natural lighting, vivid saturated colors, "
                                 "cinematic composition, botanical and herbal theme, shallow depth of field, "
                                 "no text, no watermark, no people, vertical portrait 9:16")

def _flux_cloudflare(query, salida, suffix, size):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    r = requests.post(url, headers={"Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}"},
                      json={"prompt": query + suffix, "steps": 4}, timeout=90)
    r.raise_for_status()
    b64 = (r.json().get("result") or {}).get("image")
    if not b64:
        raise ValueError(f"Cloudflare no devolvió imagen: {str(r.json())[:200]}")
    with open(salida, "wb") as f:
        f.write(base64.b64decode(b64))
    with Image.open(salida) as im:
        ImageOps.fit(im.convert("RGB"), size, Image.Resampling.LANCZOS).save(salida, "JPEG", quality=90)
    return salida

def buscar_imagen_segmento(query_en, salida, modo):
    if modo == "short":
        suffix = SEGMENTO_FLUX_SUFFIX_VERTICAL
        size = (1080, 1920)
        orientacion = "portrait"
    else:
        suffix = SEGMENTO_FLUX_SUFFIX_HORIZONTAL
        size = (1920, 1080)
        orientacion = "landscape"

    if CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID:
        for intento in range(1, 4):
            try:
                print(f"   🎨 Flux intento {intento}/3...")
                _flux_cloudflare(query_en, salida, suffix, size)
                print(f"   ✅ Imagen Flux generada")
                return salida
            except Exception as e:
                print(f"   ⚠️ Flux intento {intento} falló: {e}")
                time.sleep(2)
        print("   ⚠️ Flux falló 3 veces. Usando Pexels.")
    else:
        print("   ⚠️ Sin Cloudflare. Usando Pexels.")

    url_img = buscar_imagen_pexels(query_en, orientacion=orientacion)
    if url_img:
        try:
            return descargar_imagen(url_img, salida, size)
        except Exception as e:
            print(f"   ⚠️ Pexels falló: {e}")
    fallback = "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=1920&fit=crop"
    return descargar_imagen(fallback, salida, size)

def potenciar_imagen(img_path):
    try:
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            im = ImageEnhance.Color(im).enhance(1.35)
            im = ImageEnhance.Contrast(im).enhance(1.18)
            im = ImageEnhance.Brightness(im).enhance(1.05)
            im = ImageEnhance.Sharpness(im).enhance(1.3)
            im.save(img_path, "JPEG", quality=90)
    except Exception as e:
        print(f"⚠️ Error potenciando: {e}")
    return img_path

# ================================================================
# 🎨 THUMBNAIL ENGINE (solo largos)
# ================================================================
FONT_THUMB_URL = "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf"
FONT_THUMB_LOCAL = "Anton-Regular.ttf"

def asegurar_fuente_thumbnail():
    if os.path.exists(FONT_THUMB_LOCAL):
        return FONT_THUMB_LOCAL
    try:
        r = requests.get(FONT_THUMB_URL, timeout=30)
        r.raise_for_status()
        with open(FONT_THUMB_LOCAL, "wb") as f:
            f.write(r.content)
        print("✅ Fuente Anton descargada")
        return FONT_THUMB_LOCAL
    except Exception:
        return FUENTE

def _medir(texto, font, stroke=0):
    return ImageDraw.Draw(Image.new("RGBA", (10, 10))).textbbox((0, 0), texto, font=font, stroke_width=stroke)

def render_texto_gradiente(texto, font_path, size, stroke=10, top=(255, 242, 90), bottom=(255, 150, 0)):
    font = ImageFont.truetype(font_path, size)
    b = _medir(texto, font, stroke)
    w = (b[2] - b[0]) + stroke * 2 + 8
    h = (b[3] - b[1]) + stroke * 2 + 8
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    ox, oy = stroke + 4 - b[0], stroke + 4 - b[1]
    d.text((ox, oy), texto, font=font, fill=(10, 10, 10, 255), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    t = np.linspace(0, 1, h)[:, None]
    grad_rgb = (np.array(top, float) * (1 - t) + np.array(bottom, float) * t).astype(np.uint8)
    grad[:, :, :3] = np.broadcast_to(grad_rgb[:, None, :], (h, w, 3))
    grad[:, :, 3] = 255
    grad_img = Image.fromarray(grad, "RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((ox, oy), texto, font=font, fill=255)
    grad_img.putalpha(mask)
    return Image.alpha_composite(out, grad_img)

def render_texto_solido(texto, font_path, size, fill=(255, 255, 255), stroke=8):
    font = ImageFont.truetype(font_path, size)
    b = _medir(texto, font, stroke)
    w = (b[2] - b[0]) + stroke * 2 + 8
    h = (b[3] - b[1]) + stroke * 2 + 8
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((stroke + 4 - b[0], stroke + 4 - b[1]), texto, font=font,
                             fill=fill + (255,), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    return img

def render_banner(texto, font_path, size, bg=(198, 30, 30), fg=(255, 255, 255), borde=(255, 235, 59), pad_x=28, pad_y=12):
    font = ImageFont.truetype(font_path, size)
    b = _medir(texto, font)
    tw, th = b[2] - b[0], b[3] - b[1]
    w = tw + pad_x * 2 + 8
    h = th + pad_y * 2 + 8
    img = Image.new("RGBA", (w + 14, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([7, 10, w + 7, h + 10], radius=14, fill=(0, 0, 0, 140))
    d.rounded_rectangle([7, 6, w + 7, h + 6], radius=14, fill=bg + (255,), outline=borde + (255,), width=4)
    d.text((7 + pad_x - b[0], 6 + pad_y - b[1]), texto, font=font, fill=fg + (255,))
    return img

def _fit(texto, font_path, size_max, size_min, ancho_max, renderer, **kw):
    size = size_max
    while size > size_min:
        img = renderer(texto, font_path, size, **kw)
        if img.width <= ancho_max:
            return img
        size -= 6
    return renderer(texto, font_path, size_min, **kw)

FLUX_PROMPT_SUFFIX = (", dramatic macro photography, vivid saturated colors, cinematic lighting, "
                      "professional youtube thumbnail background, no text, no watermark, widescreen 16:9")

def _flux_cloudflare_thumb(query, salida):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    r = requests.post(url, headers={"Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}"},
                      json={"prompt": query + FLUX_PROMPT_SUFFIX, "steps": 4}, timeout=120)
    r.raise_for_status()
    b64 = (r.json().get("result") or {}).get("image")
    if not b64:
        raise ValueError("Cloudflare sin imagen")
    with open(salida, "wb") as f:
        f.write(base64.b64decode(b64))
    return salida

def buscar_fondo_flux_thumb(query, salida="bg_ia.jpg", intentos=3):
    providers = []
    if CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID:
        providers.append(("Cloudflare", _flux_cloudflare_thumb))
    if not providers:
        return None
    for intento in range(1, intentos + 1):
        nombre, fn = providers[0]
        try:
            print(f"🎨 Fondo miniatura Flux ({nombre}) intento {intento}/{intentos}...")
            return fn(query, salida)
        except Exception as e:
            print(f"⚠️ Flux falló: {e}")
            time.sleep(3)
    return None

def crear_miniatura_larga(img_base, url_producto, ingrediente, problema, titulo_seguro, salida="thumb_largo.jpg"):
    try:
        fuente = asegurar_fuente_thumbnail()
        with Image.open(img_base) as bgf:
            bg = ImageOps.fit(bgf.convert("RGB"), (1280, 720), Image.Resampling.LANCZOS)
        bg = ImageEnhance.Color(bg).enhance(1.45)
        bg = ImageEnhance.Contrast(bg).enhance(1.22)
        bg = ImageEnhance.Brightness(bg).enhance(1.05)
        bg = bg.convert("RGBA")

        capa = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        for x in range(0, 880):
            d.line([(x, 0), (x, 720)], fill=(0, 0, 0, int(200 * (1 - x / 880))))
        for y in range(540, 720):
            d.line([(0, y), (1280, y)], fill=(0, 0, 0, int(140 * ((y - 540) / 180))))
        bg = Image.alpha_composite(bg, capa)

        bloques = []
        linea1 = (" ".join(ingrediente.split()[:2]) or "REMEDIOS NATURALES").upper()
        try:
            bloques.append(_fit(linea1, fuente, 150, 64, 780, render_texto_gradiente))
        except Exception:
            bloques.append(_fit(linea1, fuente, 150, 64, 780, render_texto_solido, fill=(255, 214, 102)))
        bloques.append(render_texto_solido("PARA", fuente, 56))

        partes = [p.strip() for p in (problema or "").split(",") if p.strip()]
        if not partes:
            palabras = [p for p in re.sub(r'[^\w\sáéíóúñÁÉÍÓÚÑ]', '', titulo_seguro).split() if len(p) > 3]
            partes = [" ".join(palabras[:4])] if palabras else ["BIENESTAR NATURAL"]
        b1, b2 = [], []
        for p in partes:
            if not b2 and len(" ".join(b1 + [p])) <= 30:
                b1.append(p)
            else:
                b2.append(p)
        bloques.append(_fit(" ".join(b1).upper(), fuente, 74, 40, 740, render_banner, bg=(198, 30, 30)))
        if b2:
            bloques.append(_fit(("Y " + " ".join(b2)).upper(), fuente, 74, 40, 740, render_banner, bg=(20, 90, 40), borde=(255, 255, 255)))

        y = 28
        for blk in bloques:
            try:
                rot = blk.rotate(2, expand=True, resample=Image.BICUBIC)
                bg.paste(rot, (46, y), rot)
                y += rot.height + 8
            except Exception:
                pass
            if y > 545:
                break

        try:
            rp = requests.get(url_producto, timeout=20, verify=False)
            prod = Image.open(io.BytesIO(rp.content)).convert("RGBA")
            try:
                prod = remove(prod)
            except Exception:
                pass
            ph = 600
            prod = prod.resize((max(1, int(prod.width * (ph / prod.height))), ph), Image.Resampling.LANCZOS)
            gx = 1280 - prod.width - 30
            gy = (720 - ph) // 2 - 20
            halo = Image.new("RGBA", bg.size, (0, 0, 0, 0))
            ImageDraw.Draw(halo).ellipse([gx - 60, gy + ph * 0.45, gx + prod.width + 60, gy + ph + 80], fill=(255, 255, 255, 120))
            halo = halo.filter(ImageFilter.GaussianBlur(40))
            bg = Image.alpha_composite(bg, halo)
            bg.paste(prod, (gx, gy), prod)
            print("   ✅ Producto pegado en miniatura")
        except Exception as e:
            print(f"⚠️ Producto en miniatura falló: {e}")

        bar = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        db = ImageDraw.Draw(bar)
        db.rectangle([(0, 648), (1280, 720)], fill=(0, 0, 0, 175))
        db.text((40, 664), titulo_seguro.upper()[:64], font=ImageFont.truetype(fuente, 40), fill=(255, 214, 102, 255))
        bg = Image.alpha_composite(bg, bar)

        bg.convert("RGB").save(salida, "JPEG", quality=93)
        print(f"✅ Miniatura V3 creada: {salida}")
        return salida
    except Exception as e:
        print(f"⚠️ Error miniatura: {e}")
        return None

# ================================================================
# 📤 YOUTUBE (compartido)
# ================================================================
def obtener_credenciales_youtube():
    creds = Credentials.from_authorized_user_info(YOUTUBE_USER_TOKEN)
    if creds.expired and creds.refresh_token:
        print("🔄 Token expirado, refrescando...")
        try:
            creds.refresh(Request())
            print("✅ Token refrescado")
        except Exception as e:
            print(f"❌ Error refrescando: {e}")
            sys.exit(1)
    return creds

def fijar_comentario_contacto(youtube, video_id, ingrediente="", problema="", modo="short"):
    try:
        prob_corto = problema.split(",")[0].strip().capitalize() if problema else "Tu bienestar"
        if modo == "short":
            texto = (
                f"🌿 ¿{prob_corto}? El {ingrediente} es un secreto de la herbolaria mexicana que los abuelos amaban.\n\n"
                f"👇 ¿Ya lo probaste? Cuéntame tu experiencia\n\n"
                f"📲 WhatsApp: {WHATSAPP_NUMBER}\n"
                f"📞 Teléfono: {TELEFONO_NUMBER}\n"
                f"🤖 Telegram: {TELEGRAM_BOT}\n"
                f"🔑 CONTRASEÑA DEL BOT: {TELEGRAM_PASSWORD}\n\n"
                f"Suscríbete para más remedios naturales 🌱"
            )
        else:
            texto = (
                f"🌿 {ingrediente.upper()} para {problema.split(',')[0].strip().lower() if problema else 'tu bienestar'}: "
                f"¿lo habías usado antes?\n"
                f"👇 Cuéntame en los comentarios qué otro remedio natural quieres que investigue\n\n"
                f"📲 WhatsApp: {WHATSAPP_NUMBER}\n"
                f"📞 Teléfono: {TELEFONO_NUMBER}\n"
                f"🤖 Telegram: {TELEGRAM_BOT}\n"
                f"🔑 CONTRASEÑA DEL BOT: {TELEGRAM_PASSWORD}"
            )
        youtube.commentThreads().insert(
            part="snippet",
            body={"snippet": {"videoId": video_id,
                              "topLevelComment": {"snippet": {"textOriginal": texto}}}}
        ).execute()
        print("✅ Comentario con pregunta publicado")
    except Exception as e:
        print(f"⚠️ Error comentario: {e}")

# ================================================================
# 🤖 IA: GENERACIÓN DE CONTENIDO
# ================================================================
def ia_genera_contenido_short(producto):
    producto_info = f"""
NOMBRE: {producto.get('nombre', 'N/A')}
PRESENTACIÓN: {producto.get('presentacion', 'N/A')}
RECOMENDADO PARA: {producto.get('recomendado_para', 'N/A')}
INGREDIENTES CLAVE: {producto.get('ingredientes_clave', 'N/A')}
BENEFICIOS: {producto.get('beneficios', 'N/A')}
MODO DE EMPLEO: {producto.get('MODO DE EMPLEO / DOSIS', 'N/A')}
"""
    problema = producto.get('recomendado_para', '')
    tema_viral = random.choice(TEMAS_VIRALES_SALUD)
    keywords = obtener_keywords_aleatorias_virales(8)
    prohibidas_str = ", ".join(f'"{p}"' for p in PALABRAS_PROHIBIDAS_TITULO[:40]) + "..."

    prompt = f"""Eres experto en herbolaria y SEO para YouTube Shorts. Creas contenido VIRAL y SEGURO.

📦 PRODUCTO:
{producto_info}

🎯 TEMA: {tema_viral['tema'].upper()}
💊 PROBLEMA: {problema}
🔑 KEYWORDS: {', '.join(keywords)}

📋 JSON ESTRICTO:
{{
    "ingrediente_elegido": "Nombre real del ingrediente (NO 'sabor X')",
    "titulo": "Título POWER con EMOJI + número + power word. <55 chars. Ej: '🌿 Zarzaparrilla: 3 SECRETOS para tu circulación ⚡'",
    "guion_segmento_1": "25 segundos (65-75 palabras). PRIMERA ORACIÓN = ingrediente + beneficio en <15 palabras. Incluye disclaimer educativo.",
    "guion_segmento_2": "20 segundos (50-60 palabras). Termina EXACTAMENTE con: '¿Quieres saber más o adquirir este producto? Contáctanos por WhatsApp al número en la descripción, o a nuestro asesor inteligente de telegram'",
    "gancho_descripcion": "máx 90 caracteres",
    "contexto_descripcion": "1 oración",
    "query_pexels": "query en inglés para imagen vertical"
}}

🚨 POLÍTICA: NUNCA uses: {prohibidas_str}
✅ MARCOS SEGUROS: "apoya", "favorece", "contribuye al bienestar", "aliado natural"
"""

    for intento in range(6):
        try:
            print(f"🤖 IA generando Short (intento {intento + 1}/6)...")
            r = requests.post("https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                json={"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
                      "temperature": 0.9, "max_tokens": 1400, "response_format": {"type": "json_object"}}, timeout=90)
            r.raise_for_status()
            resp = r.json()["choices"][0]["message"]["content"].strip()
            resp = re.sub(r'`json\s*', '', resp).replace('`', '')
            i0, i1 = resp.find('{'), resp.rfind('}')
            data = json.loads(resp[i0:i1 + 1] if i0 != -1 and i1 != -1 else resp, strict=False)

            if "ingrediente_elegido" not in data or "guion_segmento_1" not in data:
                raise ValueError("JSON incompleto")

            guion_seg2 = data.get("guion_segmento_2", "")
            if "asesor inteligente de telegram" not in guion_seg2.lower():
                cta = "¿Quieres saber más o adquirir este producto? Contáctanos por WhatsApp al número en la descripción, o a nuestro asesor inteligente de telegram"
                orac = re.split(r'(?<=[.!?])\s+', guion_seg2)
                if len(orac) > 1:
                    orac = orac[:-1]
                data["guion_segmento_2"] = " ".join(orac + [cta])

            ingrediente = data["ingrediente_elegido"]
            data["titulo"] = optimizar_titulo(data.get("titulo", ""), ingrediente, problema, "short")
            data["tags"] = generar_tags_alto_volumen(ingrediente, problema, data.get("titulo", ""), "short")

            print(f"✅ IA Short generada. Ingrediente: {ingrediente}")
            print(f"⚡ Título: {data['titulo']}")
            return data
        except Exception as e:
            print(f"❌ Intento {intento + 1} falló: {e}")
            if intento == 5:
                sys.exit(1)
            time.sleep(5)

def ia_genera_guion_largo(producto, ingrediente, tema_viral):
    info_catalogo = obtener_info_ingrediente_catalogo(ingrediente) or "Sin ficha en catálogo."
    curiosidad = obtener_curiosidad_catalogo(ingrediente) or ""
    problema = producto.get('recomendado_para', '')
    keywords = obtener_keywords_aleatorias_virales(8)
    prohibidas_str = ", ".join(f'"{p}"' for p in PALABRAS_PROHIBIDAS_TITULO[:40]) + "..."

    prompt = f"""Eres experto en herbolaria y SEO para YouTube. Creas videos LARGOS (3-4 min, horizontal) SEGUROS.

📦 PRODUCTO: {producto.get('nombre')} | RECOMENDADO PARA: {problema}
INGREDIENTES CLAVE: {producto.get('ingredientes_clave')}
BENEFICIOS: {producto.get('beneficios')}
MODO DE EMPLEO: {producto.get('MODO DE EMPLEO / DOSIS')}

🌱 INGREDIENTE ESTRELLA (NO lo cambies): {ingrediente}
📚 FICHA: {info_catalogo}
💡 CURIOSIDAD: {curiosidad}
🎯 TEMA: {tema_viral['tema'].upper()}
🔑 KEYWORDS: {', '.join(keywords)}

🎬 8 SEGMENTOS:
1. "hook" (35-45 palabras): PRIMERA ORACIÓN = ingrediente + beneficio en <15 palabras
2. "problema" (65-80 palabras)
3. "ingrediente" (95-110 palabras)
4-6. "beneficio_1/2/3" (65-80 palabras c/u)
7. "producto" (120-140 palabras): {producto.get('nombre')}
8. "cta" (100-120 palabras): termina EXACTAMENTE con "¿Quieres saber más o adquirir este producto? Contáctanos por WhatsApp o a nuestro asesor por Telegram, los contactos están en la descripción."

Cada segmento incluye "texto_pantalla" (3-4 palabras) y "query_pexels" (inglés, 16:9).

📝 TÍTULO POWER: <70 chars, con 1 emoji y 1 número. PROHIBIDO iniciar con "Para qué sirve" o "El secreto ancestral del". Ejemplos:
- "🌿 {ingrediente}: 3 SECRETOS para {problema.split(',')[0] if problema else 'bienestar'} ⚡"
- "🫀 ¿{problema.split(',')[0] if problema else 'bienestar'}? {ingrediente} lo cambia todo 🌿"

🚨 NUNCA: {prohibidas_str}
✅ USA: "apoya", "favorece", "contribuye al bienestar", "aliado natural"

JSON ESTRICTO:
{{
  "ingrediente_real": "{ingrediente}",
  "titulo": "título POWER <70 chars",
  "segmentos": {{
    "hook": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "problema": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "ingrediente": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "beneficio_1": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "beneficio_2": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "beneficio_3": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "producto": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}},
    "cta": {{"texto": "...", "texto_pantalla": "...", "query_pexels": "..."}}
  }},
  "gancho_descripcion": "máx 90 caracteres",
  "contexto_descripcion": "1-2 oraciones"
}}"""

    for intento in range(5):
        try:
            print(f"🤖 IA generando guion largo (intento {intento + 1}/5)...")
            r = requests.post("https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                json={"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
                      "temperature": 0.9, "max_tokens": 3000, "response_format": {"type": "json_object"}}, timeout=120)
            r.raise_for_status()
            resp = r.json()["choices"][0]["message"]["content"].strip()
            resp = re.sub(r'`json\s*', '', resp).replace('`', '')
            i0, i1 = resp.find('{'), resp.rfind('}')
            data = json.loads(resp[i0:i1 + 1], strict=False)

            orden = ["hook", "problema", "ingrediente", "beneficio_1", "beneficio_2", "beneficio_3", "producto", "cta"]
            segs = data.get("segmentos", {})
            for k in orden:
                if k not in segs or len(segs[k].get("texto", "")) < 30:
                    raise ValueError(f"Segmento {k} faltante o corto")

            cta_txt = segs["cta"]["texto"]
            if "contactos están en la descripción" not in cta_txt.lower():
                segs["cta"]["texto"] = cta_txt.rstrip() + " ¿Quieres saber más o adquirir este producto? Contáctanos por WhatsApp o a nuestro asesor por Telegram, los contactos están en la descripción."

            data["ingrediente_real"] = data.get("ingrediente_real") or ingrediente
            data["titulo"] = optimizar_titulo(data.get("titulo"), data["ingrediente_real"], problema, "largo")
            data["tags"] = generar_tags_alto_volumen(data["ingrediente_real"], problema, data.get("titulo", ""), "largo")

            print(f"✅ Guion largo listo. Ingrediente: {data['ingrediente_real']}")
            print(f"⚡ Título: {data.get('titulo')}")
            print(f"🏷️ Tags ({len(data['tags'].split(','))}): {data.get('tags')[:120]}...")
            return data
        except Exception as e:
            print(f"⚠️ Intento {intento + 1} falló: {e}")
            if intento == 4:
                sys.exit(1)
            time.sleep(8)

# ================================================================
# 🎬 OVERLAYS (compartidos)
# ================================================================
def crear_overlay_aviso(size, salida="aviso_overlay.png"):
    try:
        img = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        txt = "Contenido educativo. No sustituye la consulta médica."
        f = ImageFont.truetype(FUENTE, 40)
        tw = d.textbbox((0, 0), txt, font=f)[2]
        if size[0] == 1080:  # vertical
            d.rounded_rectangle([((1080 - tw) // 2 - 30, 1500), ((1080 + tw) // 2 + 30, 1570)], radius=18, fill=(0, 0, 0, 165))
            d.text(((1080 - tw) // 2, 1516), txt, font=f, fill=(255, 255, 255, 235))
        else:  # horizontal
            d.rounded_rectangle([((1920 - tw) // 2 - 30, 60), ((1920 + tw) // 2 + 30, 130)], radius=18, fill=(0, 0, 0, 165))
            d.text(((1920 - tw) // 2, 76), txt, font=f, fill=(255, 255, 255, 235))
        img.save(salida)
        return salida
    except Exception as e:
        print(f"⚠️ Error overlay aviso: {e}")
        return None

def crear_overlay_cta_largo(salida="cta_overlay.png"):
    try:
        img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rectangle([(0, 930), (1920, 1080)], fill=(0, 0, 0, 185))
        texto = "CONTACTOS EN LA DESCRIPCIÓN"
        font = ImageFont.truetype(FUENTE, 62)
        tw = draw.textbbox((0, 0), texto, font=font)[2]
        draw.text(((1920 - tw) // 2, 938), texto, font=font, fill=(255, 214, 102, 255))
        img.save(salida)
        return salida
    except Exception as e:
        print(f"⚠️ Error overlay CTA: {e}")
        return None

def crear_imagen_texto_cta_short(texto, ancho=1080, alto=220):
    img = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fuente = None
    for ruta in [FUENTE, "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(ruta):
            fuente = ImageFont.truetype(ruta, 55)
            break
    if fuente is None:
        fuente = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), texto, font=fuente)
    pos_x = (ancho - (bbox[2] - bbox[0])) // 2
    pos_y = (alto - (bbox[3] - bbox[1])) // 2
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            if dx == 0 and dy == 0:
                continue
            draw.text((pos_x + dx, pos_y + dy), texto, font=fuente, fill=(0, 0, 0, 255))
    draw.text((pos_x, pos_y), texto, font=fuente, fill=(255, 255, 255, 255))
    return img

# ================================================================
# 🖼️ QUEMADO DE TEXTO (solo largos)
# ================================================================
def quemar_texto_pantalla(img_path, texto, salida, estilo="lower"):
    try:
        fuente = asegurar_fuente_thumbnail()
        with Image.open(img_path) as img:
            img = img.convert("RGBA")
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        texto_up = re.sub(r'[^\w\sáéíóúñÁÉÍÓÚÑ¡!¿?]', '', texto or "").upper().strip()
        if not texto_up:
            img.convert("RGB").save(salida, "JPEG", quality=90)
            return salida

        if estilo == "center":
            bloque = _fit(texto_up, fuente, 170, 70, int(1920 * 0.92), render_texto_gradiente)
            bloque = bloque.rotate(2, expand=True, resample=Image.BICUBIC)
            x = (1920 - bloque.width) // 2
            y = (1080 - bloque.height) // 2 - 60
            d.rounded_rectangle([x - 50, y - 40, x + bloque.width + 50, y + bloque.height + 40], radius=36, fill=(0, 0, 0, 150))
            capa.paste(bloque, (x, y), bloque)
            badge = render_banner("SALUD NATURAL", fuente, 46, bg=(198, 30, 30))
            capa.paste(badge, ((1920 - badge.width) // 2, y + bloque.height + 60), badge)
        else:
            for yy in range(1080 - 380, 1080):
                a = int(150 * ((yy - 700) / 380))
                d.line([(0, yy), (1920, yy)], fill=(0, 0, 0, a))
            banner = _fit(texto_up, fuente, 110, 48, int(1920 * 0.86), render_banner, bg=(198, 30, 30))
            banner = banner.rotate(-2, expand=True, resample=Image.BICUBIC)
            x = (1920 - banner.width) // 2
            capa.paste(banner, (x, 1080 - banner.height - 150), banner)

        img = Image.alpha_composite(img, capa)
        img.convert("RGB").save(salida, "JPEG", quality=90)
        return salida
    except Exception as e:
        print(f"⚠️ Error quemando texto: {e}")
        return img_path

def _cargar_fondo(url_o_ruta):
    if os.path.exists(url_o_ruta):
        return Image.open(url_o_ruta).convert("RGB")
    r = requests.get(url_o_ruta, timeout=20)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")

def componer_producto_horizontal(url_producto, fondo, salida="img_producto_largo.jpg"):
    try:
        fondo_img = ImageOps.fit(_cargar_fondo(fondo), (1920, 1080), Image.Resampling.LANCZOS)
        rp = requests.get(url_producto, timeout=20, verify=False)
        prod = Image.open(io.BytesIO(rp.content)).convert("RGBA")
        try:
            prod = remove(prod)
            print("   ✂️ Fondo del producto eliminado")
        except Exception as e:
            print(f"   ⚠️ rembg falló: {e}")
        th = int(1080 * 0.75)
        prod = prod.resize((int(prod.width * (th / prod.height)), th), Image.Resampling.LANCZOS)
        sombra = prod.copy().filter(ImageFilter.GaussianBlur(radius=25))
        x, y = 1920 - prod.width - 140, (1080 - th) // 2
        fondo_img.paste(sombra, (x - 12, y - 12), sombra)
        fondo_img.paste(prod, (x, y), prod)
        fondo_img.save(salida, "JPEG", quality=90)
        return salida
    except Exception as e:
        print(f"⚠️ Error componiendo producto: {e}")
        return None

# ================================================================
# 🎬 MONTAJE DE VIDEOS
# ================================================================
def efecto_ken_burns(img_path, duracion, direccion="in", size=(1920, 1080)):
    ANCHO, ALTO = size
    clip = ImageClip(img_path).set_duration(duracion)
    if direccion == "in":
        clip = clip.resize(lambda t: 1.0 + 0.25 * (t / duracion))
    else:
        clip = clip.resize(lambda t: 1.25 - 0.25 * (t / duracion))

    def crop_center(frame):
        h, w = frame.shape[:2]
        x1 = max(0, (w - ANCHO) // 2)
        y1 = max(0, (h - ALTO) // 2)
        return frame[y1:y1 + ALTO, x1:x1 + ANCHO]
    return clip.fl_image(crop_center)

def montar_video_largo(segmentos_img, salida="largo_final.mp4"):
    clips_video, clips_audio, duraciones = [], [], []
    for i, seg in enumerate(segmentos_img):
        audio = AudioFileClip(seg["audio_path"])
        dur = audio.duration + (PAUSA_ENTRE_SEGMENTOS if i < len(segmentos_img) - 1 else 0)
        duraciones.append(dur)
        clips_video.append(efecto_ken_burns(seg["img_path"], dur, "in" if i % 2 == 0 else "out"))
        clips_audio.append(audio)
        if i < len(segmentos_img) - 1:
            clips_audio.append(AudioClip(lambda t: 0, duration=PAUSA_ENTRE_SEGMENTOS))

    audio_narracion = concatenate_audioclips(clips_audio)
    video = concatenate_videoclips(clips_video, method="compose")
    duracion_total = audio_narracion.duration

    musicas = [f for f in os.listdir(".") if f.lower().endswith(".mp3")
               and not f.startswith(("seg", "test", "audio")) and os.path.getsize(f) > 100]
    audio_final = audio_narracion
    for m in musicas:
        try:
            mc = AudioFileClip(m)
            if mc.duration < duracion_total:
                mc = concatenate_audioclips([mc] * (int(duracion_total / mc.duration) + 1))
            mc = mc.subclip(0, duracion_total).volumex(0.09)
            audio_final = CompositeAudioClip([audio_narracion, mc])
            print(f"🎵 Música: {m} (9%)")
            break
        except Exception:
            continue
    video = video.set_audio(audio_final)

    overlays = [video]
    aviso = crear_overlay_aviso((1920, 1080))
    if aviso:
        overlays.append(ImageClip(aviso, transparent=True).set_start(0).set_duration(6))
    cta = crear_overlay_cta_largo()
    if cta:
        overlays.append(ImageClip(cta, transparent=True).set_start(max(duracion_total - 15, 0)).set_duration(15))
    video = CompositeVideoClip(overlays, size=(1920, 1080))

    print("🎬 Renderizando video largo...")
    video.write_videofile(salida, fps=24, codec="libx264", audio_codec="aac",
                          threads=4, preset="ultrafast", verbose=False, logger=None)
    return salida, duraciones, duracion_total

def montar_video_short(guion, img_ingrediente_path, url_producto, ingrediente, bg_producto_path):
    print("🎬 Renderizando Short con 2 escenas + overlays...")
    voz_principal = random.choice(VOCES_DISPONIBLES)
    print(f"🎤 Voz: {voz_principal['voz']}")

    audio1 = generar_audio_con_reintentos(guion["guion_segmento_1"], "seg1.mp3", voz_principal, max_intentos=3)
    audio2 = generar_audio_con_reintentos(guion["guion_segmento_2"], "seg2.mp3", voz_principal, max_intentos=3)
    if not audio1 or not audio2:
        return None

    clip1, clip2 = AudioFileClip(audio1), AudioFileClip(audio2)
    audio_total = concatenate_audioclips([clip1, clip2])
    dur1 = clip1.duration
    dur2 = clip2.duration
    dur_total = dur1 + dur2

    clips_video = []
    try:
        img = ImageOps.fit(Image.open(img_ingrediente_path).convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS)
        img.save("temp_ingrediente.jpg")
        v1 = ImageClip("temp_ingrediente.jpg").set_duration(dur1)
        v1 = v1.resize(lambda t: 1 + 0.03 * (t / dur1))
        clips_video.append(v1)
        print("✅ Escena 1 cargada")
    except Exception as e:
        print(f"⚠️ Escena 1 falló: {e}")

    try:
        fondo = ImageOps.fit(Image.open(bg_producto_path).convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS)
        rp = requests.get(url_producto, timeout=15, verify=False)
        prod = Image.open(io.BytesIO(rp.content)).convert("RGBA")
        try:
            prod = remove(prod)
        except Exception:
            pass
        th = int(1920 * 0.45)
        ratio = th / prod.height
        nuevo_w = int(prod.width * ratio)
        prod = prod.resize((nuevo_w, th), Image.Resampling.LANCZOS)
        sombra = prod.copy().filter(ImageFilter.GaussianBlur(radius=30))
        x = (1080 - prod.width) // 2
        y = int(1920 * 0.55)
        fondo.paste(sombra, (x - 15, y - 15), sombra)
        fondo.paste(prod, (x, y), prod)
        fondo.save("temp_producto.jpg")
        v2 = ImageClip("temp_producto.jpg").set_duration(dur2)
        v2 = v2.resize(lambda t: 1 + 0.03 * (t / dur2))
        clips_video.append(v2)
        print("✅ Escena 2 cargada")
    except Exception as e:
        print(f"⚠️ Escena 2 falló: {e}")

    if not clips_video:
        return None

    video_final = concatenate_videoclips(clips_video, method="compose")

    musicas = [f for f in os.listdir(".") if f.lower().endswith(".mp3") and not f.startswith("seg") and os.path.getsize(f) > 100]
    musica_aplicada = False
    if musicas:
        for mp in musicas:
            try:
                musica = AudioFileClip(mp)
                if musica.duration < dur_total:
                    musica = concatenate_audioclips([musica] * (int(dur_total / musica.duration) + 1))
                musica = musica.subclip(0, dur_total).volumex(0.15)
                audio_final = CompositeAudioClip([audio_total, musica])
                video_final = video_final.set_audio(audio_final)
                musica_aplicada = True
                print(f"   ✅ Música: {mp}")
                break
            except Exception:
                continue
    if not musica_aplicada:
        video_final = video_final.set_audio(audio_total)

    try:
        capas = [video_final]
        aviso = crear_overlay_aviso((1080, 1920))
        if aviso:
            capas.append(ImageClip(aviso, transparent=True).set_start(0).set_duration(5))
        cta_img = crear_imagen_texto_cta_short("📩 Contáctanos en la descripción")
        cta_img.save("temp_cta.png")
        capas.append(ImageClip("temp_cta.png").set_duration(8).set_start(max(dur_total - 8, 0)).set_pos(("center", 1650)))
        video_final = CompositeVideoClip(capas)
    except Exception as e:
        print(f"⚠️ Overlays fallaron: {e}")

    video_final.write_videofile("short_final.mp4", fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)

    for f in ["seg1.mp3", "seg2.mp3", "temp_ingrediente.jpg", "temp_producto.jpg", "temp_cta.png", "aviso_overlay.png"]:
        if os.path.exists(f):
            os.remove(f)
    return "short_final.mp4"

# ================================================================
# ⏱️ CAPÍTULOS (solo largos)
# ================================================================
def formatear_timestamp(segundos):
    return f"{int(segundos) // 60:02d}:{int(segundos) % 60:02d}"

def generar_capitulos_dinamicos(duraciones):
    nombres = ["Introducción", "El problema", "El ingrediente estrella",
               "Beneficio 1", "Beneficio 2", "Beneficio 3",
               "El producto recomendado", "Cómo conseguirlo"]
    caps, acum = [], 0.0
    for i, dur in enumerate(duraciones):
        caps.append(f"{formatear_timestamp(acum)} {nombres[i] if i < len(nombres) else f'Capítulo {i + 1}'}")
        acum += dur
    return "\n".join(caps)

# ================================================================
# 📤 SUBIDA A YOUTUBE
# ================================================================
def subir_a_youtube(video_path, titulo, tags_str, descripcion, thumb_path=None, ingrediente="", problema="", modo="short"):
    try:
        creds = obtener_credenciales_youtube()
        youtube = build("youtube", "v3", credentials=creds)
    except Exception as e:
        print(f"❌ Error autenticando YouTube: {e}")
        return None

    tags_validados = validar_tags_youtube(tags_str)
    print(f"🏷️ Tags validados ({len(tags_validados.split(','))} tags)")

    body = {
        "snippet": {"title": titulo[:100], "description": descripcion[:5000],
                    "tags": [t.strip() for t in tags_validados.split(",") if t.strip()][:30],
                    "categoryId": "26", "defaultLanguage": "es", "defaultAudioLanguage": "es"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }

    video_id = None
    tags_emergencia_usados = False
    for intento in range(1, 5):
        try:
            print(f"📤 Subiendo {modo} a YouTube (intento {intento}/4)...")
            request = youtube.videos().insert(part="snippet,status", body=body,
                                              media_body=MediaFileUpload(video_path, chunksize=-1, resumable=True))
            response = request.execute()
            video_id = response["id"]
            print(f"✅ {modo.capitalize()} subido: https://youtu.be/{video_id}")
            if tags_emergencia_usados:
                print("   🆘 Se usaron tags de emergencia")
            break
        except Exception as e:
            error_str = str(e)
            if "invalidTags" in error_str or "invalid video keywords" in error_str.lower():
                if not tags_emergencia_usados:
                    print("🆘 Activando tags de emergencia...")
                    tags_em = generar_tags_emergencia(ingrediente)
                    body["snippet"]["tags"] = [t.strip() for t in tags_em.split(",") if t.strip()][:15]
                    tags_emergencia_usados = True
                    time.sleep(5)
                    continue
                raise
            elif any(c in error_str for c in ("502", "503", "504", "Bad Gateway")):
                if intento < 4:
                    espera = 30 * intento
                    print(f"⏳ Esperando {espera}s...")
                    time.sleep(espera)
                else:
                    raise
            else:
                print(f"❌ Error subiendo: {e}")
                raise

    if thumb_path and os.path.exists(thumb_path):
        try:
            youtube.thumbnails().set(videoId=video_id,
                                     media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg")).execute()
            print("✅ Miniatura subida")
        except Exception as e:
            print(f"⚠️ Error miniatura: {e}")

    fijar_comentario_contacto(youtube, video_id, ingrediente, problema, modo)
    return video_id

def construir_descripcion_short(gancho, contexto, ingrediente, problema):
    prob_corto = problema.split(",")[0].strip() if problema else "tu bienestar"
    return f"""🌿 {ingrediente} para {prob_corto} | remedios naturales y herbolaria mexicana

{gancho}

{contexto}

📲 ¿QUIERES SABER MÁS O ADQUIRIR ESTE PRODUCTO?
💬 WhatsApp: {WHATSAPP_NUMBER}
📞 Teléfono: {TELEFONO_NUMBER}
🤖 Asistente Inteligente: {TELEGRAM_BOT}
🔑 CONTRASEÑA DEL BOT: {TELEGRAM_PASSWORD}

🎯 Útil para: {problema or prob_corto}

🌿 INGREDIENTE ESTRELLA: {ingrediente}

⚕️ AVISO: Este video es contenido educativo basado en la tradición herbolaria mexicana. No sustituye la consulta médica profesional.

🔍 En este Short aprenderás:
• {ingrediente} en la herbolaria mexicana y sus beneficios tradicionales
• Propiedades y usos del {ingrediente} como remedio natural
• El producto recomendado con {ingrediente} y dónde conseguirlo

#remediosnaturales #remedioscaseros #saludnatural #medicinanatural #herbolaria #hierbasmedicinales #{ingrediente.replace(' ', '')} #shorts{DISCLOSURE_TEXT if ACTIVAR_DISCLOSURE_IA else ''}"""

def construir_descripcion_largo(gancho, contexto, ingrediente, problema, capitulos):
    prob_corto = problema.split(",")[0].strip() if problema else "bienestar"
    return f"""🌿 {ingrediente} para {prob_corto} | remedios naturales y herbolaria mexicana

{gancho}

{contexto}

📲 ¿QUIERES SABER MÁS O ADQUIRIR ESTE PRODUCTO?
💬 WhatsApp: {WHATSAPP_NUMBER}
📞 Teléfono: {TELEFONO_NUMBER}
🤖 Asistente Inteligente: {TELEGRAM_BOT}
🔑 CONTRASEÑA DEL BOT: {TELEGRAM_PASSWORD}

🎯 Útil para: {problema or prob_corto}

🌿 INGREDIENTE ESTRELLA: {ingrediente}

⏱️ CAPÍTULOS:
{capitulos}

⚕️ AVISO: Este video es contenido educativo basado en la tradición herbolaria mexicana. No sustituye la consulta médica profesional.

🔍 EN ESTE VIDEO:
• {ingrediente}: origen y uso tradicional en México
• Cómo apoya {ingrediente} en {prob_corto}
• 3 beneficios según la herbolaria
• El producto con {ingrediente} y cómo usarlo

🔎 Búsquedas relacionadas: {ingrediente} beneficios, {ingrediente} propiedades, remedios para {prob_corto}, hierbas medicinales mexicanas, medicina natural, plantas medicinales

#remediosnaturales #remedioscaseros #saludnatural #medicinanatural #herbolaria #hierbasmedicinales #{ingrediente.replace(' ', '')}{DISCLOSURE_TEXT if ACTIVAR_DISCLOSURE_IA else ''}"""

# ================================================================
# 📝 PENDIENTES (shorts que enlazan a largos)
# ================================================================
def registrar_en_pendientes(short_id, short_titulo, largo_relacionado, ingrediente):
    fecha = datetime.now(pytz.timezone("America/Mexico_City")).strftime("%Y-%m-%d %H:%M")
    if largo_relacionado:
        linea = (f"| {fecha} | [{short_titulo[:50]}](https://youtu.be/{short_id}) "
                 f"| {ingrediente} "
                 f"| ✅ [{largo_relacionado['titulo'][:40]}](https://youtu.be/{largo_relacionado['video_id']}) |\n")
    else:
        linea = (f"| {fecha} | [{short_titulo[:50]}](https://youtu.be/{short_id}) "
                 f"| {ingrediente} | ❌ Sin largo relacionado aún |\n")

    if not os.path.exists(PENDIENTES_FILE):
        with open(PENDIENTES_FILE, "w", encoding="utf-8") as f:
            f.write("# 📋 Pendientes: Shorts con su video largo relacionado\n\n"
                    "Este archivo se actualiza automáticamente.\n\n"
                    "| Fecha | Short | Ingrediente | Largo relacionado |\n"
                    "|---|---|---|---|\n")

    with open(PENDIENTES_FILE, "a", encoding="utf-8") as f:
        f.write(linea)
    print(f"📝 Registrado en pendientes.md")

def buscar_largo_relacionado(ingrediente, problema):
    videos = cargar_videos_largos_recientes()
    if not videos:
        return None
    ing_n = ingrediente.lower()
    for v in videos:
        if ing_n in v.get("ingrediente", "").lower():
            return v
    # Fallback por problema
    prob_tokens = set(re.findall(r'\w+', (problema or "").lower()))
    for v in videos:
        v_prob_tokens = set(re.findall(r'\w+', (v.get("problema", "") or "").lower()))
        if prob_tokens & v_prob_tokens and len(prob_tokens & v_prob_tokens) >= 1:
            return v
    return None

# ================================================================
# 🚀 EJECUTORES: SHORT Y LARGO
# ================================================================
def ejecutar_short():
    print("=" * 70)
    print("🚀 Bot Shorts ÉLITE NIVEL 2 — Títulos POWER + Tags Volumen Real")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    estado = cargar_estado("short")
    if not deberia_publicar_ahora(estado, "short"):
        guardar_estado(estado, "short")
        return False

    if not os.path.exists(EXCEL_FILE):
        print(f"❌ No se encuentra {EXCEL_FILE}")
        return False

    producto, ingrediente_inicial = seleccionar_producto_e_ingrediente("short")
    print(f"📦 Producto: {producto.get('nombre', 'N/A')}")

    contenido = ia_genera_contenido_short(producto)
    ingrediente = contenido["ingrediente_elegido"]

    # Buscar largo relacionado para enlazar en el short
    largo_rel = buscar_largo_relacionado(ingrediente, producto.get('recomendado_para', ''))
    if largo_rel:
        print(f"🔗 Largo relacionado encontrado: {largo_rel['titulo']}")
    else:
        print("ℹ️ Sin largo relacionado aún")

    print(f"\n🎬 Escena 1: imagen del ingrediente...")
    img_ing = buscar_imagen_segmento(contenido.get("query_pexels", f"{ingrediente} natural healthy"),
                                       "img_ingrediente_short.jpg", "short")

    print(f"\n🎬 Escena 2: fondo del producto...")
    bg_prod = buscar_imagen_segmento(f"{ingrediente} natural healthy background",
                                     "bg_producto_short.jpg", "short")

    video_path = montar_video_short(contenido, img_ing, producto["imagen_url"], ingrediente, bg_prod)
    if not video_path:
        print("❌ Error creando Short")
        return False

    descripcion = construir_descripcion_short(
        contenido["gancho_descripcion"], contenido["contexto_descripcion"],
        ingrediente, producto.get('recomendado_para', ''))

    video_id = subir_a_youtube(
        video_path, contenido["titulo"], contenido["tags"], descripcion,
        thumb_path=None, ingrediente=ingrediente,
        problema=producto.get('recomendado_para', ''), modo="short")

    if video_id:
        guardar_ingrediente_usado(ingrediente, producto.get("nombre", ""), "short")
        guardar_titulo(contenido["titulo"], "short")
        registrar_en_pendientes(video_id, contenido["titulo"], largo_rel, ingrediente)
        estado["publicaciones_hoy"] += 1
        estado["ultima_publicacion"] = datetime.now(pytz.timezone("America/Mexico_City")).isoformat()
        guardar_estado(estado, "short")
        print(f"\n🎉 Short publicado: https://youtu.be/{video_id}")

    for f in ["short_final.mp4", "img_ingrediente_short.jpg", "bg_producto_short.jpg"]:
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass
    return True

def ejecutar_largo():
    print("=" * 70)
    print("🎬 Bot VIDEOS LARGOS NIVEL 2 — Anti-patrón + Tags 500 chars + SEO denso")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    estado = cargar_estado("largo")
    if not deberia_publicar_ahora(estado, "largo"):
        guardar_estado(estado, "largo")
        return False

    producto, ingrediente = seleccionar_producto_e_ingrediente("largo")
    tema_viral = max(TEMAS_VIRALES_SALUD, key=lambda x: x.get("ctr_potencial", 0) * random.uniform(0.8, 1.2))
    problema = producto.get('recomendado_para', '')
    print(f"📦 Producto: {producto['nombre']} | 🌱 Ingrediente: {ingrediente}")

    guion = ia_genera_guion_largo(producto, ingrediente, tema_viral)
    ing_hablado = guion.get("ingrediente_real", ingrediente)
    voz = validar_voz()

    orden = ["hook", "problema", "ingrediente", "beneficio_1", "beneficio_2", "beneficio_3", "producto", "cta"]
    segmentos_img = []

    fondo_producto = buscar_imagen_segmento(
        guion["segmentos"]["producto"].get("query_pexels", f"{ing_hablado} natural"),
        "bg_producto.jpg", "largo")

    for i, clave in enumerate(orden):
        seg = guion["segmentos"][clave]
        print(f"\n🎬 Segmento {i + 1}/8: {clave}")
        img_path = f"img_largo_{i}.jpg"

        if clave in ("producto", "cta"):
            if not componer_producto_horizontal(producto["imagen_url"], fondo_producto, img_path):
                if os.path.exists(fondo_producto):
                    with Image.open(fondo_producto) as im:
                        ImageOps.fit(im.convert("RGB"), (1920, 1080), Image.Resampling.LANCZOS).save(img_path, "JPEG", quality=90)
                else:
                    buscar_imagen_segmento(seg.get("query_pexels", f"{ing_hablado} plant natural"), img_path, "largo")
        else:
            buscar_imagen_segmento(seg.get("query_pexels", f"{ing_hablado} plant natural"), img_path, "largo")

        img_path = potenciar_imagen(img_path)
        tp = seg.get("texto_pantalla", "")
        if tp:
            img_path = quemar_texto_pantalla(img_path, tp, img_path, estilo="center" if clave == "hook" else "lower")

        audio_path = f"audio_largo_{i}.mp3"
        audio = generar_audio_con_reintentos(seg["texto"], audio_path, voz, max_intentos=3)
        if not audio:
            print(f"❌ Falló audio del segmento {clave}")
            sys.exit(1)
        segmentos_img.append({"img_path": img_path, "audio_path": audio_path})

    video_path, duraciones, duracion_total = montar_video_largo(segmentos_img)
    capitulos = generar_capitulos_dinamicos(duraciones)
    print(f"\n⏱️ Capítulos:\n{capitulos}")
    print(f"⏱️ Duración total: {formatear_timestamp(duracion_total)}")

    base_thumb = buscar_fondo_flux_thumb(f"{ing_hablado} plant natural vivid macro")
    if not base_thumb:
        url_bg = buscar_imagen_pexels(f"{ing_hablado} plant natural", orientacion="landscape")
        base_thumb = descargar_imagen(url_bg, "bg_pexels.jpg", (1920, 1080)) if url_bg else "img_largo_2.jpg"
    thumb = crear_miniatura_larga(base_thumb, producto["imagen_url"], ing_hablado, problema, guion["titulo"])

    descripcion = construir_descripcion_largo(
        guion["gancho_descripcion"], guion["contexto_descripcion"],
        ing_hablado, problema, capitulos)

    video_id = subir_a_youtube(
        video_path, guion["titulo"], guion["tags"], descripcion,
        thumb_path=thumb, ingrediente=ing_hablado, problema=problema, modo="largo")

    if video_id:
        guardar_ingrediente_usado(ingrediente, producto["nombre"], "largo")
        guardar_titulo(guion["titulo"], "largo")
        guardar_video_largo_reciente(video_id, guion["titulo"], ing_hablado, problema)
        estado["publicaciones_hoy"] = estado.get("publicaciones_hoy", 0) + 1
        estado["ultima_publicacion"] = datetime.now(pytz.timezone("America/Mexico_City")).isoformat()
        guardar_estado(estado, "largo")
        print(f"\n🎉 VIDEO LARGO PUBLICADO: https://youtu.be/{video_id}")

    for f in os.listdir("."):
        if f.startswith(("img_largo_", "audio_largo_")) or f in ("cta_overlay.png", "aviso_overlay.png",
                                                                   "largo_final.mp4", "thumb_largo.jpg",
                                                                   "bg_ia.jpg", "bg_pexels.jpg", "bg_producto.jpg"):
            try:
                os.remove(f)
            except Exception:
                pass
    return True

# ================================================================
# 🚀 MAIN - ROUTER DE MODO
# ================================================================
def detectar_modo():
    """Si BOT_MODE=auto, decide por la hora actual (UTC)."""
    modo_env = os.getenv("BOT_MODE", "auto").lower()
    if modo_env in ("short", "shorts"):
        return "short"
    if modo_env in ("largo", "largos", "long"):
        return "largo"
    # Auto-detección por hora UTC
    hora_utc = datetime.now(pytz.utc).hour
    # 18:00 UTC = 12:00 CDMX (shorts) | 01:00 UTC = 19:00 CDMX (largos)
    if hora_utc == 18:
        return "short"
    elif hora_utc == 1:
        return "largo"
    else:
        # Fallback: usar el que tenga más tiempo sin publicar
        estado_short = cargar_estado("short")
        estado_largo = cargar_estado("largo")
        ultima_short = estado_short.get("ultima_publicacion")
        ultima_largo = estado_largo.get("ultima_publicacion")
        if not ultima_short:
            return "short"
        if not ultima_largo:
            return "largo"
        diff_short = (datetime.now(pytz.timezone("America/Mexico_City")) - datetime.fromisoformat(ultima_short)).total_seconds()
        diff_largo = (datetime.now(pytz.timezone("America/Mexico_City")) - datetime.fromisoformat(ultima_largo)).total_seconds()
        return "largo" if diff_largo > diff_short else "short"

def main():
    modo = detectar_modo()
    print(f"🤖 Bot Herbolaria Unificado — Modo detectado: {modo.upper()}")

    if modo == "short":
        exito = ejecutar_short()
    else:
        exito = ejecutar_largo()

    if not exito:
        print("⚠️ No se publicó (límite/intervalo/ventana horaria)")
        sys.exit(0)

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print(f"❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
