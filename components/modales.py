"""Modales (``st.dialog``) con los resultados de la predicción."""

from typing import Any

import pandas as pd
import streamlit as st


@st.dialog("Resultado de la predicción")
def modal_una(
    resultado: dict[str, Any], tienda: str, producto: str, fecha: str
) -> None:
    """Muestra la predicción de una combinación.

    Args:
        resultado: Respuesta del API (``uuid``, ``item_cnt_month``).
        tienda: Etiqueta "ID – nombre" de la tienda.
        producto: Etiqueta "ID – nombre" del producto.
        fecha: Fecha y hora en formato ``dd/mm/aaaa - HH:mm:ss``.
    """
    st.markdown(f"**Tienda:** {tienda}  \n**Producto:** {producto}")
    st.metric(
        "Ventas estimadas para noviembre 2015",
        f"{resultado['item_cnt_month']:.2f} unidades",
    )
    st.markdown(f"**Fecha y hora de la solicitud:** {fecha}")
    st.markdown(f"**UUID:** `{resultado['uuid']}`")
    st.caption(
        "Predicción del modelo LightGBM, recortada a [0, 20] unidades "
        "(regla de la competencia)."
    )


@st.dialog("Resultados de las predicciones", width="large")
def modal_varias(tabla: pd.DataFrame) -> None:
    """Muestra la tabla de resultados de varias combinaciones.

    Args:
        tabla: Columnas Par, Tienda, Producto, Predicción, Error, Fecha y
            UUID. El Error va junto a la predicción para que se vea sin
            desplazar la tabla.
    """
    exitosas = int((tabla["Error"] == "").sum())
    st.markdown(
        f"**{exitosas} de {len(tabla)}** pares predichos correctamente."
    )
    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        column_config={
            "Par": st.column_config.TextColumn(width="small"),
            "Tienda": st.column_config.TextColumn(width="medium"),
            "Producto": st.column_config.TextColumn(width="medium"),
            "Predicción (unidades)": st.column_config.TextColumn(
                width="small"
            ),
            "Error": st.column_config.TextColumn(width="medium"),
        },
    )
    if exitosas < len(tabla):
        st.warning("Las filas con error no detienen el lote; revisa la "
                   "columna Error.")
