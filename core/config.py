"""Rutas, URL del API, menú, nombres en español y paleta de colores."""

import os
from pathlib import Path

# --- Rutas -----------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
VENTAS_PATH = DATA_DIR / "ventas_mensuales.parquet"
TIENDAS_PATH = DATA_DIR / "catalogo_tiendas.parquet"
PRODUCTOS_PATH = DATA_DIR / "catalogo_productos.parquet"
FEATURES_PATH = DATA_DIR / "features_mes34.parquet"
TIPICOS_PATH = DATA_DIR / "valores_tipicos.json"

# --- API de predicción -----------------------------------------------------
API_URL = os.getenv("SALES_API_URL", "http://127.0.0.1:8000").rstrip("/")
API_TIMEOUT = 10  # segundos para las predicciones
HEALTH_TIMEOUT = 2  # segundos para revisar /health desde el menú

# --- Menú lateral ----------------------------------------------------------
MENU = [
    {
        "clave": "dashboard",
        "icono": "📊",
        "nombre": "Dashboard",
        "frase": "Analítica de las ventas históricas.",
    },
    {
        "clave": "prediccion",
        "icono": "🔮",
        "nombre": "Predicción",
        "frase": "Estimación con el API, una o varias combinaciones "
        "tienda-producto.",
    },
]

# --- Calendario ------------------------------------------------------------
PRIMER_ANIO = 2013
MESES_ES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]
MESES_LARGOS_ES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
    "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
ULTIMO_MES_HISTORICO = 33  # octubre 2015
MES_PREDICCION = 34  # noviembre 2015 (fijo: objetivo de la competencia)

# --- Predicción ------------------------------------------------------------
MAX_PARES = 8
CODIGO_NA = "NA"  # opción "No disponible" en las listas (se envía null)

# --- Nombres en español para negocio --------------------------------------
NOMBRES_COLUMNAS = {
    "date_block_num": "Mes",
    "periodo": "Mes",
    "shop_id": "Tienda",
    "tienda": "Tienda",
    "item_id": "Producto",
    "producto": "Producto",
    "item_category_id": "Categoría (ID)",
    "cat_group": "Categoría",
    "item_cnt_month": "Unidades",
    "ingresos": "Ingresos (₽)",
    "city": "Ciudad",
    "shop_type": "Tipo de tienda",
}

# Los grupos de categoría ya vienen en español desde el proyecto de
# investigación (category_group); este diccionario documenta la traducción
# del nombre ruso original y se usa para mostrarla en la interfaz.
CAT_GROUP_RUSO_ES = {
    "Кино": "Cine",
    "Игры": "Juegos",
    "Игры PC": "Juegos PC",
    "Подарки": "Regalos",
    "Музыка": "Música",
    "Аксессуары": "Accesorios",
    "Книги": "Libros",
    "Программы": "Programas",
    "Карты оплаты": "Tarjetas de pago",
    "Игровые консоли": "Consolas",
    "Служебные": "Servicio",
    "Доставка товара": "Envío",
    "Билеты (Цифра)": "Boletos (digital)",
    "Элементы питания": "Baterías",
    "Чистые носители": "Medios vírgenes",
    "Игры Android": "Juegos Android",
    "Игры MAC": "Juegos MAC",
    "PC": "PC (accesorios)",
}

TIPO_TIENDA_ES = {
    "ТЦ": "Centro comercial (ТЦ)",
    "ТРЦ": "Centro comercial y de ocio (ТРЦ)",
    "ТРК": "Complejo comercial y de ocio (ТРК)",
    "ТК": "Complejo comercial (ТК)",
    "Online": "Tienda en línea",
    "Digital": "Almacén digital",
    "Itinerante": "Venta itinerante (ferias)",
    "Otro": "Otro formato",
}

# Variables históricas (solo lectura en la Predicción): columna -> etiqueta
HISTORIAL_PAR = {
    "item_cnt_month_lag_1": "Ventas del par hace 1 mes",
    "item_cnt_month_lag_2": "Ventas del par hace 2 meses",
    "item_cnt_month_lag_3": "Ventas del par hace 3 meses",
    "item_cnt_month_lag_6": "Ventas del par hace 6 meses",
    "item_cnt_month_lag_12": "Ventas del par hace 12 meses",
}
HISTORIAL_MEDIAS = {
    "item_mean_cnt_lag_1": "Media del producto (todas las tiendas), mes ant.",
    "item_mean_cnt_lag_2": "Media del producto, hace 2 meses",
    "item_mean_cnt_lag_3": "Media del producto, hace 3 meses",
    "shop_mean_cnt_lag_1": "Media de la tienda, mes anterior",
    "cat_mean_cnt_lag_1": "Media de la categoría, mes anterior",
    "shop_cat_mean_cnt_lag_1": "Media categoría en la tienda, mes ant.",
    "city_mean_cnt_lag_1": "Media de la ciudad, mes anterior",
}
CICLO_VIDA = {
    "item_age": "Meses desde la primera venta del producto",
    "pair_age": "Meses desde la primera venta del par",
    "is_new_item": "¿Producto nuevo? (sin ventas previas)",
    "months_since_last_sale": "Meses desde la última venta del par",
}
CALENDARIO = {
    "month": "Mes del año",
    "year": "Año",
    "days_in_month": "Días del mes",
    "n_weekend_days": "Sábados y domingos",
    "is_december": "¿Diciembre?",
}

# --- Paleta (tema claro / oscuro) -----------------------------------------
PALETA = {
    "light": {
        "principal": "#1F6F8B",
        "acento": "#D9822B",
        "texto": "#1F2933",
        "texto_suave": "#5F6B76",
        "rejilla": "#E3E8ED",
        "fondo": "#FFFFFF",
        "serie": [
            "#1F6F8B", "#D9822B", "#5B8E7D", "#8C6BB1", "#C8553D",
            "#7A8B99",
        ],
        "secuencial": ["#E6F0F4", "#1F6F8B"],
        "plantilla": "plotly_white",
    },
    "dark": {
        "principal": "#4FA3C7",
        "acento": "#E8A85C",
        "texto": "#E5E9EF",
        "texto_suave": "#A7B1BC",
        "rejilla": "#2A3644",
        "fondo": "#0F1720",
        "serie": [
            "#4FA3C7", "#E8A85C", "#7FB0A0", "#A88CCB", "#DE7A65",
            "#9AA9B5",
        ],
        "secuencial": ["#1A2430", "#4FA3C7"],
        "plantilla": "plotly_dark",
    },
}
