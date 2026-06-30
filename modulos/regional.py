import streamlit as st
import matplotlib.pyplot as plt
from mpl_toolkits.basemap import Basemap
from scipy.interpolate import griddata
from mpl_toolkits.axes_grid1 import make_axes_locatable
import numpy as np
import config
import utils

def render(cases, nivel_seleccionado):
    plt.switch_backend('Agg')
    
    st.header(f"Mapas de Distribución y Análisis Regional — Nivel {nivel_seleccionado}")
    st.markdown("---")
    
    # ----- CONTROLES DE VISUALIZACIÓN (añadidos) -----
    with st.expander("Opciones de visualización", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            factor_tamano = st.slider(
                "Factor de tamaño de flechas de viento",
                min_value=0.5, max_value=3.0, value=1.0, step=0.1,
                help="1.0 = la flecha más larga mide ~5° (espaciado de malla). Aumenta para flechas más grandes."
            )
            tamano_punto = st.slider(
                "Tamaño de los puntos (marcadores)",
                min_value=2, max_value=20, value=6, step=1,
                help="Tamaño en puntos del marcador (símbolo 'ro')."
            )
        with col2:
            mostrar_temp = st.checkbox(
                "Mostrar temperatura en los puntos",
                value=True,
                help="Muestra el valor de temperatura (°C) encima de cada punto en los zooms."
            )
            # Opcional: se puede agregar control para grosor de flecha, pero lo dejamos fijo.
    
    st.markdown("---")
    
    # Función auxiliar para extraer datos de una sección (incluye u, v)
    def _extract_section_data(flight_level, section):
        if flight_level not in section['levels']:
            return [], [], [], [], [], [], []
        
        n_line = section['n_line']
        coords_str = section['coordinates']
        data_str = section['levels'][flight_level]
        
        lat_val = int(n_line[:-1]) / 10.0
        if not n_line.endswith('N'):
            lat_val = -lat_val
        
        lon_strs = coords_str.split()
        lons = []
        for lon_str in lon_strs:
            if lon_str.endswith('W'):
                lons.append(-int(lon_str[:-1]) / 10.0)
            elif lon_str.endswith('E'):
                lons.append(int(lon_str[:-1]) / 10.0)
        
        values = data_str.split()
        lats, temps, dirs, speeds, us, vs = [], [], [], [], [], []
        
        for j, val in enumerate(values):
            if j >= len(lons):
                break
            temp = utils.extract_temperature(val)
            clean = val.replace('M', '-')
            if len(clean) >= 6:
                d_str = clean[:3]
                dash_idx = clean.find('-')
                v_str = clean[3:dash_idx] if dash_idx != -1 else clean[3:]
                try:
                    d_int = int(d_str)
                    v_int = int(v_str) if v_str else 0
                    u, v = utils.calculate_uv(d_int, v_int)
                except ValueError:
                    d_int, v_int, u, v = 0, 0, 0, 0
            else:
                d_int, v_int, u, v = 0, 0, 0, 0
            
            lats.append(lat_val)
            temps.append(temp)
            dirs.append(d_int)
            speeds.append(v_int)
            us.append(u)
            vs.append(v)
        
        return lons, lats, temps, dirs, speeds, us, vs

    # Función para calcular la escala del quiver (por región o global)
    def calcular_escala(us, vs, espaciado_grados=5.0, factor=factor_tamano):
        mags = np.sqrt(np.array(us)**2 + np.array(vs)**2)
        max_mag = mags.max() if len(mags) > 0 else 1.0
        
        max_len_grados = espaciado_grados * factor
        if max_len_grados <= 0:
            return 50 
        
        return max_mag / max_len_grados

    # 1. FUNCIÓN INTERNA PARA LOS ZOOMS REGIONALES (con vectores y temperatura)
    # 1. FUNCIÓN INTERNA PARA LOS ZOOMS REGIONALES (con vectores y temperatura)
    def plot_regional_zoom(ax, fig, case, flight_level, title):
        # Extraer datos de todas las secciones del caso
        all_lon, all_lat, all_temp, all_u, all_v = [], [], [], [], []
        hdr = case['header'].split()[0]
        
        for sec in case['sections']:
            lons, lats, temps, _, _, us, vs = _extract_section_data(flight_level, sec)
            all_lon.extend(lons)
            all_lat.extend(lats)
            all_temp.extend(temps)
            all_u.extend(us)
            all_v.extend(vs)
        
        if not all_lon:
            ax.text(0.5, 0.5, f"Sin datos en {hdr} para {flight_level}", ha='center', va='center',
                    transform=ax.transAxes, color='red', weight='bold')
            ax.set_axis_off()
            return

        # Límites dinámicos con un margen de 2°
        margen = 2.0
        ll_lat = max(-89, min(all_lat) - margen)
        ur_lat = min(89, max(all_lat) + margen)
        ll_lon = max(-179, min(all_lon) - margen)
        ur_lon = min(179, max(all_lon) + margen)
        if ll_lat >= ur_lat: ur_lat = ll_lat + 2
        if ll_lon >= ur_lon: ur_lon = ll_lon + 2

        # Crear mapa con proyección 'mill'
        m = Basemap(projection='mill', llcrnrlat=ll_lat, urcrnrlat=ur_lat,
                    llcrnrlon=ll_lon, urcrnrlon=ur_lon, resolution='c', ax=ax)
        m.drawcoastlines()
        m.drawmapboundary(fill_color='aqua')
        m.fillcontinents(color='lightgray', lake_color='aqua')

        # Dibujar paralelos y meridianos
        lat_range = ur_lat - ll_lat
        lon_range = ur_lon - ll_lon
        lat_step = 5 if lat_range > 20 else (2 if lat_range > 10 else 1)
        lon_step = 5 if lon_range > 20 else (2 if lon_range > 10 else 1)
        
        parallels = m.drawparallels(
            np.arange(np.floor(ll_lat), np.ceil(ur_lat) + lat_step, lat_step),
            labels=[True, False, False, False],
            fontsize=9, color='gray', linewidth=0.5, dashes=[2,2]
        )
        meridians = m.drawmeridians(
            np.arange(np.floor(ll_lon), np.ceil(ur_lon) + lon_step, lon_step),
            labels=[False, False, False, True],
            fontsize=9, color='gray', linewidth=0.5, dashes=[2,2], rotation=30
        )

        # Convertir a arrays de numpy para trabajar de forma vectorizada
        all_lon = np.array(all_lon)
        all_lat = np.array(all_lat)
        all_u = np.array(all_u)
        all_v = np.array(all_v)
        
        # Proyectar todas las coordenadas de los puntos a la vez
        x_p, y_p = m(all_lon, all_lat)

        # Dibujar vectores de viento de forma segura en proyección 'mill'
        if len(all_u) > 0:
            # En Matplotlib quiver puro, un valor de scale menor hace las flechas más grandes.
            # Usamos una base de 300 (adecuada para el tamaño del mapa) y la dividimos por el factor_tamano.
            quiver_scale = 300.0 / factor_tamano
            
            m.quiver(x_p, y_p, all_u, all_v, scale=quiver_scale,
                     color='black', width=0.005, headwidth=2, headlength=2, alpha=0.7, zorder=3)

        # Dibujar los marcadores de puntos y sus textos de temperatura
        for x, y, lon, lat, temp in zip(x_p, y_p, all_lon, all_lat, all_temp):
            # Punto (marcador rojo)
            ax.plot(x, y, 'ro', markersize=tamano_punto, zorder=4)
            
            if mostrar_temp and temp is not None:
                offset_lat = (ur_lat - ll_lat) * 0.02  # 2% del rango de latitud como margen hacia arriba
                x_text, y_text = m(lon, lat + offset_lat)
                ax.text(x_text, y_text, f"{temp}°C", fontsize=8, ha='center', va='bottom',
                        color='black', weight='bold', zorder=5, 
                        bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.6))

        # Contorno e interpolación de temperaturas (Isotermas)
        if len(all_lon) >= 3:
            try:
                xi, yi = np.meshgrid(np.linspace(ll_lon, ur_lon, 300),
                                     np.linspace(ll_lat, ur_lat, 300))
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
                fig.colorbar(cf, cax=cax, orientation='vertical', label='Temperatura (°C)')
            except Exception:
                ax.text(0.5, 0.1, "Grilla insuficiente\nsin isotermas", ha='center', va='center',
                        transform=ax.transAxes, color='darkred', fontsize=9)
        
        ax.set_title(title, fontsize=15, pad=20)

    # 2. PESTAÑA VISTA GENERAL (MALLADO COMPLETO + VECTORES)
    tab_general, tab_zooms = st.tabs([
        "Vista General del Mallado (Puntos y Vectores)", 
        "Zooms Individuales por Código"
    ])

    with tab_general:
        st.markdown("### Ubicación Geográfica de los Puntos de Malla y Vientos")
        # (Código de la vista general sin cambios, solo se usa el tamaño de punto)
        
        fig_g, ax_g = plt.subplots(figsize=(11, 10))
        ax_g.set_facecolor('#00ffff')
        
        m_g = Basemap(projection='cyl', llcrnrlat=-30, urcrnrlat=60,
                      llcrnrlon=-145, urcrnrlon=-30, resolution='l', ax=ax_g)
        m_g.drawcoastlines(color='black', linewidth=0.8)
        m_g.drawcountries(color='black', linewidth=0.5)
        m_g.fillcontinents(color='#ff7f50', lake_color='#00ffff')
        
        # Paralelos y meridianos
        parallels = m_g.drawparallels(np.arange(-25, 56, 5), labels=[1,0,0,0], fontsize=9, color='black', linewidth=0.5)
        for lat, items in parallels.items():
            for item in items:
                if isinstance(item, list):
                    for subitem in item:
                        if hasattr(subitem, 'set_linestyle'): subitem.set_linestyle(':')
                elif hasattr(item, 'set_linestyle'): item.set_linestyle(':')
        meridians = m_g.drawmeridians(np.arange(-140, -29, 5), labels=[0,0,0,1], fontsize=9, color='black', linewidth=0.5, rotation=45)
        for lon, items in meridians.items():
            for item in items:
                if isinstance(item, list):
                    for subitem in item:
                        if hasattr(subitem, 'set_linestyle'): subitem.set_linestyle(':')
                elif hasattr(item, 'set_linestyle'): item.set_linestyle(':')

        # Recolectar todas las componentes u, v para escala global
        all_us_global, all_vs_global = [], []
        for case in cases:
            if 'header' not in case:
                continue
            for sec in case['sections']:
                _, _, _, _, _, us, vs = _extract_section_data(nivel_seleccionado, sec)
                all_us_global.extend(us)
                all_vs_global.extend(vs)
        scale_global = calcular_escala(all_us_global, all_vs_global, espaciado_grados=5.0, factor=factor_tamano)

        # Dibujar por caso
        for idx, case in enumerate(cases):
            if 'header' not in case:
                continue
            hdr = case['header'].split()[0]
            color_seguro = config.obtener_color_region(hdr, idx)
            
            lons_all, lats_all, _, _, _, us_all, vs_all = [], [], [], [], [], [], []
            for sec in case['sections']:
                lons, lats, _, _, _, us, vs = _extract_section_data(nivel_seleccionado, sec)
                lons_all.extend(lons)
                lats_all.extend(lats)
                us_all.extend(us)
                vs_all.extend(vs)
            
            if lons_all:
                x_p, y_p = m_g(lons_all, lats_all)
                # Puntos de malla (usamos el tamaño controlado por el slider)
                m_g.scatter(x_p, y_p, color=color_seguro, label=hdr, s=tamano_punto*5, edgecolor='none', zorder=5)
                # Vectores
                for x, y, u, v in zip(x_p, y_p, us_all, vs_all):
                    if abs(u) > 0.1 or abs(v) > 0.1:
                        ax_g.quiver(x, y, u, v, scale=scale_global, scale_units='xy', angles='xy',
                                    color='black', width=0.003, headwidth=2, headlength=2, alpha=0.5, zorder=4)
        
        ax_g.legend(title="Secciones", loc="upper right", fontsize=9, title_fontsize=10)
        ax_g.set_title(f"Distribución Espacial de Reportes y Vientos — Nivel {nivel_seleccionado}", fontsize=16, pad=15, weight='bold')
        st.pyplot(fig_g)
        plt.close(fig_g)

    # 3. PESTAÑA DE ZOOMS POR CÓDIGO REGIONAL
    with tab_zooms:
        for case in cases:
            if 'header' in case and len(case['sections']) > 0:
                hdr = case['header'].split()[0]
                if any(nivel_seleccionado in s['levels'] for s in case['sections']):
                    st.markdown(f"### Reporte Regional de la Sección: `{hdr}`")
                    fig_zoom, ax_zoom = plt.subplots(figsize=(10, 6)) 
                    plot_regional_zoom(ax_zoom, fig_zoom, case, nivel_seleccionado,
                                       f"Análisis Térmico y Vientos — Nivel {nivel_seleccionado} — {hdr}")
                    st.pyplot(fig_zoom)
                    plt.close(fig_zoom)
                    st.markdown("---")