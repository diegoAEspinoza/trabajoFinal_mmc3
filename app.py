import re
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.basemap import Basemap
from scipy.interpolate import griddata
from mpl_toolkits.axes_grid1 import make_axes_locatable
import streamlit as st
import pandas as pd

# Evitar que matplotlib intente abrir ventanas GUI en segundo plano
plt.switch_backend('Agg')

# 1. CONFIGURACIÓN GLOBAL DE LA INTERFAZ WEB
st.set_page_config(page_title="Sistema Meteorológico Integrado - UNMSM", layout="wide", page_icon="🌤️")

# 2. BARRA LATERAL (SIDEBAR) CARGA Y NAVEGACIÓN
with st.sidebar:
    st.header("📁 Configuración de Datos")
    uploaded_file = st.file_uploader("Sube tu archivo Data_Grupo_4.txt", type=["txt"])
    st.markdown("---")
    
    st.header("🎯 Selector de Herramienta")
    opcion_menu = st.selectbox(
        "Selecciona una Herramienta:",
        [
            "📊 Rejilla Vectorial (u, v)", 
            "📝 Rejilla de Texto Crudo (D, V, Temp)", 
            "🗺️ Isotermas Hemisféricas", 
            "🔍 Mapas Autónomos Regionales",
            "🌀 Tasa de Rotación (Diferencias Finitas)",
            "📈 Estadísticas Comparativas Globales"
        ]
    )
    st.markdown("---")
    st.success("✔️ Control de memoria y caché activo. Navegación fluida.")


