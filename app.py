import streamlit as st
import subprocess
import json
import os
import sys

import streamlit.components.v1 as components
from mapa import generar_mapa

st.set_page_config(
    page_title="Zonify",
    page_icon="📍",
    layout="wide"
)

st.markdown("""
<style>

.stApp{
    background: linear-gradient(180deg,#071021 0%,#0B1020 100%);
}

/* HERO */

.hero{
    padding:48px 0 8px 0;
}

.hero-title{
    font-size:64px;
    font-weight:800;
    color:white;
    margin-bottom:8px;
    letter-spacing:-1px;
}

.hero-sub{
    font-size:20px;
    color:#AAB7CF;
    margin-bottom:8px;
}

/* SECTION LABEL */

.section-label{
    font-size:13px;
    font-weight:700;
    color:#7C8BAE;
    text-transform:uppercase;
    letter-spacing:1.5px;
    margin:36px 0 14px 0;
}

.section-label:first-of-type{
    margin-top:0;
}

/* DIVIDER */

.divider{
    height:1px;
    background:rgba(255,255,255,0.06);
    margin:40px 0;
    border:none;
}

/* KPI */

.kpi{
    background:rgba(255,255,255,0.04);
    border:1px solid rgba(255,255,255,0.08);
    border-radius:18px;
    padding:24px 20px;
    text-align:center;
}

.kpi-number{
    font-size:32px;
    font-weight:800;
    color:#4F8CFF;
    margin-bottom:4px;
}

.kpi-label{
    color:#AAB7CF;
    font-size:13px;
    letter-spacing:0.3px;
}

/* SCORE */

.score-card{
    background:linear-gradient(
        135deg,
        #14213D,
        #1D3557
    );
    padding:44px 40px;
    border-radius:24px;
    border:1px solid rgba(255,255,255,.08);
}

.score-number{
    font-size:96px;
    font-weight:900;
    color:#5B8CFF;
    line-height:1;
    margin-bottom:12px;
}

.score-label{
    font-size:24px;
    color:white;
    font-weight:700;
    letter-spacing:0.2px;
}

/* SIGNALS */

.signal{
    background:#182640;
    border-left:5px solid #4F8CFF;
    padding:18px 20px;
    border-radius:12px;
    margin-bottom:14px;
    color:white;
    font-size:16px;
    line-height:1.5;
}

/* EXPLANATION */

.explanation{
    color:white;
    font-size:17px;
    line-height:1.85;
}

h1,h2,h3,p,label{
    color:white !important;
}

/* ACCENT GLOW en el hero */
.hero-title{
    background: linear-gradient(90deg, #ffffff 0%, #8FB4FF 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* KPI hover sutil */
.kpi{
    transition: transform 0.15s ease, border-color 0.15s ease;
}
.kpi:hover{
    transform: translateY(-2px);
    border-color: rgba(79,140,255,0.4);
}

/* SCORE CARD con glow */
.score-card{
    box-shadow: 0 0 40px rgba(91,140,255,0.15);
}

/* BOTÓN principal más vistoso */
div.stButton > button{
    background: linear-gradient(90deg, #4F8CFF, #6D5BFF) !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 16px !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 14px !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
div.stButton > button:hover{
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(79,140,255,0.35) !important;
}

/* SIGNAL cards con hover */
.signal{
    transition: border-color 0.15s ease;
}
.signal:hover{
    border-left-color: #8FB4FF;
}

/* streamlit container border override (form, map, explanation cards) */
div[data-testid="stVerticalBlockBorderWrapper"]{
    border-radius:20px !important;
    border-color: rgba(255,255,255,.08) !important;
}

</style>
""", unsafe_allow_html=True)

# HERO

st.markdown("""
<div class="hero">
    <div class="hero-title">📍 Zonify</div>
    <div class="hero-sub">
        Tomá decisiones de ubicación con datos, no con intuición.
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# KPIS

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">4</div>
        <div class="kpi-label">Fuentes de datos integradas</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">3</div>
        <div class="kpi-label">Variables del score</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">IA</div>
        <div class="kpi-label">Explicación automática</div>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">100%</div>
        <div class="kpi-label">Datos públicos verificables</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown('<div class="section-label">Analizar ubicación</div>', unsafe_allow_html=True)

# FORM

with st.container(border=True):
    direccion = st.text_input(
        "Dirección",
        placeholder="Ej: San Martín 800, Rosario"
    )

    rubro = st.selectbox(
        "Rubro",
        [
            "farmacia",
            "kiosco",
            "cafeteria",
            "restaurante",
            "peluqueria",
            "ropa",
            "panaderia",
            "gimnasio"
        ]
    )

    analizar = st.button(
        "🚀 Analizar ubicación",
        use_container_width=True
    )

# ANALISIS

if analizar:

    with st.spinner("Analizando mercado..."):

        comando = [
            sys.executable,
            "main.py",
            "--direccion",
            direccion,
            "--rubro",
            rubro
        ]

        resultado_subprocess = subprocess.run(comando)

    if resultado_subprocess.returncode != 0:
        st.error("❌ El análisis falló. Revisá la terminal para más detalles.")

    elif os.path.exists("resultado.json"):

        with open(
            "resultado.json",
            "r",
            encoding="utf-8"
        ) as f:
            data = json.load(f)

        st.markdown('<div class="section-label">Mapa de competencia</div>', unsafe_allow_html=True)

        with st.container(border=True):
            html_mapa = generar_mapa(data)

            components.html(
                 html_mapa,
                height=650,
                scrolling=False
            )

        score = data.get("score", 0)

        if score >= 70:
            color_score = "#4ADE80"  # verde
            texto_nivel = "Alta viabilidad"
        elif score >= 45:
            color_score = "#FBBF24"  # ámbar
            texto_nivel = "Viabilidad moderada"
        else:
            color_score = "#F87171"  # rojo
            texto_nivel = "Riesgo alto"

        st.markdown('<div class="section-label">Resultado</div>', unsafe_allow_html=True)

        st.markdown(
            f"""
            <div class="score-card">
                <div class="score-number" style="color:{color_score};">{score:.1f}</div>
                <div class="score-label">
                    Score de Conveniencia — {texto_nivel}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown('<div class="section-label">🎯 Señales detectadas</div>', unsafe_allow_html=True)

        senales = data.get("senales", [])

        if senales:

            for s in senales:
                st.markdown(
                    f"""
                    <div class="signal">
                        {s}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        else:

            st.markdown(
                """
                <div class="signal">
                    📈 Análisis completado correctamente
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown('<div class="section-label">🤖 Explicación IA</div>', unsafe_allow_html=True)

        explicacion = data.get(
            "explicacion",
            ""
        )

        with st.container(border=True):
            st.markdown(
                f'<div class="explanation">{explicacion}</div>',
                unsafe_allow_html=True
            )