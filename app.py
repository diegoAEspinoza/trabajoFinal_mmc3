import streamlit as st
import os
import utils
import config

# 1. CONFIGURACIÓN GLOBAL DE LA INTERFAZ WEB
st.set_page_config(
    page_title="Sistema Meteorológico Integrado - UNMSM", 
    layout="wide", 
)

# 2. BARRA LATERAL (SIDEBAR) - CARGA DE DATOS Y FILTROS
with st.sidebar:
    st.header("Configuración de Datos")
    uploaded_file = st.file_uploader("Sube tu archivo WINTEM (.txt)", type=["txt"])
    st.markdown("---")
    
    # Inicializar variables
    cases = []
    niveles_disponibles = []
    
    if uploaded_file is not None:
        # Procesar el archivo subido
        cases, niveles_disponibles = utils.process_uploaded_file(uploaded_file)
        st.sidebar.success("Archivo del usuario cargado con éxito.")
    else:
        st.sidebar.info("Sube un archivo WINTEM para comenzar el análisis.")
    
    # Selector dinámico de nivel de vuelo (solo si hay datos)
    st.header("✈️ Nivel Atmosférico")
    if niveles_disponibles:
        nivel_seleccionado = st.selectbox(
            "Selecciona el Nivel de Vuelo (FL):",
            niveles_disponibles,
            help="Niveles detectados automáticamente en el archivo WINTEM."
        )
    else:
        st.info("Sube un archivo para detectar los niveles de vuelo.")
        nivel_seleccionado = None
        
    st.markdown("---")
    
    # Selector de la herramienta analítica (solo visible si hay datos)
    st.header("Selector de Herramienta")
    if cases:
        opcion_menu = st.selectbox(
            "Selecciona una Herramienta:",
            [
                "Isotermas Hemisféricas", 
                "Mapas Autónomos Regionales",
                
                "Rejilla Vectorial (u, v)", 
                "Tasa de Rotación (Diferencias Finitas)",
                

                "Rejilla de Texto Crudo (D, V, Temp)", 
                "Estadísticas Comparativas Globales"
            ]
        )
    else:
        st.info("Sube un archivo para habilitar las herramientas.")
        opcion_menu = None
    st.markdown("---")

# 3. RENDERIZADO PRINCIPAL
if uploaded_file is None:
    # --- PANTALLA DE INICIO (sin archivo) ---
    st.markdown("<br><br>", unsafe_allow_html=True)  # Espaciado superior
    col_logo, col_texto = st.columns([1, 8])

    with col_logo:
        # Asegúrate de tener el archivo 'logo_unmsm.png' en el directorio raíz
        try:
            st.image("logo_unmsm.png", width=120)
        except:
            st.write("🔹 Logo no encontrado")

    with col_texto:
        st.markdown("""
        <div style="width: fit-content; text-align: center;">
        <h2 style="margin: 0; padding: 0;">Universidad Nacional Mayor de San Marcos</h2>
        <p style="margin: 2px 0 18px 0; padding: 0; font-style: italic; font-size: 1.15em;">
            Universidad del Perú. Decana de América
        </p>
        
        <h3 style="margin: 0; padding: 0;">Facultad de Ciencias Matemáticas</h3>
        <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal">
            Escuela Profesional de Computación Científica
        </h4>
        <h3 style="margin: 0; padding: 0;">Modelos Matemáticos de la Ciencia 3</h3>
        <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal;">
            TRABAJO FINAL - GRUPO 4
        </h4>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        **INTEGRANTES**
        * Espinoza Huamán, Diego Alexhander
        * Flores Mucha, Jesús Daniel
        * Torres Murga, Saúl Moisés 
        """)
    st.markdown("---")
    st.info("**¡Bienvenido!** Por favor, dirígete a la barra lateral izquierda y sube tu archivo `.txt` para comenzar el análisis meteorológico.")

else:
    # --- PANEL DE CONTROL CON DATOS CARGADOS ---
    # Mostrar información del archivo cargado
    if uploaded_file is not None:
        st.caption(f"Datos cargados desde: `{uploaded_file.name}`")
    st.markdown("---")

    # 4. ENRUTADOR SEGURO A LOS SUBMÓDULOS
    def ejecutar_vector_grid():
        import modulos.vector_grid
        modulos.vector_grid.render(cases, nivel_seleccionado)

    def ejecutar_raw_grid():
        import modulos.raw_grid
        modulos.raw_grid.render(cases, nivel_seleccionado)

    def ejecutar_isotherms():
        import modulos.isotherms
        modulos.isotherms.render(cases, nivel_seleccionado)

    def ejecutar_regional():
        import modulos.regional
        modulos.regional.render(cases, nivel_seleccionado)

    def ejecutar_rotation():
        import modulos.rotation
        modulos.rotation.render(cases, nivel_seleccionado)

    def ejecutar_stats():
        import modulos.stats
        modulos.stats.render(cases, nivel_seleccionado)

    # Diccionario de enrutamiento
    paginas_mapeo = {
        "Rejilla Vectorial (u, v)": ejecutar_vector_grid,
        "Rejilla de Texto Crudo (D, V, Temp)": ejecutar_raw_grid,
        "Isotermas Hemisféricas": ejecutar_isotherms,
        "Mapas Autónomos Regionales": ejecutar_regional,
        "Tasa de Rotación (Diferencias Finitas)": ejecutar_rotation,
        "Estadísticas Comparativas Globales": ejecutar_stats
    }

    # Invocar la herramienta seleccionada (si existe)
    if opcion_menu and opcion_menu in paginas_mapeo:
        paginas_mapeo[opcion_menu]()
    else:
        st.warning("Selecciona una herramienta válida en la barra lateral.")