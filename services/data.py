"""Carga de datos con caché, filtros, agregaciones y lookup de features.

Este módulo no dibuja nada: solo devuelve DataFrames, diccionarios y
números. ``st.cache_data`` evita releer los archivos en cada interacción
(Streamlit vuelve a ejecutar todo el script cada vez).
"""

import json
import math
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from core import config

# --------------------------------------------------------------------------
# Carga (con caché)
# --------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def cargar_tiendas() -> pd.DataFrame:
    """Lee el catálogo de tiendas y agrega su etiqueta "ID – nombre".

    Returns:
        Tabla con ``shop_id``, ``shop_name``, ``city``, ``shop_type``,
        ``tipo_es`` y ``etiqueta``.
    """
    tiendas = pd.read_parquet(config.TIENDAS_PATH)
    tiendas["tipo_es"] = tiendas["shop_type"].map(config.TIPO_TIENDA_ES)
    tiendas["etiqueta"] = (
        tiendas["shop_id"].astype(str) + " – " + tiendas["shop_name"]
    )
    return tiendas.set_index("shop_id", drop=False)


@st.cache_data(show_spinner=False)
def cargar_productos() -> pd.DataFrame:
    """Lee el catálogo de productos y agrega su etiqueta "ID – nombre".

    Returns:
        Tabla indexada por ``item_id`` con nombre, categoría y etiqueta.
    """
    productos = pd.read_parquet(config.PRODUCTOS_PATH)
    productos["etiqueta"] = (
        productos["item_id"].astype(str) + " – " + productos["item_name"]
    )
    return productos.set_index("item_id", drop=False)


@st.cache_data(show_spinner=False)
def cargar_ventas() -> pd.DataFrame:
    """Lee las ventas mensuales y agrega el grupo de categoría.

    Returns:
        Ventas por ``date_block_num``, ``shop_id`` e ``item_id`` con
        ``item_cnt_month``, ``ingresos`` y ``cat_group``.
    """
    ventas = pd.read_parquet(config.VENTAS_PATH)
    grupos = cargar_productos()["cat_group"]
    ventas["cat_group"] = ventas["item_id"].map(grupos).astype("category")
    return ventas


@st.cache_data(show_spinner=False)
def cargar_features() -> pd.DataFrame:
    """Lee las variables del mes 34 (una fila por par de ``test.csv``).

    Returns:
        Tabla indexada por (``shop_id``, ``item_id``) con las 31 columnas
        que pide el API, generadas con ``build_feature_matrix``.
    """
    feats = pd.read_parquet(config.FEATURES_PATH)
    return feats.set_index(["shop_id", "item_id"], drop=False).sort_index()


