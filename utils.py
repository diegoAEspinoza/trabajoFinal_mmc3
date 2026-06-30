import re
import math
import numpy as np
import pandas as pd
import streamlit as st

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

@st.cache_data
def process_uploaded_file(uploaded_file):
    """Parsea el archivo WINTEM txt y detecta dinámicamente los niveles de vuelo."""
    if uploaded_file is None:
        return [], []
        
    level_pattern = re.compile(r'^(F\d{3})\s+(.*)')
    header_pattern = re.compile(r'^FB[A-Z]{2}\d{2} KWBC \d{6}')
    coordinates = ""
    cases = []
    current_case = None
    
    # Usamos un conjunto (set) para guardar los niveles únicos encontrados
    niveles_encontrados = set()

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
            current_case["sections"].append({
                "n_line": line.split()[0], 
                "coordinates": coordinates, 
                "levels": {}
            })
        else:
            level_match = level_pattern.search(line)
            if level_match and current_case and current_case["sections"]:
                lvl_name = level_match.group(1) # Ej: "F450"
                lvl_data = level_match.group(2).strip()
                
                current_case["sections"][-1]["levels"][lvl_name] = lvl_data
                niveles_encontrados.add(lvl_name) # Registrar el nivel detectado
                
    if current_case:
        cases.append(current_case)
        
    # Retornamos los casos y la lista de niveles ordenados de mayor a menor altitud
    lista_niveles = sorted(list(niveles_encontrados), reverse=True)
    return cases, lista_niveles

def compute_global_rotation_dataframe(cases, flight_level):
    """Pre-calcula la tasa de rotación aplicando la física al nivel seleccionado."""
    records = []
    for case in cases:
        if 'header' not in case:
            continue
        header = case['header'].split()[0]
        
        # Filtrar datos asegurando que el nivel elegido exista en la sección
        data_list = [s['levels'][flight_level] for s in case['sections'] if flight_level in s['levels']]
        n_lines = [s['n_line'] for s in case['sections'] if flight_level in s['levels']]
        coords = [s['coordinates'] for s in case['sections'] if flight_level in s['levels']]
        
        if not data_list or not coords or not n_lines:
            continue
            
        try:
            longitudes = [int(lon[:-1])/10.0 for lon in coords[0].split() if lon.endswith('W')]
        except Exception:
            continue
            
        if len(longitudes) == 0:
            continue
            
        clean_data = [[item.replace('M', '-') for item in sublist.split()] for sublist in data_list]
        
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
                    if orig_i < len(clean_data) and j < len(clean_data[orig_i]):
                        val = clean_data[orig_i][j]
                        if len(val) >= 6:
                            d_val, dash_idx = val[:3], val.find('-')
                            v_val = val[3:dash_idx] if dash_idx != -1 else val[3:]
                            u_c, v_c = calculate_uv(int(d_val), int(v_val) if v_val else 0)
                            U_matrix[i, j] = u_c
                            V_matrix[i, j] = v_c
                            
        delta_x_grados, delta_y_grados = 5, 5
        if rows >= 3 and cols >= 3:
            for i in range(1, rows - 1):
                latitud_actual = int(sorted_lines[i][:-1]) / 10.0
                cos_lat = math.cos(math.radians(latitud_actual))
                
                dy_nm = delta_y_grados * 60 
                dx_nm = delta_x_grados * 60 * cos_lat 
                
                for j in range(1, cols - 1):
                    du_dy = (U_matrix[i + 1, j] - U_matrix[i - 1, j]) / (2 * dy_nm)
                    dv_dx = (V_matrix[i, j + 1] - V_matrix[i, j - 1]) / (2 * dx_nm)
                    zeta = dv_dx - du_dy
                    records.append({
                        "Casos": header,
                        "Nivel": flight_level,
                        "Tasa de Rotación": round(zeta, 3),
                        "Longitud": f"{longitudes[j]}°W"
                    })
    return pd.DataFrame(records)