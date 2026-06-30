import streamlit as st

# 1. DICCIONARIO BASE PARA REGIONES CONOCIDAS
# Mantenemos tus colores asignados para las regiones estándar del archivo
COLORS_DICT = {
    'FBNA27': '#E63946',  # Rojo vivo
    'FBNA23': '#2A9D8F',  # Verde esmeralda
    'FBCA27': '#457B9D',  # Azul océano
    'FBCA21': '#F4A261',  # Naranja pastel
    'FBCA25': '#9B5DE5',  # Púrpura
    'FBCA23': '#00B4D8',  # Celeste claro
    'FBSA23': '#A83232',  # Granate / Vino
    'FBSA21': '#1A5235',  # Verde oscuro
}

# 2. PALETA DE RESPALDO (Para cuando aparezcan más de 8 regiones en un archivo nuevo)
COLORS_LIST = [
    '#E63946', '#2A9D8F', '#457B9D', '#F4A261', '#9B5DE5', 
    '#00B4D8', '#A83232', '#1A5235', '#F15BB5', '#EE6C4D', 
    '#34495E', '#2ECC71', '#9B59B6', '#1ABC9C', '#F1C40F'
]

# 3. FUNCIÓN GENERADORA DE COLORES SEGUROS
def obtener_color_region(codigo_region, indice_alternativo=0):
    """
    Busca el color asignado a la región. Si es un código nuevo detectado en 
    el archivo WINTEM, le asigna un color dinámico de la lista extendida.
    """
    cleaned_code = codigo_region.strip().split()[0] # Asegurar solo el código corto (ej. FBNA27)
    
    if cleaned_code in COLORS_DICT:
        return COLORS_DICT[cleaned_code]
        
    # Respaldo dinámico basado en su posición para evitar colisiones
    posicion = indice_alternativo % len(COLORS_LIST)
    return COLORS_LIST[posicion]

# 4. PRESENTACIÓN INSTITUCIONAL DE RESPALDO
PRESENTACION_HTML = """
<div style="width: fit-content; text-align: center;">
    <h2 style="margin: 0; padding: 0; color: #1B365D;">Universidad Nacional Mayor de San Marcos</h2>
    <p style="margin: 2px 0 18px 0; padding: 0; font-style: italic; font-size: 1.15em; color: #5C768D;">
        Universidad del Perú. Decana de América
    </p>
    <h3 style="margin: 0; padding: 0;">Facultad de Ciencias Matemáticas</h3>
    <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal; color: #333;">
        Escuela Profesional de Computación Científica
    </h4>
    <h3 style="margin: 0; padding: 0; color: #1B365D;">Modelos Matemáticos de la Ciencia 3</h3>
    <h4 style="margin: 4px 0 15px 0; padding: 0; font-weight: normal; color: #333;">
        TRABAJO FINAL - GRUPO 4
    </h4>
</div>
"""