@st.cache_data(show_spinner=False)
def cargar_tipicos() -> dict[str, Any]:
    """Lee los valores típicos (medianas, modas, rangos y par típico).

    Returns:
        Diccionario de ``valores_tipicos.json``.
    """
    return json.loads(config.TIPICOS_PATH.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# Calendario y etiquetas
# --------------------------------------------------------------------------


def etiqueta_mes(bloque: int, largo: bool = False) -> str:
    """Convierte ``date_block_num`` en texto ("ene-2013" o "Enero 2013").

    Args:
        bloque: Mes consecutivo (0 = enero 2013).
        largo: Si es ``True``, usa el nombre completo del mes.

    Returns:
        Etiqueta del mes en español.
    """
    anio = config.PRIMER_ANIO + bloque // 12
    mes = bloque % 12
    if largo:
        return f"{config.MESES_LARGOS_ES[mes]} {anio}"
    return f"{config.MESES_ES[mes]}-{anio}"


def recortar(texto: str, largo: int = 45) -> str:
    """Acorta un texto largo agregando "…".

    Args:
        texto: Texto original.
        largo: Longitud máxima.

    Returns:
        Texto de como máximo ``largo`` caracteres.
    """
    texto = str(texto)
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


# --------------------------------------------------------------------------
# Filtros y agregaciones (Dashboard)
# --------------------------------------------------------------------------


def filtrar_ventas(
    ventas: pd.DataFrame,
    tiendas: list[int],
    categorias: list[str],
    rango_meses: tuple[int, int],
) -> pd.DataFrame:
    """Aplica los filtros del Dashboard.

    Args:
        ventas: Ventas mensuales completas.
        tiendas: IDs de tienda seleccionados (vacío = todas).
        categorias: Grupos de categoría seleccionados (vacío = todos).
        rango_meses: Primer y último ``date_block_num`` (inclusive).

    Returns:
        Subconjunto de las ventas.
    """
    inicio, fin = rango_meses
    mascara = ventas["date_block_num"].between(inicio, fin)
    if tiendas:
        mascara &= ventas["shop_id"].isin(tiendas)
    if categorias:
        mascara &= ventas["cat_group"].isin(categorias)
    return ventas[mascara]


def calcular_kpis(
    filtrado: pd.DataFrame, total: pd.DataFrame
) -> dict[str, Any]:
    """Calcula los KPIs y su porcentaje respecto al total sin filtros.

    Fórmula del porcentaje: ``valor con filtros / valor sin filtros × 100``.
    Para la tienda y el producto líderes, el porcentaje es su participación
    en las unidades filtradas.

    Args:
        filtrado: Ventas con los filtros aplicados.
        total: Ventas completas (todas las tiendas, categorías y meses).

    Returns:
        Diccionario con los valores y porcentajes de cada KPI.
    """
    unidades = float(filtrado["item_cnt_month"].sum())
    ingresos = float(filtrado["ingresos"].sum())
    meses = max(filtrado["date_block_num"].nunique(), 1)
    unidades_total = float(total["item_cnt_month"].sum())
    ingresos_total = float(total["ingresos"].sum())
    prom_total = unidades_total / max(total["date_block_num"].nunique(), 1)

    por_tienda = filtrado.groupby("shop_id")["item_cnt_month"].sum()
    por_producto = filtrado.groupby("item_id")["item_cnt_month"].sum()
    kpis: dict[str, Any] = {
        "unidades": unidades,
        "ingresos": ingresos,
        "promedio_mensual": unidades / meses,
        "pct_unidades": _pct(unidades, unidades_total),
        "pct_ingresos": _pct(ingresos, ingresos_total),
        "pct_promedio": _pct(unidades / meses, prom_total),
        "tienda_top": None,
        "producto_top": None,
    }
    if not por_tienda.empty and unidades > 0:
        kpis["tienda_top"] = int(por_tienda.idxmax())
        kpis["pct_tienda_top"] = _pct(por_tienda.max(), unidades)
        kpis["producto_top"] = int(por_producto.idxmax())
        kpis["pct_producto_top"] = _pct(por_producto.max(), unidades)
    return kpis


def _pct(parte: float, todo: float) -> float:
    """Porcentaje seguro (0 si el total es 0).

    Args:
        parte: Numerador.
        todo: Denominador.

    Returns:
        ``parte / todo × 100``.
    """
    return float(parte) / float(todo) * 100 if todo else 0.0


def serie_mensual(filtrado: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos totales por mes.

    Args:
        filtrado: Ventas filtradas.

    Returns:
        Tabla con ``date_block_num``, ``item_cnt_month``, ``ingresos``,
        ``periodo`` (etiqueta) y ``es_diciembre``.
    """
    serie = (
        filtrado.groupby("date_block_num", as_index=False)[
            ["item_cnt_month", "ingresos"]
        ]
        .sum()
        .sort_values("date_block_num")
    )
    serie["periodo"] = serie["date_block_num"].map(etiqueta_mes)
    serie["es_diciembre"] = serie["date_block_num"] % 12 == 11
    return serie


def tendencia_anual(serie: pd.DataFrame) -> tuple[np.ndarray, float]:
    """Ajusta una recta a las unidades mensuales.

    Args:
        serie: Resultado de :func:`serie_mensual`.

    Returns:
        Valores de la recta para cada mes y cambio anual en porcentaje
        de la media (pendiente × 12 / media × 100).
    """
    x = serie["date_block_num"].to_numpy(dtype=float)
    y = serie["item_cnt_month"].to_numpy(dtype=float)
    if len(x) < 3 or y.mean() == 0:
        return y, 0.0
    pendiente, intercepto = np.polyfit(x, y, 1)
    return pendiente * x + intercepto, pendiente * 12 / y.mean() * 100


def ventas_por_tienda(filtrado: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por tienda, de mayor a menor.

    Args:
        filtrado: Ventas filtradas.

    Returns:
        Tabla con ``shop_id``, ``tienda`` (etiqueta), unidades e ingresos.
    """
    tabla = (
        filtrado.groupby("shop_id", as_index=False)[
            ["item_cnt_month", "ingresos"]
        ]
        .sum()
        .sort_values("item_cnt_month", ascending=False)
    )
    tabla["tienda"] = tabla["shop_id"].map(cargar_tiendas()["etiqueta"])
    return tabla


def ventas_por_categoria(filtrado: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por grupo de categoría, de mayor a menor.

    Args:
        filtrado: Ventas filtradas.

    Returns:
        Tabla con ``cat_group``, unidades e ingresos.
    """
    return (
        filtrado.groupby("cat_group", as_index=False, observed=True)[
            ["item_cnt_month", "ingresos"]
        ]
        .sum()
        .sort_values("item_cnt_month", ascending=False)
    )


def top_productos(filtrado: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Productos con más unidades vendidas.

    Args:
        filtrado: Ventas filtradas.
        n: Cantidad de productos.

    Returns:
        Tabla con ``item_id``, ``producto`` (etiqueta recortada),
        ``cat_group``, unidades e ingresos.
    """
    tabla = (
        filtrado.groupby("item_id", as_index=False)[
            ["item_cnt_month", "ingresos"]
        ]
        .sum()
        .nlargest(n, "item_cnt_month")
    )
    productos = cargar_productos()
    tabla["producto"] = tabla["item_id"].map(productos["etiqueta"]).map(
        recortar
    )
    tabla["cat_group"] = tabla["item_id"].map(productos["cat_group"])
    return tabla


def matriz_heatmap(filtrado: pd.DataFrame, por: str) -> pd.DataFrame:
    """Matriz de unidades (filas = tienda o categoría, columnas = mes).

    Args:
        filtrado: Ventas filtradas.
        por: ``"shop_id"`` o ``"cat_group"``.

    Returns:
        Tabla pivote ordenada por total, con meses como columnas.
    """
    matriz = filtrado.pivot_table(
        index=por,
        columns="date_block_num",
        values="item_cnt_month",
        aggfunc="sum",
        observed=True,
    )
    matriz = matriz.loc[matriz.sum(axis=1).sort_values().index]
    if por == "shop_id":
        etiquetas = cargar_tiendas()["etiqueta"].map(
            lambda t: recortar(t, 32)
        )
        matriz.index = matriz.index.map(etiquetas)
    matriz.columns = [etiqueta_mes(int(c)) for c in matriz.columns]
    return matriz


def estacionalidad(filtrado: pd.DataFrame) -> pd.DataFrame:
    """Promedio mensual de unidades e ingresos por mes del año.

    Primero se suma cada mes calendario y después se promedia entre los
    años disponibles (2013–2015; noviembre y diciembre solo 2013–2014).

    Args:
        filtrado: Ventas filtradas.

    Returns:
        Tabla con ``mes`` (1–12), ``mes_nombre``, unidades e ingresos.
    """
    serie = serie_mensual(filtrado)
    serie["mes"] = serie["date_block_num"] % 12 + 1
    prom = serie.groupby("mes", as_index=False)[
        ["item_cnt_month", "ingresos"]
    ].mean()
    prom["mes_nombre"] = prom["mes"].map(lambda m: config.MESES_ES[m - 1])
    return prom


def tabla_detalle(filtrado: pd.DataFrame) -> pd.DataFrame:
    """Tabla legible de los datos filtrados (nombres en español).

    Args:
        filtrado: Ventas filtradas.

    Returns:
        Tabla con mes, tienda, producto, categoría, unidades e ingresos.
    """
    tiendas = cargar_tiendas()["etiqueta"]
    productos = cargar_productos()["etiqueta"]
    tabla = pd.DataFrame(
        {
            "Mes": filtrado["date_block_num"].map(etiqueta_mes),
            "Tienda": filtrado["shop_id"].map(tiendas),
            "Producto": filtrado["item_id"].map(productos),
            "Categoría": filtrado["cat_group"].astype(str),
            "Unidades": filtrado["item_cnt_month"].astype(int),
            "Ingresos (₽)": filtrado["ingresos"].round(2),
        }
    )
    return tabla.reset_index(drop=True)


# --------------------------------------------------------------------------
# Predicción: opciones y variables del mes 34 (lags automáticos)
# --------------------------------------------------------------------------


def opciones_prediccion() -> tuple[list[int], list[int]]:
    """Tiendas y productos seleccionables (los de ``test.csv``).

    ``test.csv`` es el producto cartesiano de 42 tiendas × 5,100
    productos, así que cualquier combinación existe en los datos.

    Returns:
        Listas ordenadas de ``shop_id`` e ``item_id``.
    """
    feats = cargar_features()
    tiendas = sorted(int(t) for t in feats["shop_id"].unique())
    productos = sorted(int(i) for i in feats["item_id"].unique())
    return tiendas, productos


def fila_mes34(shop_id: int, item_id: int) -> dict[str, Any]:
    """Variables del par para noviembre 2015, listas para el API.

    Args:
        shop_id: ID de la tienda.
        item_id: ID del producto.

    Returns:
        Diccionario con las 31 columnas (sin ``ID``), con tipos de Python
        y ``None`` en lugar de ``NaN``.
    """
    fila = cargar_features().loc[(shop_id, item_id)]
    return a_tipos_python(fila.drop(labels=["ID"]).to_dict())


def a_tipos_python(datos: dict[str, Any]) -> dict[str, Any]:
    """Convierte valores de numpy/pandas a tipos serializables en JSON.

    ``numpy.int64`` → ``int``, ``numpy.float32`` → ``float`` y ``NaN`` →
    ``None``.

    Args:
        datos: Diccionario con valores de pandas o numpy.

    Returns:
        Diccionario con ``int``, ``float``, ``str`` o ``None``.
    """
    salida: dict[str, Any] = {}
    for clave, valor in datos.items():
        if valor is None or (
            isinstance(valor, float | np.floating) and math.isnan(valor)
        ):
            salida[clave] = None
        elif isinstance(valor, np.integer):
            salida[clave] = int(valor)
        elif isinstance(valor, np.floating):
            salida[clave] = float(valor)
        elif isinstance(valor, int | float | str):
            salida[clave] = valor
        else:
            salida[clave] = str(valor)
    return salida


def precio_historico(fila: dict[str, Any]) -> float | None:
    """Recupera el precio medio histórico del producto.

    ``delta_price = (precio_lag_1 − histórico) / histórico``, así que
    ``histórico = precio_lag_1 / (1 + delta_price)``.

    Args:
        fila: Variables del par (de :func:`fila_mes34`).

    Returns:
        Precio histórico, o ``None`` si el producto no tiene precio previo.
    """
    precio = fila.get("item_avg_price_lag_1")
    delta = fila.get("delta_price")
    if precio is None or delta is None or delta <= -1:
        return None
    return precio / (1 + delta)


def aplicar_precio(
    fila: dict[str, Any], precio: float | None
) -> dict[str, Any]:
    """Aplica el precio elegido por el usuario y recalcula ``delta_price``.

    Args:
        fila: Variables originales del par.
        precio: Nuevo precio (rublos) o ``None`` si es "No disponible".

    Returns:
        Copia de la fila con ``item_avg_price_lag_1`` y ``delta_price``
        actualizados (``None`` cuando no se pueden calcular).
    """
    nueva = dict(fila)
    if precio is not None and precio == fila.get("item_avg_price_lag_1"):
        return nueva  # precio sin cambios: se conserva el delta original
    historico = precio_historico(fila)
    nueva["item_avg_price_lag_1"] = precio
    if precio is None or historico is None:
        nueva["delta_price"] = None
    else:
        nueva["delta_price"] = (precio - historico) / historico
    return nueva
