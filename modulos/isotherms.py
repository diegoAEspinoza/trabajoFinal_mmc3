import streamlit as st
import matplotlib.pyplot as plt
from mpl_toolkits.basemap import Basemap
from scipy.interpolate import griddata
import numpy as np
import utils
import config

def render(cases, nivel_seleccionado):
    # Forzar backend seguro para no interferir con hilos del servidor
    plt.switch_backend('Agg')
    
    st.header(f"Mapas Globales de Isotermas Continentales — Nivel {nivel_seleccionado}")
    st.markdown("---")
    
    st.subheader(f"Análisis Térmico del Nivel {nivel_seleccionado}")
    
    # 1. CONSTRUCCIÓN DE LA FUNCIÓN INTERNA DE GRAFICACIÓN (ADAPTADA A MULTI-NIVEL)
    def plot_isotherms_map(fig, ax, cases, flight_level, title):
        # Configurar la proyección del mapa (Millers / Continente Americano extendido)
        m = Basemap(projection='mill', llcrnrlat=-35, urcrnrlat=60, llcrnrlon=-140, urcrnrlon=-25, resolution='c', ax=ax)
        m.drawcoastlines()
        m.drawmapboundary(fill_color='aqua')
        m.fillcontinents(color='lightgray', lake_color='aqua')

        all_lon, all_lat, all_temp = [], [], []
        
        # Recorrer todos los casos para consolidar la nube de puntos geográficos
        for idx, case in enumerate(cases):
            if 'header' not in case:
                continue
            hdr = case['header'].split()[0]
            
            # Filtrar secciones que contengan el nivel seleccionado
            dt = [s['levels'][flight_level] for s in case['sections'] if flight_level in s['levels']]
            nl = [s['n_line'] for s in case['sections'] if flight_level in s['levels']]
            cr = [s['coordinates'] for s in case['sections'] if flight_level in s['levels']]
            
            for i in range(min(len(nl), len(cr), len(dt))):
                longs = cr[i].split()
                
                # Conversión física y división entre 10 de la Latitud
                lat_val = int(nl[i][:-1]) / 10.0
                if not nl[i].endswith('N'): 
                    lat_val = -lat_val
                    
                tmps = [utils.extract_temperature(t) for t in dt[i].split()]
                
                for j, tmp in enumerate(tmps):
                    if tmp is not None and j < len(longs):
                        # Conversión física y división entre 10 de la Longitud
                        lon_val = -int(longs[j][:-1]) / 10.0
                        all_lon.append(lon_val)
                        all_lat.append(lat_val)
                        all_temp.append(tmp)
                        
                        # Dibujar el punto de la malla en el mapa base
                        x, y = m(lon_val, lat_val)
                        ax.plot(x, y, 'o', color=config.COLORS_LIST[idx % len(config.COLORS_LIST)], 
                                label=hdr if i == 0 and j == 0 else "")

        # Dibujar etiquetas de ejes (Paralelos y Meridianos manuales para Basemap en 'mill')
        for lat in np.arange(-25, 51, 5):
            x, y = m(-141, lat)
            ax.text(x, y, f'{abs(lat)}°N' if lat > 0 else f'{abs(lat)}°S', fontsize=9, ha='right', va='center')
        for lon in np.arange(-130, -34, 5):
            x, y = m(lon, -36)
            ax.text(x, y, f'{abs(lon)}°W', fontsize=9, ha='center', va='top', rotation=45)

        # 2. INTERPOLACIÓN ESPACIAL Y CONTORNOS TRIDIMENSIONALES (CONTOURF)
        if len(all_lon) > 3:
            xi, yi = np.meshgrid(np.linspace(-140, -25, 300), np.linspace(-35, 60, 300))
            zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='linear')
            
            # Reintento por vecindad si falla la interpolación lineal por dispersión
            if np.isnan(zi).all():
                zi = griddata((all_lon, all_lat), all_temp, (xi, yi), method='nearest')
            
            levels = np.arange(np.min(all_temp), np.max(all_temp)+2, 2)
            if len(levels) < 2:
                levels = [np.min(all_temp)-1, np.min(all_temp)+1]
                
            # Renderizado de capas térmicas de color con transparencia alpha=0.6
            cf = m.contourf(xi, yi, zi, levels=levels, cmap='coolwarm', latlon=True, alpha=0.6)
            cs = m.contour(xi, yi, zi, levels=levels, colors='k', linewidths=0.5, latlon=True)
            ax.clabel(cs, inline=True, fontsize=8, fmt='%d')
            fig.colorbar(cf, ax=ax, orientation='vertical', label='Temperatura (°C)', pad=0.02)
            
        # Limpieza de duplicados en leyendas
        handles, labels = ax.get_legend_handles_labels()
        by_lbl = dict(zip(labels, handles))
        ax.legend(by_lbl.values(), by_lbl.keys(), loc='upper right', title="Secciones")
        ax.set_title(title, fontsize=16, weight='bold', pad=15)

    # 3. EJECUCIÓN Y RENDERIZADO EN STREAMLIT
    fig2, ax2 = plt.subplots(figsize=(15, 7.5))
    
    # Intentar graficar controlando excepciones de estructura dispersa
    try:
        plot_isotherms_map(fig2, ax2, cases, nivel_seleccionado, f"Distribución de Isotermas Globales — Nivel {nivel_seleccionado}")
        st.pyplot(fig2)
    except Exception as e:
        st.error(f"Error al interpolar la malla térmica para el nivel {nivel_seleccionado}: {e}")
    finally:
        plt.close(fig2)