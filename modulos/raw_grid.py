import streamlit as st
import pandas as pd
import utils

def render(cases, nivel_seleccionado):
    st.header(f"Rejilla de Texto Crudo — Nivel {nivel_seleccionado}")
    st.markdown("---")
    
    # 1. SELECTOR DE CASO REGIONAL
    headers_disponibles = [case['header'].split()[0] for case in cases if 'header' in case]
    if not headers_disponibles:
        st.warning("No se encontraron identificadores válidos en el archivo.")
        return
        
    seleccion_header = st.selectbox("Seleccione la Región/Caso a visualizar:", headers_disponibles)
    
    # Buscar el caso seleccionado
    selected_case = next(c for c in cases if c['header'].split()[0] == seleccion_header)
    
    # 2. EXTRACCIÓN Y PARSEO DINÁMICO SEGÚN EL NIVEL SELECCIONADO
    f450_data = [s['levels'][nivel_seleccionado] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    n_lines = [s['n_line'] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    coords = [s['coordinates'] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    
    if not f450_data or not coords or not n_lines:
        st.error(f"Estructura de datos insuficiente o inexistente para el nivel {nivel_seleccionado} en este caso.")
        return
        
    try:
        # Formatear encabezados de longitud (Columnas)
        longitudes = [f"{int(lon[:-1])/10.0}°W" for lon in coords[0].split() if lon.endswith('W')]
    except Exception:
        st.error("Error al formatear las coordenadas de longitud.")
        return
        
    # Limpiar los datos (reemplazar 'M' por signo negativo para consistencia visual si aplica)
    f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
    
    # Ordenar latitudes de Norte a Sur (Filas)
    n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
    s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
    sorted_lines = n_values + s_values
    sorted_idx = [n_lines.index(v) for v in sorted_lines]
    
    # Formatear nombres de las filas de latitud de manera legible (Ej: 45.0°N)
    latitudes_formateadas = [f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines]
    
    # 3. CONSTRUCCIÓN DE LA MATRIZ DE TEXTO
    matrix_data = []
    
    for i in range(len(sorted_lines)):
        row_cells = []
        if i < len(sorted_idx):
            orig_i = sorted_idx[i]
            for j in range(len(longitudes)):
                if orig_i < len(f450_clean) and j < len(f450_clean[orig_i]):
                    val = f450_clean[orig_i][j]
                    row_cells.append(val)
                else:
                    row_cells.append("N/A")
        matrix_data.append(row_cells)
        
    # Crear el DataFrame de Pandas para Streamlit
    df_grid = pd.DataFrame(matrix_data, index=latitudes_formateadas, columns=longitudes)
    
    # 4. DESPLIEGUE EN LA INTERFAZ
    st.subheader("Visualización Matricial Orientada Geográficamente")
    st.markdown(
        f"Esta tabla organiza los bloques de datos codificados en formato `DDVVV-TT` (Dirección, Velocidad y Temperatura) respetando su distribución espacial real para el nivel **{nivel_seleccionado}**."
    )
    
    # Mostrar tabla interactiva de Streamlit ocupando todo el ancho disponible
    st.dataframe(df_grid, width='stretch')
    
    # Pequeño panel informativo/leyenda explicativa para la sustentación del trabajo
    with st.expander("Leyenda de Decodificación Aeronáutica (WINTEM)"):
        st.markdown("""
        * **Ejemplo de bloque:** `27025-63` o `27025M63`
        * **Primeros 3 dígitos (`270`):** Dirección del viento en grados ($270^\\circ =$ Viento del Oeste).
        * **Siguientes dígitos antes del guion/M (`025`):** Velocidad del viento en nudos ($kt$).
        * **Últimos dígitos (`-63` o `M63`):** Temperatura en grados Celsius ($M$ o $-$ significa bajo cero).
        """)