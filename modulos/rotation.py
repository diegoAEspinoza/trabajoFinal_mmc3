import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import math
import utils

def render(cases, nivel_seleccionado):
    # Forzar backend seguro para hilos del servidor
    plt.switch_backend('Agg')
    
    st.header(f"Análisis Dinámico: Tasa de Rotación ($\\zeta$) — Nivel {nivel_seleccionado}")
    st.markdown(
        f"""
        Este módulo calcula la **Tasa de Rotación** ($\\zeta$) del viento en el nivel **{nivel_seleccionado}** utilizando el esquema de 
        **Diferencias Finitas Centradas** a partir de las componentes vectoriales $u$ y $v$:
        $$\\zeta = \\frac{{\\partial v}}{{\\partial x}} - \\frac{{\\partial u}}{{\\partial y}}$$
        Aplica una conversión física real transformando los deltas de grados a millas náuticas (${{nm}}$) 
        mediante la corrección por latitud terrestre ($\\Delta x = \\Delta\\lambda \\cdot 60 \\cdot \\cos(\\phi)$).
        """
    )
    st.markdown("---")

    # 1. GENERACIÓN DE GRÁFICOS POR CASO INDIVIDUAL
    def plot_rotation_grid(fig, flight_data, title, n_lines, coords):
        try:
            longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
        except Exception:
            return

        if len(longitudes) == 0:
            return
            
        clean_data = [[item.replace('M', '-') for item in sublist.split()] for sublist in flight_data]
        
        # Ordenación geográfica de latitudes (Norte arriba, Sur abajo)
        n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
        s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
        sorted_lines = n_values + s_values
        sorted_idx = [n_lines.index(v) for v in sorted_lines]

        ax = fig.add_subplot(1, 1, 1) 
        rows, cols = len(sorted_lines), len(longitudes)
        U_matrix = np.zeros((rows, cols))
        V_matrix = np.zeros((rows, cols))
        
        # Llenado de matrices de componentes vectoriales
        for i in range(rows):
            if i < len(sorted_idx):
                orig_i = sorted_idx[i]
                for j in range(cols):
                    if orig_i < len(clean_data) and j < len(clean_data[orig_i]):
                        val = clean_data[orig_i][j]
                        if len(val) >= 6:
                            d_val, dash_idx = val[:3], val.find('-')
                            v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                            u_c, v_c = utils.calculate_uv(int(d_val), int(v_val) if v_val else 0)
                            U_matrix[i, j] = u_c
                            V_matrix[i, j] = v_c

        # Esquema de Diferencias Finitas con Base Física Real
        delta_x_grados, delta_y_grados = 5, 5
        zeta_matrix = np.zeros((rows, cols))
        mask_puntos_internos = np.zeros((rows, cols), dtype=bool)

        if rows >= 3 and cols >= 3:
            for i in range(1, rows - 1):
                latitud_actual = int(sorted_lines[i][:-1]) / 10.0
                cos_lat = math.cos(math.radians(latitud_actual))
                
                dy_nm = delta_y_grados * 60 
                dx_nm = delta_x_grados * 60 * cos_lat 
                
                for j in range(1, cols - 1):
                    du_dy = (U_matrix[i + 1, j] - U_matrix[i - 1, j]) / (2 * dy_nm)
                    dv_dx = (V_matrix[i, j + 1] - V_matrix[i, j - 1]) / (2 * dx_nm)
                    zeta_matrix[i, j] = dv_dx - du_dy
                    mask_puntos_internos[i, j] = True

        # Configuración de los ejes del mapa
        ax.set_xticks(range(cols))
        ax.set_xticklabels([f"{lon}°W" for lon in longitudes])
        ax.xaxis.tick_top()
        ax.tick_params(axis='x', pad=12, labelsize=10)
        ax.set_yticks(range(rows))
        ax.set_yticklabels([f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines])
        #ax.set_title(f"Vorticidad Relativa ($\zeta$) — Nivel {nivel_seleccionado}", pad=25, weight='bold', fontsize=14)
        ax.grid(True, linestyle='--', alpha=0.4)

        # Dibujar nodos y textos analíticos
        for i in range(rows):
            for j in range(cols):
                if mask_puntos_internos[i, j]:
                    ax.plot(j, i, 'go', markersize=8)
                    val_zeta = zeta_matrix[i, j]
                    color_txt = 'firebrick' if val_zeta >= 0 else 'navy'
                    ax.text(j, i + 0.2, f"$\\zeta$={val_zeta:.3f}", ha='center', fontsize=9, weight='bold', color=color_txt)
                else:
                    ax.plot(j, i, 'o', color='lightgray', markersize=6)
                    ax.text(j, i + 0.2, "Borde", ha='center', fontsize=8, color='gray', style='italic')

        ax.set_xlim(-0.5, cols - 0.5)
        ax.set_ylim(-0.6, rows - 0.2)
        fig.suptitle(title, fontsize=18, weight='bold')

    # 2. ITERACIÓN SOBRE CASOS DEL ARCHIVO
    for case in cases:
        if 'header' in case:
            header = case['header'].split()[0]
            flight_data = [s['levels'][nivel_seleccionado] for s in case['sections'] if nivel_seleccionado in s['levels']]
            n_lines = [s['n_line'] for s in case['sections'] if nivel_seleccionado in s['levels']]
            coords = [s['coordinates'] for s in case['sections'] if nivel_seleccionado in s['levels']]
            
            if flight_data:
                fig = plt.figure(figsize=(10, 7))
                plot_rotation_grid(fig, flight_data, f"Análisis Dinámico de Vorticidad — {header}", n_lines, coords)
                st.pyplot(fig)
                plt.close(fig)
                st.markdown("---")
        
    # 3. EXPORTACIÓN TABULAR (DINÁMICA AL NIVEL ACTIVO)
    st.subheader(f"Registro Tabular de la Tasa de Rotación ({nivel_seleccionado})")
    st.markdown(
        "Consolidado dinámico de las tasas de rotación calculadas mediante diferencias finitas. "
        "Los datos expuestos corresponden estrictamente a la altitud seleccionada."
    )
    
    # Calcular el dataframe global específico para el nivel activo
    df_global_nivel = utils.compute_global_rotation_dataframe(cases, nivel_seleccionado)
    
    if not df_global_nivel.empty:
        st.dataframe(df_global_nivel, width='stretch')
        csv_rot = df_global_nivel.to_csv(index=False).encode('utf-8')
        
        st.download_button(
            label=f"Exportar Resultados de {nivel_seleccionado} a CSV",
            data=csv_rot,
            file_name=f'tasa_de_rotacion_{nivel_seleccionado}.csv',
            mime='text/csv',
        )
    else:
        st.warning(f"No se pudieron calcular las tasas de rotación para el nivel {nivel_seleccionado} con los datos proporcionados.")