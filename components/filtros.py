"""Filtros del Dashboard en una fila horizontal."""

from collections.abc import Callable

import streamlit as st


def fila_filtros(
    tiendas: list[int],
    etiqueta_tienda: Callable[[int], str],
    categorias: list[str],
    meses: list[int],
    etiqueta_mes: Callable[[int], str],
) -> tuple[list[int], list[str], tuple[int, int]]:
    """Dibuja los filtros: tienda, categoría y rango de meses.

    Args:
        tiendas: IDs de tienda disponibles.
        etiqueta_tienda: Función que devuelve "ID – nombre".
        categorias: Grupos de categoría disponibles.
        meses: ``date_block_num`` disponibles (0–33).
        etiqueta_mes: Función que devuelve "ene-2013".

    Returns:
        Tiendas elegidas, categorías elegidas y rango de meses.
    """
    col_tienda, col_cat, col_mes = st.columns([1.2, 1, 1.4])
    sel_tiendas = col_tienda.multiselect(
        "Tienda",
        options=tiendas,
        format_func=etiqueta_tienda,
        placeholder="Todas las tiendas",
    )
    sel_categorias = col_cat.multiselect(
        "Categoría de producto",
        options=categorias,
        placeholder="Todas las categorías",
    )
    rango = col_mes.select_slider(
        "Rango de meses",
        options=meses,
        value=(meses[0], meses[-1]),
        format_func=etiqueta_mes,
    )
    return sel_tiendas, sel_categorias, rango
