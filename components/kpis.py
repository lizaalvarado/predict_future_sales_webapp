"""Tarjetas de KPIs del Dashboard."""

from typing import Any

import streamlit as st

AYUDA_PCT = (
    "Porcentaje = valor con los filtros ÷ valor sin filtros (todas las "
    "tiendas, categorías y meses) × 100."
)


def _numero(valor: float, decimales: int = 0) -> str:
    """Formatea un número con separador de miles.

    Args:
        valor: Número a mostrar.
        decimales: Cantidad de decimales.

    Returns:
        Texto con formato ``1,234``.
    """
    return f"{valor:,.{decimales}f}"


def fila_kpis(
    kpis: dict[str, Any],
    hay_filtros: bool,
    nombre_tienda: str | None,
    nombre_producto: str | None,
) -> None:
    """Dibuja los KPIs con su porcentaje respecto al total.

    Args:
        kpis: Resultado de ``services.data.calcular_kpis``.
        hay_filtros: Si hay filtros activos (muestra los porcentajes).
        nombre_tienda: Etiqueta "ID – nombre" de la tienda líder.
        nombre_producto: Etiqueta "ID – nombre" del producto líder.
    """

    def delta(pct: float) -> str | None:
        return f"{pct:.1f} % del total" if hay_filtros else None

    columnas = st.columns(5)
    columnas[0].metric(
        "Unidades vendidas",
        _numero(kpis["unidades"]),
        delta=delta(kpis["pct_unidades"]),
        delta_color="off",
        help=AYUDA_PCT,
    )
    columnas[1].metric(
        "Ingresos",
        f"₽ {_numero(kpis['ingresos'] / 1e6, 1)} M",
        delta=delta(kpis["pct_ingresos"]),
        delta_color="off",
        help="Ingresos = Σ precio × unidades, en millones de rublos. "
        + AYUDA_PCT,
    )
    columnas[2].metric(
        "Ventas mensuales promedio",
        _numero(kpis["promedio_mensual"]),
        delta=delta(kpis["pct_promedio"]),
        delta_color="off",
        help="Unidades ÷ meses del rango. " + AYUDA_PCT,
    )
    if nombre_tienda is None:
        columnas[3].metric("Tienda con más ventas", "—")
        columnas[4].metric("Producto más vendido", "—")
        return
    columnas[3].metric(
        "Tienda con más ventas",
        nombre_tienda,
        delta=f"{kpis['pct_tienda_top']:.1f} % de las unidades",
        delta_color="off",
        help="Participación de la tienda en las unidades filtradas.",
    )
    columnas[4].metric(
        "Producto más vendido",
        nombre_producto,
        delta=f"{kpis['pct_producto_top']:.1f} % de las unidades",
        delta_color="off",
        help="Participación del producto en las unidades filtradas.",
    )