# 3. PANTALLA DE INICIO VS PANEL DE CONTROL
if uploaded_file is None:
    # --- VISTA 1: MODO PRESENTACIÓN (Si NO hay archivo subido) ---
    st.write("<br><br>", unsafe_allow_html=True) # Espacio extra arriba para centrar un poco
    col_logo, col_texto = st.columns([1, 8])

    with col_logo:
        st.image("logo_unmsm.png", use_container_width=True)

    with col_texto:
        st.markdown("""
        <div style="width: fit-content; text-align: center;">
        <h2 style="margin: 0; padding: 0;">Universidad Nacional Mayor de San Marcos</h2>
        <p style="margin: 2px 0 18px 0; padding: 0; font-style: italic; font-size: 1.15em; color: #31333F;">
            Universidad del Perú. Decana de América
        </p>
        
        <h3 style="margin: 0; padding: 0;">Facultad de Ciencias Matemáticas</h3>
        <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal; color: #31333F;">
            Escuela Profesional de Computación Científica
        </h4>
        <h3 style="margin: 0; padding: 0;">Modelos Matemáticos de la Ciencia 3</h3>
        <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal; color: #31333F;">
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
    st.info("👈 **¡Bienvenido!** Por favor, dirígete a la barra lateral izquierda y sube tu archivo `.txt` para comenzar el análisis meteorológico.")

else:
    # --- VISTA 2: MODO TRABAJO (Si YA se subió el archivo) ---
    st.markdown("### 🌤️ Sistema Meteorológico Integrado - UNMSM (Grupo 4)")
    st.markdown("---")

# 4. PALETA DE COLORES Y FUNCIONES DE EXTRACCIÓN/CÁLCULO
colors_list = ['#FF0000', '#00FF00', '#0000FF', '#FFFF00', '#FF00FF', '#2155FF', '#800000', '#008000', '#000080']
colors_dict = {
    'FBNA27': '#FF0000', 'FBNA23': '#00FF00', 'FBCA27': '#0000FF',
    'FBCA21': '#FFFF00', 'FBCA25': '#FF00FF', 'FBCA23': '#2155FF',
    'FBSA23': '#800000', 'FBSA21': '#008000',
}

def calculate_uv(D, V):
    D_rad = np.radians(D)
    u = -V * np.sin(D_rad)
    v = -V * np.cos(D_rad)
    return u, v

def extract_temperature(data):
    match = re.search(r'[MP](\d+)', data)
    if match:
        temperature = int(match.group(1))
        if 'M' in data:
            temperature = -temperature
        return temperature
    return None

import math # Asegúrate de que math está importado al inicio del script

def compute_global_rotation_dataframe(cases):
    """Pre-calcula la tasa de rotación EXCLUSIVAMENTE para el nivel F450, aplicando la física."""
    records = []
    for case in cases:
        if 'header' not in case:
            continue
        header = case['header'].split()[0]
        f450_data = [s['f450'] for s in case['sections'] if s['f450']]
        n_lines = [s['n_line'] for s in case['sections'] if s['n_line']]
        coords = [s['coordinates'] for s in case['sections'] if s['coordinates']]
        
        if not f450_data or not coords or not n_lines:
            continue
            
        try:
            longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
        except Exception:
            continue
            
        if len(longitudes) == 0:
            continue
            
        f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
        
        n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
        s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
        sorted_lines = n_values + s_values
        sorted_idx = [n_lines.index(v) for v in sorted_lines]
        
        rows, cols = len(sorted_lines), len(longitudes)
        U_matrix = np.zeros((rows, cols))
        V_matrix = np.zeros((rows, cols))
        
        for i in range(rows):
            if i < len(sorted_idx):
                orig_i = sorted_idx[i]
                for j in range(cols):
                    if orig_i < len(f450_clean) and j < len(f450_clean[orig_i]):
                        val = f450_clean[orig_i][j]
                        if len(val) >= 6:
                            d_val, dash_idx = val[:3], val.find('-')
                            v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                            u_c, v_c = calculate_uv(int(d_val), int(v_val) if v_val else 0)
                            U_matrix[i, j] = u_c
                            V_matrix[i, j] = v_c
                            
        # --- CÁLCULO FÍSICO CORREGIDO ---
        delta_x_grados, delta_y_grados = 5, 5
        if rows >= 3 and cols >= 3:
            for i in range(1, rows - 1):
                # 1. Extraemos la latitud actual para la corrección
                latitud_actual = int(sorted_lines[i][:-1]) / 10.0
                cos_lat = math.cos(math.radians(latitud_actual))
                
                # 2. Conversión de grados a millas náuticas
                dy_nm = delta_y_grados * 60 
                dx_nm = delta_x_grados * 60 * cos_lat 
                
                for j in range(1, cols - 1):
                    # 3. Diferencias finitas con base física
                    du_dy = (U_matrix[i + 1, j] - U_matrix[i - 1, j]) / (2 * dy_nm)
                    dv_dx = (V_matrix[i, j + 1] - V_matrix[i, j - 1]) / (2 * dx_nm)
                    
                    zeta = dv_dx - du_dy
                    records.append({
                        "Casos": header,
                        "Tipo": "F450",
                        "Tasa de Rotación": round(zeta, 3), # Usamos 3 decimales igual que el mapa
                        "Longitud": f"{longitudes[j]}°W"
                    })
    return pd.DataFrame(records)

# 5. PROCESAMIENTO E INTERPRETACIÓN DEL ARCHIVO TEXTO
cases = []
if uploaded_file is not None:
    f450_pattern = re.compile(r'F450\s+(.*)')
    header_pattern = re.compile(r'^FB[A-Z]{2}\d{2} KWBC \d{6}')
    coordinates = ""
    current_case = None

    lines = [line.decode("utf-8-sig").strip() for line in uploaded_file.readlines()]

    for line in lines:
        if header_pattern.match(line):
            if current_case:
                cases.append(current_case)
            current_case = {"header": line, "sections": []}
        elif re.match(r'^\d{1,3}[NS]', line):
            coordinates = line.split(maxsplit=1)[1] if len(line.split()) > 1 else coordinates
            if current_case is None:
                continue
            current_case["sections"].append({"n_line": line.split()[0], "coordinates": coordinates, "f450": ""})
        else:
            f450_match = f450_pattern.search(line)
            if f450_match and current_case and current_case["sections"]:
                current_case["sections"][-1]["f450"] = f450_match.group(1).strip()
    if current_case:
        cases.append(current_case)

# 6. CONTROL DE RENDERIZADO PRINCIPAL
if uploaded_file is not None and len(cases) > 0:
    
    df_global = compute_global_rotation_dataframe(cases)

    # -------------------------------------------------------------------------
    # MODO 1: REJILLA VECTORIAL (u, v)
    # -------------------------------------------------------------------------
    if opcion_menu == "📊 Rejilla Vectorial (u, v)":
        st.title("Componentes de Viento Calculados (u, v) y Rosas de Viento")
        
        def create_wind_rose_subplot(ax, data, n_lines, title):
            color_map = plt.cm.viridis(np.linspace(0, 1, len(data)))
            for i, lat_data in enumerate(data):
                directions, speeds = [], []
                for value in lat_data:
                    if len(value) >= 6:
                        directions.append(int(value[:3]))
                        dash_idx = value.find('-')
                        spd_str = value[3:dash_idx] if dash_idx != -1 else value[3:]
                        speeds.append(int(spd_str) if spd_str else 0)
                if directions and speeds:
                    ax.bar(np.radians(directions), speeds, width=np.radians(12), color=color_map[i], label=n_lines[i], alpha=0.9)
            ax.set_title(title, pad=20, weight='bold', fontsize=14)
            ax.set_theta_direction(-1) 
            ax.set_theta_offset(np.pi / 2.0) 
            ax.grid(True, alpha=0.5)
            ax.legend(title="Latitudes", bbox_to_anchor=(1.1, 1), loc='upper left', fontsize=9)

        def plot_tab1(fig, f450_data, title, n_lines, coords):
            # CORRECCIÓN: Dividir longitud entre 10
            longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
            f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
            
            n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
            s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
            sorted_lines = n_values + s_values
            sorted_idx = [n_lines.index(v) for v in sorted_lines]

            gs = fig.add_gridspec(2, 1, height_ratios=[1.6, 1])
            ax1 = fig.add_subplot(gs[0])
            ax2 = fig.add_subplot(gs[1], projection='polar')

            ax1.set_xticks(range(len(longitudes)))
            ax1.set_xticklabels([f"{lon}°W" for lon in longitudes])
            ax1.xaxis.tick_top()
            ax1.tick_params(axis='x', pad=15, labelsize=10) 
            # Se formatean las etiquetas Y para que muestren "45.0" en vez de "450"
            ax1.set_yticks(range(len(sorted_lines)))
            ax1.set_yticklabels([f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines])
            ax1.set_title("Nivel F450", pad=25, weight='bold', fontsize=14)
            ax1.grid(True, linestyle='--', alpha=0.5)

            for i in range(len(sorted_lines)):
                orig_idx = sorted_idx[i]
                for j in range(len(longitudes)):
                    ax1.plot(j, i, 'ro')
                    if orig_idx < len(f450_clean) and j < len(f450_clean[orig_idx]):
                        val = f450_clean[orig_idx][j]
                        if len(val) >= 6:
                            d_val, dash_idx = val[:3], val.find('-')
                            v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                            U_c, V_c = calculate_uv(int(d_val), int(v_val) if v_val else 0)
                            
                            # --- INCORPORACIÓN DEL VECTOR DE VIENTO (FLECHA) ---
                            # scale_factor controla el tamaño visual de la flecha. Ajustar si es necesario.
                            scale_factor = 0.012 # Ligeramente menor para evitar invasiones
                            ax1.quiver(
                                j, i, U_c, V_c, 
                                angles='xy', scale_units='xy', scale=1/scale_factor, 
                                color='#00a2ff', width=0.005, headwidth=4, headlength=4,
                                #pivot='middle', # <--- CENTRA LA FLECHA EN EL PUNTO ROJO
                                zorder=2        # <--- MANDA LA FLECHA DETRÁS DEL TEXTO
                            )
                            # ----------------------------------------------------
                            
                            ax1.text(j, i + 0.35, "D     V", ha='center', fontsize=9, color='dimgray')
                            ax1.text(j, i + 0.15, f"{d_val}  {v_val}", ha='center', fontsize=9, weight='bold')
                            ax1.text(j, i - 0.40, f"u={U_c:.2f}\nv={V_c:.2f}", ha='center', fontsize=11, color='blue', weight='bold')
            ax1.set_xlim(-0.5, len(longitudes) - 0.5)
            ax1.set_ylim(-0.7, len(sorted_lines) - 0.2)

            create_wind_rose_subplot(ax2, [f450_clean[i] for i in sorted_idx], [f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines], "Wind Rose for F450")
            #fig.suptitle(title, fontsize=20, weight='bold', y=1.02)
            fig.suptitle(title, fontsize=20, weight='bold')
            fig.tight_layout(pad=3.0) 

        for case in cases:
            if 'header' in case:
                header = case['header'].split()[0]
                f450 = [s['f450'] for s in case['sections'] if s['f450']]
                n_lines = [s['n_line'] for s in case['sections'] if s['n_line']]
                coords = [s['coordinates'] for s in case['sections'] if s['coordinates']]
                if f450:
                    #fig = plt.figure(figsize=(16, 6))
                    fig = plt.figure(figsize=(12, 15))
                    plot_tab1(fig, f450, header, n_lines, coords)
                    st.pyplot(fig)
                    plt.close(fig)
                    st.markdown("---")

    # -------------------------------------------------------------------------
    # MODO 2: REJILLA DE TEXTO CRUDO CON TEMPERATURAS
    # -------------------------------------------------------------------------
    elif opcion_menu == "📝 Rejilla de Texto Crudo (D, V, Temp)":
        st.title("Rejilla de Texto Crudo: Dirección, Velocidad y Temperatura")
        
        def plot_tab2(fig, f450_data, title, n_lines, coords):
            # CORRECCIÓN: Dividir longitud entre 10
            longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
            f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
            
            n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
            s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
            sorted_lines = n_values + s_values
            sorted_idx = [n_lines.index(v) for v in sorted_lines]

            ax = fig.add_subplot(1, 1, 1)
            ax.set_xticks(range(len(longitudes)))
            ax.set_xticklabels([f"{lon}°W" for lon in longitudes])
            ax.xaxis.tick_top()
            ax.tick_params(axis='x', pad=15, labelsize=10)
            # Etiquetas corregidas
            ax.set_yticks(range(len(sorted_lines)))
            ax.set_yticklabels([f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines])
            ax.set_title("Nivel F450", pad=25, weight='bold', fontsize=14)
            ax.grid(True, linestyle='--', alpha=0.5)

            for i in range(len(sorted_lines)):
                orig_i = sorted_idx[i]
                for j in range(len(longitudes)):
                    ax.plot(j, i, 'ro')
                    if orig_i < len(f450_clean) and j < len(f450_clean[orig_i]):
                        val = f450_clean[orig_i][j]
                        d_val, v_val = (val[:3], val[3:val.find('-')]) if len(val) >= 6 else (val, "")
                        neg_val = val[val.find('-'):] if '-' in val else ""
                        
                        ax.text(j, i + 0.25, "D     V", ha='center', fontsize=8, color='dimgray')
                        ax.text(j, i + 0.10, f"{d_val}  {v_val}", ha='center', fontsize=9, weight='bold')
                        ax.text(j, i - 0.25, f"{neg_val}°C" if neg_val else "", ha='center', fontsize=9, color='darkred', weight='bold')
            ax.set_xlim(-0.5, len(longitudes) - 0.5)
            ax.set_ylim(-0.6, len(sorted_lines) - 0.2)
            fig.suptitle(title, fontsize=18, weight='bold', y=1.05)
            fig.tight_layout()

        for case in cases:
            if 'header' in case:
                header = case['header'].split()[0]
                f450 = [s['f450'] for s in case['sections'] if s['f450']]
                n_lines = [s['n_line'] for s in case['sections'] if s['n_line']]
                coords = [s['coordinates'] for s in case['sections'] if s['coordinates']]
                if f450:
                    fig = plt.figure(figsize=(10, 6))
                    plot_tab2(fig, f450, header, n_lines, coords)
                    st.pyplot(fig)
                    plt.close(fig)
                    st.markdown("---")

    # -------------------------------------------------------------------------
    # MODO 3: ISOTERMAS HEMISFÉRICAS
    # -------------------------------------------------------------------------
    elif opcion_menu == "🗺️ Isotermas Hemisféricas":
        st.title("Mapas Globales de Isotermas Continentales")
        
        def plot_tab3(fig, ax, cases, f_type, title):
            m = Basemap(projection='mill', llcrnrlat=-35, urcrnrlat=60, llcrnrlon=-140, urcrnrlon=-25, resolution='c', ax=ax)
            m.drawcoastlines()
            m.drawmapboundary(fill_color='aqua')
            m.fillcontinents(color='lightgray', lake_color='aqua')

            all_lon, all_lat, all_temp = [], [], []
            for idx, case in enumerate(cases):
                if 'header' not in case:
                    continue
                hdr = case['header'].split()[0]
                dt = [s[f_type] for s in case['sections'] if s.get(f_type)]
                nl = [s['n_line'] for s in case['sections'] if s.get('n_line')]
                cr = [s['coordinates'] for s in case['sections'] if s.get('coordinates')]
                
                # Iterar protegiendo contra listas de diferentes tamaños
                for i in range(min(len(nl), len(cr), len(dt))):
                    longs = cr[i].split()
                    
                    # CORRECCIÓN: Dividir latitud entre 10
                    lat_val = int(nl[i][:-1]) / 10.0
                    if not nl[i].endswith('N'): 
                        lat_val = -lat_val
                        
                    tmps = [extract_temperature(t) for t in dt[i].split()]
                    
                    for j, tmp in enumerate(tmps):
                        if tmp is not None and j < len(longs):
                            # CORRECCIÓN: Dividir longitud entre 10
                            lon_val = -int(longs[j][:-1]) / 10.0
                            all_lon.append(lon_val)
                            all_lat.append(lat_val)
                            all_temp.append(tmp)
                            x, y = m(lon_val, lat_val)
                            ax.plot(x, y, 'o', color=colors_list[idx % len(colors_list)], label=hdr if i == 0 and j == 0 else "")

            for lat in np.arange(-25, 51, 5):
                x, y = m(-141, lat)
                ax.text(x, y, f'{abs(lat)}°N' if lat > 0 else f'{abs(lat)}°S', fontsize=9, ha='right', va='center')
            for lon in np.arange(-130, -34, 5):
                x, y = m(lon, -36)
                ax.text(x, y, f'{abs(lon)}°W', fontsize=9, ha='center', va='top', rotation=45)

            if len(all_lon) > 3:
                xi, yi = np.meshgrid(np.linspace(-140, -25, 300), np.linspace(-35, 60, 300))
                zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='linear')
                
                # Si falló la lineal, se usa nearest como último recurso
                if np.isnan(zi).all():
                    zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='nearest')
                
                levels = np.arange(np.min(all_temp), np.max(all_temp)+2, 2)
                if len(levels) < 2:
                    levels = [np.min(all_temp)-1, np.min(all_temp)+1]
                    
                # Se aplica transparencia (alpha=0.6) para no tapar el mapa base
                cf = m.contourf(xi, yi, zi, levels=levels, cmap='coolwarm', latlon=True, alpha=0.6)
                cs = m.contour(xi, yi, zi, levels=levels, colors='k', linewidths=0.5, latlon=True)
                ax.clabel(cs, inline=True, fontsize=8, fmt='%d')
                fig.colorbar(cf, ax=ax, orientation='vertical', label='Temperatura (°C)', pad=0.02)
                
            handles, labels = ax.get_legend_handles_labels()
            by_lbl = dict(zip(labels, handles))
            ax.legend(by_lbl.values(), by_lbl.keys(), loc='upper right', title="Secciones")
            ax.set_title(title, fontsize=16, weight='bold', pad=15)

        st.subheader("Análisis Térmico del Nivel F450")
        fig2, ax2 = plt.subplots(figsize=(18, 8))
        plot_tab3(fig2, ax2, cases, 'f450', "Distribución de Isotermas Globales - F450")
        st.pyplot(fig2)
        plt.close(fig2)

    # -------------------------------------------------------------------------
    # MODO 4: MAPAS AUTÓNOMOS REGIONALES
    # -------------------------------------------------------------------------
    elif opcion_menu == "🔍 Mapas Autónomos Regionales":
        st.title("Mapas de Distribución y Análisis Regional")
        
        tab_general, tab_zooms = st.tabs([
            "🗺️ Vista General del Mallado (Figura 9)", 
            "🔍 Zooms Individuales por Código"
        ])

        def plot_tab4(ax, fig, case, f_type, title):
            dt = [s[f_type] for s in case['sections'] if s.get(f_type)]
            nl = [s['n_line'] for s in case['sections'] if s.get('n_line')]
            cr = [s['coordinates'] for s in case['sections'] if s.get('coordinates')]
            
            all_lon, all_lat, all_temp = [], [], []
            hdr = case['header'].split()[0]
            
            for i in range(min(len(nl), len(cr), len(dt))):
                longs = cr[i].split()
                
                # CORRECCIÓN: Dividir latitud entre 10
                lat_val = int(nl[i][:-1]) / 10.0
                if not nl[i].endswith('N'): 
                    lat_val = -lat_val
                    
                vientos_temp = dt[i].split()
                for j, lon in enumerate(longs):
                    if j < len(vientos_temp):
                        tmp = extract_temperature(vientos_temp[j])
                        if tmp is not None:
                            try:
                                # CORRECCIÓN: Dividir longitud entre 10
                                lon_val = -int(lon[:-1]) / 10.0
                                all_lon.append(lon_val)
                                all_lat.append(lat_val)
                                all_temp.append(tmp)
                            except ValueError:
                                pass

            if len(all_lon) == 0:
                ax.text(0.5, 0.5, f"Sin datos térmicos en {hdr}", ha='center', va='center', transform=ax.transAxes, color='red', weight='bold')
                ax.set_axis_off()
                return

            ll_lat = max(-89, min(all_lat) - 5)
            ur_lat = min(89, max(all_lat) + 5)
            ll_lon = max(-179, min(all_lon) - 5)
            ur_lon = min(179, max(all_lon) + 5)

            if ll_lat >= ur_lat: ur_lat = ll_lat + 2
            if ll_lon >= ur_lon: ur_lon = ll_lon + 2

            m = Basemap(projection='mill', llcrnrlat=ll_lat, urcrnrlat=ur_lat, llcrnrlon=ll_lon, urcrnrlon=ur_lon, resolution='c', ax=ax)
            m.drawcoastlines()
            m.drawmapboundary(fill_color='aqua')
            m.fillcontinents(color='lightgray', lake_color='aqua')

            for lon, lat in zip(all_lon, all_lat):
                x, y = m(lon, lat)
                ax.plot(x, y, 'o', color=colors_dict.get(hdr, '#000000'))

            for lat in np.arange(ll_lat, ur_lat, 5):
                if lat < -89 or lat > 89: continue
                x, y = m(ll_lon + 0.5, lat)
                ax.text(x, y, f'{lat}°N' if lat > 0 else f'{-lat}°S', fontsize=10, ha='right', va='center')
            for lon in np.arange(ll_lon, ur_lon, 5):
                if lon < -179 or lon > 179: continue
                x, y = m(lon, ll_lat + 0.5)
                ax.text(x, y, f'{-lon}°W', fontsize=10, ha='center', va='top')

            if len(all_lon) >= 3:
                try:
                    xi, yi = np.meshgrid(np.linspace(ll_lon, ur_lon, 300), np.linspace(ll_lat, ur_lat, 300))
                    zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='linear')
                    
                    if np.isnan(zi).all():
                        zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='nearest')

                    min_t, max_t = np.min(all_temp), np.max(all_temp)
                    levels = np.arange(min_t, max_t + 2, 2) if max_t > min_t else [min_t - 2, min_t, min_t + 2]
                    
                    cf = m.contourf(xi, yi, zi, levels=levels, cmap='coolwarm', latlon=True, alpha=0.6)
                    cs = m.contour(xi, yi, zi, levels=levels, colors='k', linewidths=0.5, latlon=True)
                    ax.clabel(cs, inline=True, fontsize=8, fmt='%d')

                    divider = make_axes_locatable(ax)
                    cax = divider.append_axes("right", size="5%", pad=0.1)
                    fig.colorbar(cf, cax=cax, orientation='vertical', label='Temperatura')
                except Exception:
                    ax.text(0.5, 0.1, "Grilla insuficiente\nsin isotermas", ha='center', va='center', transform=ax.transAxes, color='darkred', fontsize=9)
            ax.set_title(title, fontsize=15, pad=20)

        with tab_general:
            st.markdown("### Gráfica del mallado en un mapa regional")
            
            fig_g, ax_g = plt.subplots(figsize=(11, 10))
            ax_g.set_facecolor('#00ffff')
            
            m_g = Basemap(projection='cyl', llcrnrlat=-30, urcrnrlat=60, llcrnrlon=-145, urcrnrlon=-30, resolution='l', ax=ax_g)
            m_g.drawcoastlines(color='black', linewidth=0.8)
            m_g.drawcountries(color='black', linewidth=0.5)
            m_g.fillcontinents(color='#ff7f50', lake_color='#00ffff')
            
            parallels = m_g.drawparallels(np.arange(-25, 56, 5), labels=[1, 0, 0, 0], fontsize=9, color='black', linewidth=0.5)
            for lat, items in parallels.items():
                for item in items:
                    if isinstance(item, list):
                        for subitem in item:
                            if hasattr(subitem, 'set_linestyle'): subitem.set_linestyle(':')
                    elif hasattr(item, 'set_linestyle'): item.set_linestyle(':')
                
            meridians = m_g.drawmeridians(np.arange(-140, -29, 5), labels=[0, 0, 0, 1], fontsize=9, color='black', linewidth=0.5, rotation=45)
            for lon, items in meridians.items():
                for item in items:
                    if isinstance(item, list):
                        for subitem in item:
                            if hasattr(subitem, 'set_linestyle'): subitem.set_linestyle(':')
                    elif hasattr(item, 'set_linestyle'): item.set_linestyle(':')
            
            puntos_por_seccion = {k: [] for k in colors_dict.keys()}
            for case in cases:
                if 'header' in case:
                    hdr = case['header'].split()[0]
                    if hdr in puntos_por_seccion:
                        for s in case['sections']:
                            if s.get('n_line') and s.get('coordinates'):
                                # CORRECCIÓN: Dividir coordenadas entre 10
                                lat_v = int(s['n_line'][:-1])/10.0 if s['n_line'].endswith('N') else -int(s['n_line'][:-1])/10.0
                                lons_v = [-int(lon[:-1])/10.0 for lon in s['coordinates'].split() if lon.endswith('W')]
                                for lon_v in lons_v:
                                    puntos_por_seccion[hdr].append((lon_v, lat_v))
            
            for hdr, pts in puntos_por_seccion.items():
                if pts:
                    lons_plot, lats_plot = zip(*pts)
                    x_p, y_p = m_g(list(lons_plot), list(lats_plot))
                    m_g.scatter(x_p, y_p, color=colors_dict[hdr], label=hdr, s=35, edgecolor='none', zorder=5)
            
            ax_g.legend(title="Sections", loc="upper right", fontsize=9, title_fontsize=10)
            ax_g.set_title("World map", fontsize=16, pad=15, weight='bold')
            st.pyplot(fig_g)
            plt.close(fig_g)

        with tab_zooms:
            for case in cases:
                if 'header' in case and len(case['sections']) > 0:
                    hdr = case['header'].split()[0]
                    st.markdown(f"### 📊 Reporte Regional de la Sección: {hdr}")
                    
                    fig_f450, a_f450 = plt.subplots(figsize=(10, 6)) 
                    plot_tab4(a_f450, fig_f450, case, 'f450', f"Análisis Térmico Regional Nivel F450 - {hdr}")
                    st.pyplot(fig_f450)
                    plt.close(fig_f450)
                    st.markdown("---")

    # -------------------------------------------------------------------------
    # MODO 5: TASA DE ROTACIÓN (DIFERENCIAS FINITAS)
    # -------------------------------------------------------------------------
    elif opcion_menu == "🌀 Tasa de Rotación (Diferencias Finitas)":
        import math
        
        st.title("Análisis Dinámico: Tasa de Rotación ($\zeta$)")
        st.markdown(
            """
            Este módulo calcula la **Tasa de Rotación** ($\zeta$) del viento utilizando el esquema de 
            **Diferencias Finitas Centradas** a partir de las componentes vectoriales $u$ y $v$:
            $$\zeta = \\frac{\partial v}{\partial x} - \\frac{\partial u}{\partial y}$$
            """
        )

        def plot_tab5(fig, f450_data, title, n_lines, coords):
            if not coords or len(coords) == 0 or not n_lines:
                return

            try:
                # CORRECCIÓN: Dividir longitud entre 10
                longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
            except Exception:
                return

            if len(longitudes) == 0:
                return
                
            f450_clean = [[item.replace('M', '-') for item in sublist.split()] for sublist in f450_data]
            
            n_values = sorted([l for l in n_lines if l[-1] == 'N'], key=lambda x: int(x[:-1]))
            s_values = sorted([l for l in n_lines if l[-1] == 'S'], key=lambda x: int(x[:-1]), reverse=True)
            sorted_lines = n_values + s_values
            sorted_idx = [n_lines.index(v) for v in sorted_lines]

            ax = fig.add_subplot(1, 1, 1) 
            rows, cols = len(sorted_lines), len(longitudes)
            U_matrix = np.zeros((rows, cols))
            V_matrix = np.zeros((rows, cols))
            
            for i in range(rows):
                if i < len(sorted_idx):
                    orig_i = sorted_idx[i]
                    for j in range(cols):
                        if orig_i < len(f450_clean) and j < len(f450_clean[orig_i]):
                            val = f450_clean[orig_i][j]
                            if len(val) >= 6:
                                d_val, dash_idx = val[:3], val.find('-')
                                v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                                u_c, v_c = calculate_uv(int(d_val), int(v_val) if v_val else 0)
                                U_matrix[i, j] = u_c
                                V_matrix[i, j] = v_c

            # --- INCORPORACIÓN DE CÁLCULO FÍSICO REAL ---
            delta_x_grados, delta_y_grados = 5, 5
            zeta_matrix = np.zeros((rows, cols))
            mask_puntos_internos = np.zeros((rows, cols), dtype=bool)

            if rows >= 3 and cols >= 3:
                for i in range(1, rows - 1):
                    # 1. Corrección esférica y conversión a millas náuticas (nm)
                    latitud_actual = int(sorted_lines[i][:-1]) / 10.0
                    cos_lat = math.cos(math.radians(latitud_actual))
                    
                    dy_nm = delta_y_grados * 60 
                    dx_nm = delta_x_grados * 60 * cos_lat 
                    
                    for j in range(1, cols - 1):
                        # 2. Diferencias finitas usando distancias reales
                        du_dy = (U_matrix[i + 1, j] - U_matrix[i - 1, j]) / (2 * dy_nm)
                        dv_dx = (V_matrix[i, j + 1] - V_matrix[i, j - 1]) / (2 * dx_nm)
                        
                        # 3. Cálculo de la Vorticidad
                        zeta_matrix[i, j] = dv_dx - du_dy
                        mask_puntos_internos[i, j] = True
            # ---------------------------------------------

            ax.set_xticks(range(cols))
            ax.set_xticklabels([f"{lon}°W" for lon in longitudes])
            ax.xaxis.tick_top()
            ax.tick_params(axis='x', pad=12, labelsize=10)
            # Etiquetas corregidas para mostrar "45.0"
            ax.set_yticks(range(rows))
            ax.set_yticklabels([f"{int(l[:-1])/10.0}°{l[-1]}" for l in sorted_lines])
            ax.set_title("Vorticidad Relativa ($\zeta$) en F450", pad=25, weight='bold', fontsize=14)
            ax.grid(True, linestyle='--', alpha=0.4)

            for i in range(rows):
                for j in range(cols):
                    if mask_puntos_internos[i, j]:
                        ax.plot(j, i, 'go', markersize=8)
                        val_zeta = zeta_matrix[i, j]
                        color_txt = 'firebrick' if val_zeta >= 0 else 'navy'
                        # Etiqueta actualizada para reflejar precisión de unidad real
                        ax.text(j, i + 0.2, f"$\zeta$={val_zeta:.3f}", ha='center', fontsize=9, weight='bold', color=color_txt)
                    else:
                        ax.plot(j, i, 'o', color='lightgray', markersize=6)
                        ax.text(j, i + 0.2, "Borde", ha='center', fontsize=8, color='gray', style='italic')

            ax.set_xlim(-0.5, cols - 0.5)
            ax.set_ylim(-0.6, rows - 0.2)
            fig.suptitle(title, fontsize=18, weight='bold')

        for case in cases:
            if 'header' in case:
                header = case['header'].split()[0]
                f450 = [s['f450'] for s in case['sections'] if s['f450']]
                n_lines = [s['n_line'] for s in case['sections'] if s['n_line']]
                coords = [s['coordinates'] for s in case['sections'] if s['coordinates']]
                if f450:
                    fig = plt.figure(figsize=(10, 7))
                    plot_tab5(fig, f450, f"Análisis Dinámico de Vorticidad - {header}", n_lines, coords)
                    st.pyplot(fig)
                    plt.close(fig)
                    st.markdown("---")
        
        st.markdown("---")
        st.subheader("📋 Registro Tabular de la Tasa de Rotación")
        st.markdown(
            "Consolidado de las tasas de rotación calculadas mediante diferencias finitas "
            "centradas para el nivel F450. Los datos pueden ser exportados para análisis externo."
        )
        
        if not df_global.empty:
            # Mostrar la tabla interactiva
            st.dataframe(df_global, use_container_width=True)
            # Botón de exportación para la Tasa de Rotación
            csv_rot = df_global.to_csv(index=False).encode('utf-8')
            
            st.download_button(
                label="📥 Exportar Resultados a CSV/Excel",
                data=csv_rot,
                file_name='tasa_de_rotacion_f450.csv',
                mime='text/csv',
            )
        else:
            st.warning("No se pudieron calcular las tasas de rotación con los datos proporcionados.")

    # -------------------------------------------------------------------------
    # MODO 6: ESTADÍSTICAS COMPARATIVAS
    # -------------------------------------------------------------------------
    elif opcion_menu == "📈 Estadísticas Comparativas Globales":
        st.title("Análisis Estadístico Comparativo - Datos WINTEM")
        st.markdown("Estadísticas descriptivas de las condiciones atmosféricas en el nivel F450 por región geográfica.")
        
        # Construir un DataFrame general consolidando todas las secciones
        stats_data = []
        for case in cases:
            if 'header' not in case: continue
            hdr = case['header'].split()[0]
            dt = [s['f450'] for s in case['sections'] if s.get('f450')]
            nl = [s['n_line'] for s in case['sections'] if s.get('n_line')]
            cr = [s['coordinates'] for s in case['sections'] if s.get('coordinates')]
            
            for i in range(min(len(nl), len(cr), len(dt))):
                lat_val = int(nl[i][:-1]) / 10.0 * (1 if nl[i].endswith('N') else -1)
                longs = cr[i].split()
                vientos_temp = dt[i].split()
                
                for j, lon_str in enumerate(longs):
                    if j < len(vientos_temp):
                        lon_val = -int(lon_str[:-1])/10.0 if lon_str.endswith('W') else int(lon_str[:-1])/10.0
                        val_crudo = vientos_temp[j].replace('M', '-')
                        temp = extract_temperature(vientos_temp[j]) 
                        
                        v_val = 0
                        if len(val_crudo) >= 6:
                            dash_idx = val_crudo.find('-')
                            v_str = val_crudo[3:dash_idx] if dash_idx != -1 else val_crudo[3:]
                            try:
                                v_val = int(v_str) if v_str else 0
                            except ValueError:
                                v_val = 0
                                
                        if temp is not None:
                            stats_data.append({
                                "Región (Código)": hdr,
                                "Latitud": lat_val,
                                "Longitud": lon_val,
                                "Temperatura (°C)": temp,
                                "Viento (nudos)": v_val
                            })
                            
        if len(stats_data) > 0:
            df_stats = pd.DataFrame(stats_data)
            
            st.subheader("Métricas Globales")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Muestras Analizadas", len(df_stats))
            col2.metric("Temp. Promedio", f"{df_stats['Temperatura (°C)'].mean():.1f} °C")
            col3.metric("Temp. Mínima Abs.", f"{df_stats['Temperatura (°C)'].min()} °C")
            col4.metric("Viento Máx. Registrado", f"{df_stats['Viento (nudos)'].max()} kt")
            
            st.markdown("---")
            
            st.subheader("Resumen Analítico por Región")
            df_grouped = df_stats.groupby('Región (Código)').agg(
                Puntos_Malla=('Región (Código)', 'count'),
                Temp_Media_C=('Temperatura (°C)', 'mean'),
                Temp_Min_C=('Temperatura (°C)', 'min'),
                Viento_Medio_kt=('Viento (nudos)', 'mean'),
                Viento_Max_kt=('Viento (nudos)', 'max')
            ).round(2).reset_index()
            
            st.dataframe(df_grouped, use_container_width=True)
            
            # --- AQUÍ VA EL BOTÓN DE DESCARGA DEL MODO 6 ---
            csv_stats = df_grouped.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar Resumen (CSV)",
                data=csv_stats,
                file_name='estadisticas_wintem_f450.csv',
                mime='text/csv',
            )
            
            st.markdown("<br>", unsafe_allow_html=True)
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                st.markdown("**Temperatura Media por Región (°C)**")
                fig_t, ax_t = plt.subplots(figsize=(6, 4))
                colores_t = [colors_dict.get(r, '#333333') for r in df_grouped['Región (Código)']]
                ax_t.bar(df_grouped['Región (Código)'], df_grouped['Temp_Media_C'], color=colores_t, alpha=0.8)
                ax_t.set_ylabel("Temperatura Media (°C)")
                ax_t.grid(axis='y', linestyle='--', alpha=0.5)
                plt.xticks(rotation=45)
                st.pyplot(fig_t)
                plt.close(fig_t)
                
            with col_chart2:
                st.markdown("**Velocidad Máxima del Viento por Región (kt)**")
                fig_v, ax_v = plt.subplots(figsize=(6, 4))
                ax_v.bar(df_grouped['Región (Código)'], df_grouped['Viento_Max_kt'], color='#4B5569', edgecolor='black', alpha=0.8)
                ax_v.set_ylabel("Velocidad Máxima (Nudos)")
                ax_v.grid(axis='y', linestyle='--', alpha=0.5)
                plt.xticks(rotation=45)
                st.pyplot(fig_v)
                plt.close(fig_v)
                
        else:
            st.warning("⚠️ No se encontraron datos válidos de Temperatura y Viento para generar las estadísticas.")
