import streamlit as st
import matplotlib.pyplot as plt
import numpy as np
import utils

def render(cases, nivel_seleccionado):
    # Forzar backend seguro para evitar errores en hilos del servidor
    plt.switch_backend('Agg')
    
    st.header(f"Rejilla Vectorial (u, v) y Rosas de Viento — Nivel {nivel_seleccionado}")
    st.markdown("---")
    
    # 1. SELECTOR DE CASO REGIONAL
    headers_disponibles = [case['header'].split()[0] for case in cases if 'header' in case]
    if not headers_disponibles:
        st.warning("No se encontraron identificadores válidos en el archivo.")
        return
        
    seleccion_header = st.selectbox("Seleccione la Región/Caso a analizar:", headers_disponibles)
    
    # Buscar el caso seleccionado
    selected_case = next(c for c in cases if c['header'].split()[0] == seleccion_header)
    
    # 2. EXTRACCIÓN Y PARSEO DINÁMICO SEGÚN EL NIVEL SELECCIONADO
    flight_data = [s['levels'][nivel_seleccionado] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    n_lines = [s['n_line'] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    coords = [s['coordinates'] for s in selected_case['sections'] if nivel_seleccionado in s['levels']]
    
    if not flight_data or not coords or not n_lines:
        st.error(f"Estructura de datos insuficiente o inexistente para el nivel {nivel_seleccionado} en este caso.")
        return
        
    try:
        longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
    except Exception:
        st.error("Error al formatear las coordenadas de longitud.")
        return
        
    # Limpiar datos (reemplazar 'M' por '-')
    clean_data = [[item.replace('M', '-') for item in sublist.split()] for sublist in flight_data]
    
    # Ordenar latitudes (Norte arriba, Sur abajo)
    n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
    s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
    sorted_lines = n_values + s_values
    sorted_idx = [n_lines.index(v) for v in sorted_lines]
    
    rows, cols = len(sorted_lines), len(longitudes)
    latitudes_num = [int(l[:-1])/10.0 if l[-1]=='N' else -int(l[:-1])/10.0 for l in sorted_lines]
    
    # Matrices para componentes vectoriales y almacenamiento de datos para la rosa
    U_matrix = np.zeros((rows, cols))
    V_matrix = np.zeros((rows, cols))
    direcciones = []   # para rosa de vientos (por latitud)
    velocidades = []   # para rosa de vientos (por latitud)
    
    for i in range(rows):
        orig_i = sorted_idx[i]
        row_dirs, row_spds = [], []
        for j in range(cols):
            if orig_i < len(clean_data) and j < len(clean_data[orig_i]):
                val = clean_data[orig_i][j]
                if len(val) >= 6:
                    d_val = val[:3]
                    dash_idx = val.find('-')
                    v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                    try:
                        d_int = int(d_val)
                        v_int = int(v_val) if v_val else 0
                        u_c, v_c = utils.calculate_uv(d_int, v_int)
                        U_matrix[i, j] = u_c
                        V_matrix[i, j] = v_c
                        row_dirs.append(d_int)
                        row_spds.append(v_int)
                    except ValueError:
                        row_dirs.append(0)
                        row_spds.append(0)
                else:
                    row_dirs.append(0)
                    row_spds.append(0)
            else:
                row_dirs.append(0)
                row_spds.append(0)
        direcciones.append(row_dirs)
        velocidades.append(row_spds)
    
    # 3. CONSTRUCCIÓN DE LA FIGURA CON DOS SUBGRÁFICOS
    fig = plt.figure(figsize=(12, 15))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.6, 1])
    ax1 = fig.add_subplot(gs[0])   # Malla vectorial
    ax2 = fig.add_subplot(gs[1], projection='polar')  # Rosa de vientos
    
    # ---- SUBGRÁFICO SUPERIOR: Malla vectorial ----
    ax1.set_xticks(range(cols))
    ax1.set_xticklabels([f"{lon}°W" for lon in longitudes])
    ax1.xaxis.tick_top()
    ax1.tick_params(axis='x', pad=15, labelsize=10)
    ax1.set_yticks(range(rows))
    ax1.set_yticklabels([f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines])
    ax1.set_title(f"Rejilla Vectorial (u, v) — Nivel {nivel_seleccionado}", pad=25, weight='bold', fontsize=14)
    ax1.grid(True, linestyle='--', alpha=0.5)
    
    # Escala para el quiver (ajustable)
    scale_factor = 0.012
    for i in range(rows):
        for j in range(cols):
            # Punto rojo
            ax1.plot(j, i, 'ro', markersize=6, zorder=1)
            
            # Flecha vectorial
            u = U_matrix[i, j]
            v = V_matrix[i, j]
            if u != 0 or v != 0:
                ax1.quiver(j, i, u, v,
                           angles='xy', scale_units='xy', scale=1/scale_factor,
                           color='#00a2ff', width=0.005, headwidth=4, headlength=4,
                           zorder=2, pivot='mid')  # Centrada en el punto
            
            # Texto superior: Dirección y Velocidad
            if i < len(direcciones) and j < len(direcciones[i]):
                d_val = direcciones[i][j]
                v_val = velocidades[i][j]
                if d_val != 0 or v_val != 0:
                    ax1.text(j, i + 0.35, f"D     V", ha='center', fontsize=9, color='dimgray')
                    ax1.text(j, i + 0.15, f"{d_val}  {v_val}", ha='center', fontsize=9, weight='bold')
            
            # Texto inferior: componentes u, v
            ax1.text(j, i - 0.40, f"u={u:.1f}\nv={v:.1f}", ha='center', fontsize=10, color='blue', weight='bold')
    
    ax1.set_xlim(-0.5, cols - 0.5)
    ax1.set_ylim(-0.7, rows - 0.2)
    
    # ---- SUBGRÁFICO INFERIOR: Rosa de vientos (barras de velocidad por latitud) ----
    # Usamos un mapa de colores para las latitudes
    cmap = plt.cm.viridis
    colors = cmap(np.linspace(0, 1, rows))
    
    for i in range(rows):
        lat_label = f"{int(sorted_lines[i][:-1])/10.0}°{sorted_lines[i][-1]}"
        # Extraer direcciones y velocidades de esta fila (excluyendo ceros)
        dirs = []
        spds = []
        for j in range(cols):
            d = direcciones[i][j]
            v = velocidades[i][j]
            if d != 0 and v != 0:
                dirs.append(d)
                spds.append(v)
        if dirs:
            # Convertir a radianes
            angles = np.radians(dirs)
            # Dibujar barras
            ax2.bar(angles, spds, width=np.radians(12),
                    color=colors[i], label=lat_label, alpha=0.9, edgecolor='black', linewidth=0.5)
    
    # Configuración de la rosa
    ax2.set_theta_direction(-1)           # Sentido horario
    ax2.set_theta_zero_location('N')      # Norte arriba
    ax2.set_thetagrids(np.arange(0, 360, 45), labels=['N','NE','E','SE','S','SO','O','NO'])
    ax2.grid(True, alpha=0.5)
    ax2.set_title(f"Rosa de Vientos (Velocidad por dirección) — Nivel {nivel_seleccionado}", pad=20, weight='bold', fontsize=14)
    ax2.legend(title="Latitudes", bbox_to_anchor=(1.1, 1), loc='upper left', fontsize=9)
    
    fig.suptitle(f"Caso: {seleccion_header}", fontsize=18, weight='bold')
    fig.tight_layout(pad=3.0)
    
    # Mostrar en Streamlit
    st.pyplot(fig)
    plt.close(fig)