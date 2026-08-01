import streamlit as st
import subprocess
import json
import os

import streamlit.components.v1 as components
from mapa import generar_mapa

st.set_page_config(
    page_title="ZonaClara",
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
    padding:40px 0 25px 0;
}

.hero-title{
    font-size:64px;
    font-weight:800;
    color:white;
    margin-bottom:10px;
}

.hero-sub{
    font-size:22px;
    color:#AAB7CF;
    margin-bottom:40px;
}

/* KPI */

.kpi{
    background:rgba(255,255,255,0.04);
    border:1px solid rgba(255,255,255,0.08);
    border-radius:18px;
    padding:20px;
    text-align:center;
}

.kpi-number{
    font-size:32px;
    font-weight:800;
    color:#4F8CFF;
}

.kpi-label{
    color:#AAB7CF;
    font-size:14px;
}

/* FORM */

.form-card{
    background:#121A2B;
    padding:25px;
    border-radius:24px;
    border:1px solid rgba(255,255,255,.08);
}

/* SCORE */

.score-card{
    background:linear-gradient(
        135deg,
        #14213D,
        #1D3557
    );
    padding:40px;
    border-radius:24px;
    border:1px solid rgba(255,255,255,.08);
}

.score-number{
    font-size:100px;
    font-weight:900;
    color:#5B8CFF;
    line-height:1;
}

.score-label{
    font-size:28px;
    color:white;
    font-weight:700;
}

/* SIGNALS */

.signal{
    background:#182640;
    border-left:5px solid #4F8CFF;
    padding:16px;
    border-radius:12px;
    margin-bottom:12px;
    color:white;
}

/* EXPLANATION */

.explanation{
    background:#15233D;
    padding:25px;
    border-radius:18px;
    border:1px solid rgba(255,255,255,.08);
    color:white;
    font-size:18px;
    line-height:1.8;
}

h1,h2,h3,p,label{
    color:white !important;
}

</style>
""", unsafe_allow_html=True)

# HERO

st.markdown("""
<div class="hero">
    <div class="hero-title">📍 ZonaClara</div>
    <div class="hero-sub">
        Tomá decisiones de ubicación con datos, no con intuición.
    </div>
</div>
""", unsafe_allow_html=True)

# KPIS

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">500+</div>
        <div class="kpi-label">Ubicaciones analizadas</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="kpi">
        <div class="kpi-number">4</div>
        <div class="kpi-label">Variables evaluadas</div>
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
        <div class="kpi-number">24h</div>
        <div class="kpi-label">Decisiones más rápidas</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")
st.write("")

# FORM

st.markdown('<div class="form-card">', unsafe_allow_html=True)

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

st.markdown('</div>', unsafe_allow_html=True)

# ANALISIS

if analizar:

    with st.spinner("Analizando mercado..."):

        comando = [
            "python3",
            "main.py",
            "--direccion",
            direccion,
            "--rubro",
            rubro
        ]

        subprocess.run(comando)

    if os.path.exists("resultado.json"):

        with open(
            "resultado.json",
            "r",
            encoding="utf-8"
        ) as f:
            data = json.load(f)

        html_mapa = generar_mapa(data)

        components.html(
             html_mapa,
            height=650,
            scrolling=False
    )
        score = data.get("score", 0)

        st.write("")
        st.write("")

        st.markdown(
            f"""
            <div class="score-card">
                <div class="score-number">{score:.1f}</div>
                <div class="score-label">
                    Score de Conveniencia
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write("")
        st.write("")

        st.markdown("## 🎯 Señales detectadas")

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

        st.write("")
        st.write("")

        st.markdown("## 🤖 Explicación IA")

        explicacion = data.get(
            "explicacion",
            ""
        )

        st.markdown(
            f"""
            <div class="explanation">
                {explicacion}
            </div>
            """,
            unsafe_allow_html=True
        )