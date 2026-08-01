import base64

import streamlit as st
from dotenv import load_dotenv

from assistant import (
    procesar_mensaje_preparacion,
    responder_sobre_analisis,
)
from config import RUBROS
from gemini_client import gemini_configurado
from main import correr_pipeline
from mapa import generar_mapa


load_dotenv()

st.set_page_config(
    page_title="ZonaClara",
    page_icon="ZC",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --zc-bg: #07101f;
        --zc-surface: #101b2e;
        --zc-surface-raised: #16243b;
        --zc-border: rgba(183, 205, 238, 0.16);
        --zc-text: #f5f8ff;
        --zc-muted: #aebdd3;
        --zc-accent: #6ea3ff;
    }

    .stApp {
        background: var(--zc-bg);
        color: var(--zc-text);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        background: #0b1526;
        border-right: 1px solid var(--zc-border);
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1180px;
        padding-top: 2.5rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3, p, label {
        color: var(--zc-text);
    }

    h1, h2, h3 {
        text-wrap: balance;
        letter-spacing: -0.025em;
    }

    p {
        line-height: 1.65;
    }

    .zc-brand {
        font-size: 1.05rem;
        font-weight: 750;
        letter-spacing: -0.02em;
        color: var(--zc-text);
        margin-bottom: 0.25rem;
    }

    .zc-kicker {
        color: var(--zc-accent);
        font-size: 0.875rem;
        font-weight: 650;
        margin-bottom: 0.65rem;
    }

    .zc-lead {
        color: var(--zc-muted);
        font-size: 1.05rem;
        line-height: 1.65;
        max-width: 62ch;
    }

    .zc-access {
        margin: 9vh auto 1.75rem auto;
        max-width: 680px;
    }

    .zc-access h1 {
        font-size: 3.15rem;
        line-height: 1.05;
        margin-bottom: 1rem;
    }

    .zc-scope {
        background: #0e1d34;
        border: 1px solid var(--zc-border);
        border-radius: 0.85rem;
        color: #cbd8eb;
        margin: 1.5rem 0 2rem 0;
        padding: 0.9rem 1rem;
    }

    .zc-section-label {
        color: var(--zc-muted);
        font-size: 0.875rem;
        margin-bottom: 0.25rem;
    }

    div[data-testid="stForm"],
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--zc-surface);
        border-color: var(--zc-border);
        border-radius: 1rem;
    }

    div[data-testid="stTextInput"] input,
    div[data-testid="stSelectbox"] > div > div,
    div[data-testid="stNumberInput"] input {
        background: #0b1628;
        border-color: var(--zc-border);
        color: var(--zc-text);
    }

    div[data-testid="stMetric"] {
        background: var(--zc-surface);
        border: 1px solid var(--zc-border);
        border-radius: 0.85rem;
        padding: 1rem;
    }

    div[data-testid="stMetricValue"] {
        font-variant-numeric: tabular-nums;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        min-height: 2.75rem;
        border-radius: 0.7rem;
        font-weight: 650;
    }

    .stButton > button:focus-visible,
    .stFormSubmitButton > button:focus-visible {
        outline: 2px solid var(--zc-accent);
        outline-offset: 2px;
    }

    @media (max-width: 720px) {
        [data-testid="stMainBlockContainer"] {
            padding-top: 1.25rem;
        }

        .zc-access {
            margin-top: 3vh;
        }

        .zc-access h1 {
            font-size: 2.35rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def iniciar_estado():
    valores_iniciales = {
        "autenticado": False,
        "usuario_demo": "",
        "solicitud_pendiente": None,
        "resultado_analisis": None,
        "error_analisis": None,
        "borrador_analisis": {},
        "mensajes_preparacion": [
            {
                "role": "assistant",
                "content": (
                    "Te ayudo a preparar el analisis. Para empezar, decime la "
                    "direccion completa dentro de Rosario."
                ),
            }
        ],
        "mensajes_resultado": [
            {
                "role": "assistant",
                "content": (
                    "El analisis esta listo. Podes preguntarme que significa una "
                    "senal, como se compone el indice o que limites tienen las fuentes."
                ),
            }
        ],
    }
    for clave, valor in valores_iniciales.items():
        if clave not in st.session_state:
            st.session_state[clave] = valor


def cerrar_sesion():
    for clave in list(st.session_state.keys()):
        del st.session_state[clave]
    st.rerun()


def mostrar_acceso():
    st.markdown(
        """
        <div class="zc-access">
            <div class="zc-kicker">Acceso de demostracion</div>
            <h1>Entende una ubicacion antes de recorrerla.</h1>
            <p class="zc-lead">
                ZonaClara combina competencia mapeada, actividad digital y
                densidad residencial para ayudarte a decidir que ubicaciones
                merecen una investigacion mas profunda.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    izquierda, centro, derecha = st.columns([1, 1.35, 1])
    with centro:
        with st.form("acceso_demo"):
            correo = st.text_input(
                "Correo",
                placeholder="nombre@empresa.com",
                help="Se usa solo para identificar esta sesion de demostracion.",
            )
            acceder = st.form_submit_button(
                "Ingresar al dashboard",
                type="primary",
                use_container_width=True,
            )

        if acceder:
            correo = correo.strip()
            if not correo or "@" not in correo:
                st.error("Ingresa un correo con formato nombre@empresa.com.")
            else:
                st.session_state.autenticado = True
                st.session_state.usuario_demo = correo
                st.rerun()

        st.caption(
            "Este acceso no crea una cuenta ni protege datos. La autenticacion "
            "real se incorporara en una etapa posterior."
        )


def mostrar_navegacion():
    with st.sidebar:
        st.markdown('<div class="zc-brand">ZonaClara</div>', unsafe_allow_html=True)
        st.caption("Analisis de ubicacion comercial")
        st.divider()
        st.markdown("**Dashboard**")
        st.caption("Nuevo analisis")

        if st.session_state.resultado_analisis is not None:
            if st.button("Comenzar otro analisis", use_container_width=True):
                st.session_state.solicitud_pendiente = None
                st.session_state.resultado_analisis = None
                st.session_state.error_analisis = None
                st.session_state.borrador_analisis = {}
                st.session_state.mensajes_preparacion = [
                    {
                        "role": "assistant",
                        "content": (
                            "Preparemos otro analisis. Decime la direccion completa "
                            "dentro de Rosario."
                        ),
                    }
                ]
                st.session_state.mensajes_resultado = [
                    {
                        "role": "assistant",
                        "content": (
                            "El analisis esta listo. Preguntame por sus senales, "
                            "fuentes o limites."
                        ),
                    }
                ]
                st.rerun()

        st.divider()
        st.caption(st.session_state.usuario_demo)
        if st.button("Salir de la demo", use_container_width=True):
            cerrar_sesion()


def _es_confirmacion(mensaje):
    normalizado = mensaje.lower().strip().rstrip(".!?")
    return normalizado in {
        "confirmar",
        "confirmar y comenzar",
        "comenzar",
        "analizar",
    }


def ejecutar_desde_chat():
    solicitud = st.session_state.solicitud_pendiente
    if solicitud is None:
        return
    st.session_state.error_analisis = None
    try:
        with st.spinner(
            "Consultando fuentes y calculando senales. Esto puede tardar hasta un minuto..."
        ):
            resultado = correr_pipeline(
                solicitud["direccion"],
                solicitud["rubro"],
                solicitud["radio_metros"],
                solicitud.get("lat"),
                solicitud.get("lon"),
            )
        st.session_state.resultado_analisis = resultado
    except Exception as error:
        st.session_state.error_analisis = str(error)
        st.session_state.mensajes_preparacion.append(
            {
                "role": "assistant",
                "content": (
                    "No pude completar el analisis. Revisa el detalle debajo y "
                    "podes volver a escribir 'Confirmar y comenzar' para reintentar."
                ),
            }
        )


def procesar_entrada_preparacion(entrada):
    entrada = entrada.strip()[:600]
    if not entrada:
        return
    st.session_state.mensajes_preparacion.append(
        {"role": "user", "content": entrada}
    )

    if st.session_state.solicitud_pendiente and _es_confirmacion(entrada):
        ejecutar_desde_chat()
        st.rerun()

    try:
        with st.spinner("Validando los datos de la consulta..."):
            turno = procesar_mensaje_preparacion(
                entrada,
                st.session_state.borrador_analisis,
                st.session_state.mensajes_preparacion,
            )
        st.session_state.borrador_analisis = turno["borrador"]
        st.session_state.mensajes_preparacion.append(
            {"role": "assistant", "content": turno["respuesta"]}
        )
        if turno["listo_para_confirmar"]:
            st.session_state.solicitud_pendiente = dict(turno["borrador"])
        else:
            st.session_state.solicitud_pendiente = None
    except Exception as error:
        st.session_state.mensajes_preparacion.append(
            {
                "role": "assistant",
                "content": (
                    "No pude interpretar ese mensaje. Proba con una calle y altura "
                    "o elegi una de las opciones sugeridas."
                ),
            }
        )
        st.session_state.error_analisis = f"Asistente: {error}"
    st.rerun()


def opciones_rapidas():
    borrador = st.session_state.borrador_analisis
    if not borrador.get("direccion"):
        return [
            "San Martin 800",
            "Cordoba 1500",
            "Pellegrini 1200",
        ]
    if not borrador.get("rubro"):
        return [rubro.capitalize() for rubro in RUBROS]
    if not borrador.get("radio_metros"):
        return ["300 metros", "500 metros", "800 metros", "1000 metros"]
    if st.session_state.solicitud_pendiente:
        return ["Confirmar y comenzar"]
    return []


def mostrar_asistente_preparacion():
    st.markdown("## Asistente de preparacion")
    st.write(
        "Conta que ubicacion queres evaluar. Validaremos la direccion antes de "
        "consultar las fuentes."
    )

    if not gemini_configurado():
        st.warning("El asistente espera GEMINI_API_KEY para interpretar mensajes.")

    with st.container(border=True):
        for mensaje in st.session_state.mensajes_preparacion:
            with st.chat_message(mensaje["role"]):
                st.write(mensaje["content"])

        opciones = opciones_rapidas()
        opcion_elegida = None
        if opciones:
            st.caption("Respuestas rapidas")
            columnas = st.columns(min(len(opciones), 4))
            for indice, opcion in enumerate(opciones):
                with columnas[indice % len(columnas)]:
                    if st.button(
                        opcion,
                        key=f"rapida-{len(st.session_state.mensajes_preparacion)}-{indice}",
                        use_container_width=True,
                        type="primary" if opcion == "Confirmar y comenzar" else "secondary",
                    ):
                        opcion_elegida = opcion

        entrada = st.chat_input(
            "Escribi un mensaje y presiona Enter",
            disabled=not gemini_configurado(),
            key="chat_preparacion",
        )

    if opcion_elegida:
        procesar_entrada_preparacion(opcion_elegida)
    if entrada:
        procesar_entrada_preparacion(entrada)

    if st.session_state.error_analisis:
        st.error(st.session_state.error_analisis)


def mostrar_fuentes(resultado):
    negocios = resultado.get("negocios", [])
    negocios_con_nombre = [
        negocio
        for negocio in negocios
        if negocio.get("nombre") and negocio.get("nombre") != "Sin nombre"
    ]
    negocios_con_rating = [
        negocio for negocio in negocios_con_nombre if negocio.get("rating") is not None
    ]
    detalle = resultado.get("detalle_score", {})

    st.markdown("### Cobertura del analisis")
    overpass, places, densidad = st.columns(3)
    with overpass:
        estado_osm = "Cache de respaldo" if resultado.get("uso_cache") else "Consulta actual"
        st.metric("OpenStreetMap", estado_osm)
        st.caption(f"{len(negocios)} comercios encontrados")
    with places:
        st.metric(
            "Google Places",
            f"{len(negocios_con_rating)}/{len(negocios_con_nombre)} matches",
        )
        st.caption("Ratings disponibles sobre comercios con nombre")
    with densidad:
        if detalle.get("usa_dato_indec"):
            st.metric(
                "Densidad residencial",
                f"{detalle.get('densidad_zona_hab_ha', 0):.1f} hab/ha",
            )
            st.caption("Dataset censal local")
        else:
            st.metric("Densidad residencial", "Sin cobertura")
            st.caption("El indice redistribuyo este componente")

    if resultado.get("uso_cache"):
        st.warning(
            "OpenStreetMap no respondio y se uso un cache de demostracion. "
            "Verifica que corresponda a esta consulta antes de tomar el resultado como referencia."
        )


def mostrar_resultado(resultado):
    st.markdown('<div class="zc-section-label">Analisis completado</div>', unsafe_allow_html=True)
    st.title(resultado["direccion"])
    st.write(
        f"{resultado['rubro'].capitalize()} · Radio de {resultado['radio_metros']} metros"
    )

    mapa_codificado = base64.b64encode(
        generar_mapa(resultado).encode("utf-8")
    ).decode("ascii")
    st.iframe(
        f"data:text/html;base64,{mapa_codificado}",
        height=590,
    )
    mostrar_fuentes(resultado)

    st.divider()
    contenido, indice = st.columns([2, 1])
    with contenido:
        st.markdown("### Senales detectadas")
        senales = resultado.get("senales", [])
        if senales:
            for senal in senales:
                st.write(f"- {senal}")
        else:
            st.info("No se detectaron senales destacadas con los umbrales actuales.")

        st.markdown("### Explicacion")
        st.write(resultado.get("explicacion") or "No hay una explicacion disponible.")

    with indice:
        st.metric("Indice heuristico", f"{resultado.get('score', 0):.1f}/100")
        st.caption(
            "Resume competencia, actividad digital y densidad residencial. "
            "No representa rentabilidad ni probabilidad de exito."
        )

        with st.expander("Ver desglose"):
            detalle = resultado.get("detalle_score", {})
            st.write(f"Competidores: {detalle.get('cantidad_negocios', 0)}")
            st.write(f"Resenas observadas: {detalle.get('total_reviews', 0)}")
            st.write(f"Rating promedio: {detalle.get('rating_promedio', 0)}")
            st.write(
                "Densidad incluida: "
                + ("Si" if detalle.get("usa_dato_indec") else "No")
            )

    st.info(
        "Usa este analisis para priorizar relevamientos adicionales. "
        "No reemplaza una visita a la zona ni una evaluacion financiera."
    )

    mostrar_asistente_resultado(resultado)


def mostrar_asistente_resultado(resultado):
    st.divider()
    st.markdown("### Preguntale al asistente")
    st.caption(
        "Responde sobre este analisis. No recalcula el indice ni recomienda invertir."
    )

    for mensaje in st.session_state.mensajes_resultado:
        with st.chat_message(mensaje["role"]):
            st.write(mensaje["content"])
            if mensaje.get("evidencia"):
                st.caption("Evidencia: " + ", ".join(mensaje["evidencia"]))
            if mensaje.get("limitacion"):
                st.caption("Limite: " + mensaje["limitacion"])

    if not gemini_configurado():
        st.warning(
            "Configura GEMINI_API_KEY para hacer preguntas sobre el resultado. "
            "El dashboard y sus datos siguen disponibles."
        )
        return

    pregunta = st.chat_input(
        "Pregunta por el indice, las senales o las fuentes",
        key="chat_resultado",
    )
    if pregunta:
        pregunta = pregunta.strip()[:600]
        st.session_state.mensajes_resultado.append(
            {"role": "user", "content": pregunta}
        )
        try:
            with st.spinner("Revisando la evidencia del analisis..."):
                respuesta = responder_sobre_analisis(
                    pregunta,
                    resultado,
                    st.session_state.mensajes_resultado,
                )
            st.session_state.mensajes_resultado.append(
                {
                    "role": "assistant",
                    "content": respuesta["respuesta"],
                    "evidencia": respuesta.get("evidencia", []),
                    "limitacion": respuesta.get("limitacion"),
                }
            )
        except Exception:
            st.session_state.mensajes_resultado.append(
                {
                    "role": "assistant",
                    "content": (
                        "No pude responder en este momento. El dashboard conserva "
                        "la evidencia para que puedas revisarla directamente."
                    ),
                }
            )
        st.rerun()


def mostrar_dashboard():
    mostrar_navegacion()

    if st.session_state.resultado_analisis is not None:
        mostrar_resultado(st.session_state.resultado_analisis)
        return

    st.markdown('<div class="zc-kicker">Nuevo analisis</div>', unsafe_allow_html=True)
    st.title("Evalua una ubicacion comercial")
    st.markdown(
        """
        <p class="zc-lead">
            Prepara la consulta, confirma sus parametros y revisa las senales
            que respaldan el resultado.
        </p>
        <div class="zc-scope">
            Cobertura actual: direcciones dentro de Rosario y zonas alcanzadas
            por el dataset censal disponible.
        </div>
        """,
        unsafe_allow_html=True,
    )

    mostrar_asistente_preparacion()


iniciar_estado()

if st.session_state.autenticado:
    mostrar_dashboard()
else:
    mostrar_acceso()
