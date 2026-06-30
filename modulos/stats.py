import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import utils

def render(cases, nivel_seleccionado):
    # Forzar backend seguro para hilos del servidor
    plt.switch_backend('Agg')
    
    st.header(f"Estadísticas Comparativas Globales — Nivel {nivel_seleccionado}")
    st.markdown(f"Estadísticas descriptivas consolidadas de las condiciones atmosféricas en la altitud **{nivel_seleccionado}** por región geográfica.")
    st.markdown("---")
    
    # 1. CONSOLIDACIÓN DE DATOS DE TODAS LAS REGIONES EN UN DATAFRAME
    stats_data = []
    for case in cases:
        if 'header' not in case: 
            continue
        hdr = case['header'].split()[0]
        
        # Filtrar solo secciones que tengan el nivel seleccionado
        dt = [s['levels'][nivel_seleccionado] for s in case['sections'] if nivel_seleccionado in s['levels']]
        nl = [s['n_line'] for s in case['sections'] if nivel_seleccionado in s['levels']]
        cr = [s['coordinates'] for s in case['sections'] if nivel_seleccionado in s['levels']]
        
        for i in range(min(len(nl), len(cr), len(dt))):
            lat_val = int(nl[i][:-1]) / 10.0 * (1 if nl[i].endswith('N') else -1)
            longs = cr[i].split()
            vientos_temp = dt[i].split()
            
            for j, lon_str in enumerate(longs):
                if j < len(vientos_temp):
                    lon_val = -int(lon_str[:-1])/10.0 if lon_str.endswith('W') else int(lon_str[:-1])/10.0
                    val_crudo = vientos_temp[j].replace('M', '-')
                    temp = utils.extract_temperature(vientos_temp[j]) 
                    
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
                        
    # 2. CÁLCULO DE MÉTRICAS Y RENDERIZADO INTERFICIAL
    if len(stats_data) > 0:
        df_stats = pd.DataFrame(stats_data)
        
        st.subheader("Métricas Globales de la Atmósfera")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Muestras Analizadas", f"{len(df_stats)} puntos")
        col2.metric("Temp. Promedio", f"{df_stats['Temperatura (°C)'].mean():.1f} °C")
        col3.metric("Temp. Mínima Abs.", f"{df_stats['Temperatura (°C)'].min()} °C")
        col4.metric("Viento Máx. Registrado", f"{df_stats['Viento (nudos)'].max()} kt")
        
        st.markdown("---")
        
        # Resumen analítico agrupado por región técnica
        st.subheader(" Resumen Analítico por Región")
        df_grouped = df_stats.groupby('Región (Código)').agg(
            Puntos_Malla=('Región (Código)', 'count'),
            Temp_Media_C=('Temperatura (°C)', 'mean'),
            Temp_Min_C=('Temperatura (°C)', 'min'),
            Viento_Medio_kt=('Viento (nudos)', 'mean'),
            Viento_Max_kt=('Viento (nudos)', 'max')
        ).round(2).reset_index()
        
        st.dataframe(df_grouped, width='stretch')
        
        # Botón para descargar el resumen resumido por región
        csv_stats = df_grouped.to_csv(index=False).encode('utf-8')
        st.download_button(
            label=f"Descargar Resumen Estadístico ({nivel_seleccionado}) en CSV",
            data=csv_stats,
            file_name=f'estadisticas_wintem_{nivel_seleccionado}.csv',
            mime='text/csv',
        )
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # 3. GENERACIÓN DE GRÁFICOS COMPARATIVOS
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.markdown(f"**Temperatura Media por Región (°C) en {nivel_seleccionado}**")
            fig_t, ax_t = plt.subplots(figsize=(6, 4))
            
            # Intentar usar colores sobrios y elegantes
            ax_t.bar(df_grouped['Región (Código)'], df_grouped['Temp_Media_C'], color='#4a90e2', alpha=0.85, edgecolor='black')
            ax_t.set_ylabel("Temperatura Media (°C)")
            ax_t.grid(axis='y', linestyle='--', alpha=0.5)
            plt.xticks(rotation=45)
            st.pyplot(fig_t)
            plt.close(fig_t)
            
        with col_chart2:
            st.markdown(f"**Velocidad Máxima del Viento por Región (kt) en {nivel_seleccionado}**")
            fig_v, ax_v = plt.subplots(figsize=(6, 4))
            ax_v.bar(df_grouped['Región (Código)'], df_grouped['Viento_Max_kt'], color='#4b5569', alpha=0.85, edgecolor='black')
            ax_v.set_ylabel("Velocidad Máxima (Nudos)")
            ax_v.grid(axis='y', linestyle='--', alpha=0.5)
            plt.xticks(rotation=45)
            st.pyplot(fig_v)
            plt.close(fig_v)
            
    else:
        st.warning(f"No se encontraron datos válidos de Temperatura y Viento para generar estadísticas en el nivel {nivel_seleccionado}.")