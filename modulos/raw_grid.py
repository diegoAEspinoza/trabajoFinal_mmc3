import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import utils

def render(cases, nivel_seleccionado):
    st.header(f"📝 Rejilla de Texto Crudo — Nivel {nivel_seleccionado}")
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
        longitudes = [f"{int(lon[:-1])/10.0}°W" for lon in coords[0].split() if lon.endswith('W')]
        longitudes_num = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
    except Exception:
        st.error("Error al formatear las coordenadas de longitud.")
        return
        
    # Limpiar los datos (reemplazar 'M' por '-')
    f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
    
    # Ordenar latitudes de Norte a Sur
    n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
    s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
    sorted_lines = n_values + s_values
    sorted_idx = [n_lines.index(v) for v in sorted_lines]
    latitudes_formateadas = [f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines]
    latitudes_num = [int(l[:-1])/10.0 if l[-1]=='N' else -int(l[:-1])/10.0 for l in sorted_lines]
    
    # 3. CONSTRUCCIÓN DE LA MATRIZ DE TEXTO (para la tabla)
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
        
    df_grid = pd.DataFrame(matrix_data, index=latitudes_formateadas, columns=longitudes)
    
    # 4. SELECCIÓN DE VISTA: TABLA o GRÁFICO
    st.subheader("Visualización Matricial Orientada Geográficamente")
    st.markdown(
        f"Esta tabla organiza los bloques de datos codificados en formato `DDVVV-TT` (Dirección, Velocidad y Temperatura) respetando su distribución espacial real para el nivel **{nivel_seleccionado}**."
    )
    st.dataframe(df_grid, width='stretch')
    
    with st.expander("ℹ️ Leyenda de Decodificación Aeronáutica (WINTEM)"):
        st.markdown("""
        * **Ejemplo de bloque:** `27025-63` o `27025M63`
        * **Primeros 3 dígitos (`270`):** Dirección del viento en grados ($270^\\circ =$ Viento del Oeste).
        * **Siguientes dígitos antes del guion/M (`025`):** Velocidad del viento en nudos ($kt$).
        * **Últimos dígitos (`-63` o `M63`):** Temperatura en grados Celsius ($M$ o $-$ significa bajo cero).
        """)


    st.subheader("Representación gráfica de la rejilla (Dirección, Velocidad y Temperatura)")
    st.markdown("Cada celda muestra la dirección (D), velocidad (V) y temperatura (rojo si es negativa, azul si positiva).")
    
    # Crear figura
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.set_xticks(range(len(longitudes)))
    ax.set_xticklabels(longitudes)
    ax.xaxis.tick_top()
    ax.tick_params(axis='x', pad=15, labelsize=10)
    ax.set_yticks(range(len(sorted_lines)))
    ax.set_yticklabels(latitudes_formateadas)
    ax.set_title(f"Nivel {nivel_seleccionado} - {seleccion_header}", pad=25, weight='bold', fontsize=14)
    ax.grid(True, linestyle='--', alpha=0.5)
    
    # Rellenar celdas
    for i, orig_i in enumerate(sorted_idx):
        for j in range(len(longitudes)):
            # Punto rojo en el centro
            ax.plot(j, i, 'ro', markersize=8, zorder=1)
            
            if orig_i < len(f450_clean) and j < len(f450_clean[orig_i]):
                val = f450_clean[orig_i][j]
                if len(val) >= 6:
                    # Extraer dirección, velocidad y temperatura
                    d_val = val[:3]
                    # Buscar el separador '-' o 'M' (ya reemplazamos M por -)
                    if '-' in val:
                        parts = val.split('-')
                        v_val = parts[0][3:] if len(parts[0]) > 3 else ""
                        temp = '-' + parts[1] if len(parts) > 1 else ""
                    else:
                        v_val = val[3:] if len(val) > 3 else ""
                        temp = ""
                    
                    # Mostrar dirección y velocidad
                    ax.text(j, i + 0.25, "D     V", ha='center', fontsize=8, color='dimgray')
                    ax.text(j, i + 0.08, f"{d_val}  {v_val}", ha='center', fontsize=9, weight='bold')
                    
                    # Mostrar temperatura (si existe) con color según signo
                    if temp:
                        temp_num = int(temp)
                        color_temp = 'darkred' if temp_num < 0 else 'darkblue'
                        ax.text(j, i - 0.25, f"{temp}°C", ha='center', fontsize=9, 
                                color=color_temp, weight='bold')
                else:
                    ax.text(j, i, "N/A", ha='center', va='center', fontsize=8, color='gray')
        
    ax.set_xlim(-0.5, len(longitudes) - 0.5)
    ax.set_ylim(-0.6, len(sorted_lines) - 0.2)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)