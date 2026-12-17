"""Gráficas de Plotly que se adaptan al tema activo (claro u oscuro)."""

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core import config


def tema_activo() -> str:
    """Devuelve el tema activo de Streamlit (``light`` o ``dark``).

    Returns:
        ``"dark"`` si el usuario eligió el tema oscuro; si no, ``"light"``.
    """
    try:
        tipo = st.context.theme.type
    except AttributeError:
        tipo = None
    return tipo if tipo in ("light", "dark") else "light"


def paleta() -> dict[str, Any]:
    """Paleta de colores del tema activo.

    Returns:
        Colores de ``config.PALETA`` para el tema activo.
    """
    return config.PALETA[tema_activo()]


def _ejes_meses(fig: go.Figure, meses: list[str], cada: int = 3) -> None:
    """Muestra una etiqueta de mes cada ``cada`` meses, sin cortarlas.

    Con 34 meses, todas las etiquetas no caben; se muestran ene, abr,
    jul y oct de cada año (completas) y el resto aparece al pasar el
    cursor.

    Args:
        fig: Figura con meses como categorías en el eje X.
        meses: Etiquetas de los meses, en orden.
        cada: Cada cuántos meses se muestra una etiqueta.
    """
    fig.update_xaxes(
        tickmode="array", tickvals=meses[::cada], tickangle=0
    )


def mostrar(fig: go.Figure) -> None:
    """Dibuja una figura a todo el ancho con el tema de Streamlit.

    El navegador aplica los colores de textos, ejes y cuadrícula del tema
    activo, así que se adaptan al instante cuando el usuario cambia de
    tema (``st.context.theme`` reporta el tema anterior durante el
    cambio).

    Args:
        fig: Figura de Plotly.
    """
    st.plotly_chart(fig, width="stretch", theme="streamlit")


def _estilo(fig: go.Figure, titulo: str, alto: int = 420) -> go.Figure:
    """Aplica el título, el alto, los márgenes y la leyenda.

    Los colores de textos y cuadrícula no se fijan aquí: los pone el tema
    de Streamlit en el navegador (ver ``mostrar``).

    Args:
        fig: Figura a estilizar.
        titulo: Título de la gráfica.
        alto: Alto en píxeles.

    Returns:
        La misma figura, estilizada.
    """
    fig.update_layout(
        title={"text": titulo, "x": 0, "xanchor": "left"},
        height=alto,
        margin={"l": 10, "r": 20, "t": 60, "b": 10},
        legend={"orientation": "h", "y": 1.02, "x": 1, "xanchor": "right"},
        hoverlabel={"namelength": -1},
    )
    fig.update_xaxes(zeroline=False)
    fig.update_yaxes(zeroline=False)
    return fig


def serie_mensual(
    serie: pd.DataFrame, tendencia: np.ndarray, cambio_anual: float
) -> go.Figure:
    """Evolución mensual: unidades (con tendencia) e ingresos en 2 paneles.

    Diciembre se resalta con el color de acento. Se usan dos paneles en
    lugar de doble eje Y.

    Args:
        serie: Unidades e ingresos por mes.
        tendencia: Recta ajustada a las unidades.
        cambio_anual: Cambio anual de la tendencia, en % de la media.

    Returns:
        Figura de Plotly.
    """
    p = paleta()
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("Unidades vendidas", "Ingresos (millones de ₽)"),
    )
    x = serie["periodo"]
    fig.add_trace(
        go.Scatter(
            x=x, y=serie["item_cnt_month"], name="Unidades",
            mode="lines+markers", line={"color": p["principal"], "width": 2},
            hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x, y=tendencia, name=f"Tendencia ({cambio_anual:+.0f} % anual)",
            mode="lines", line={"color": p["texto_suave"], "dash": "dash"},
            hoverinfo="skip",
        ),
        row=1, col=1,
    )
    dic = serie[serie["es_diciembre"]]
    fig.add_trace(
        go.Scatter(
            x=dic["periodo"], y=dic["item_cnt_month"], name="Diciembre",
            mode="markers", marker={"color": p["acento"], "size": 11},
            hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=x, y=serie["ingresos"] / 1e6, name="Ingresos",
            marker_color=[
                p["acento"] if d else p["principal"]
                for d in serie["es_diciembre"]
            ],
            hovertemplate="%{x}<br>₽ %{y:,.1f} M<extra></extra>",
            showlegend=False,
        ),
        row=2, col=1,
    )
    _ejes_meses(fig, list(x))
    return _estilo(fig, "Evolución mensual de las ventas", alto=560)


def barras_horizontales(
    tabla: pd.DataFrame,
    etiqueta: str,
    titulo: str,
    color: str | None = None,
    alto_fila: int = 22,
) -> go.Figure:
    """Barras horizontales de unidades, ordenadas de mayor a menor.

    Args:
        tabla: Tabla con la columna de etiquetas, unidades e ingresos.
        etiqueta: Columna con las etiquetas del eje Y.
        titulo: Título de la gráfica.
        color: Color de las barras (por defecto, el principal).
        alto_fila: Píxeles por barra.

    Returns:
        Figura de Plotly.
    """
    p = paleta()
    datos = tabla.sort_values("item_cnt_month")
    fig = go.Figure(
        go.Bar(
            x=datos["item_cnt_month"],
            y=datos[etiqueta].astype(str),
            orientation="h",
            marker_color=color or p["principal"],
            customdata=datos["ingresos"] / 1e6,
            hovertemplate="%{y}<br>%{x:,.0f} unidades<br>"
            "₽ %{customdata:,.1f} M<extra></extra>",
        )
    )
    fig.update_xaxes(title_text="Unidades vendidas")
    alto = max(320, alto_fila * len(datos) + 120)
    return _estilo(fig, titulo, alto=alto)


def heatmap(matriz: pd.DataFrame, titulo: str) -> go.Figure:
    """Heatmap de unidades (filas = tienda o categoría, columnas = mes).

    Args:
        matriz: Resultado de ``services.data.matriz_heatmap``.
        titulo: Título de la gráfica.

    Returns:
        Figura de Plotly.
    """
    p = paleta()
    fig = go.Figure(
        go.Heatmap(
            z=matriz.to_numpy(),
            x=list(matriz.columns),
            y=[str(i) for i in matriz.index],
            colorscale=[[0, p["secuencial"][0]], [1, p["secuencial"][1]]],
            colorbar={"title": "Unidades"},
            hovertemplate="%{y}<br>%{x}<br>%{z:,.0f} unidades"
            "<extra></extra>",
            xgap=1,
            ygap=1,
        )
    )
    _ejes_meses(fig, list(matriz.columns))
    alto = max(380, 18 * len(matriz) + 140)
    return _estilo(fig, titulo, alto=alto)


def estacionalidad(prom: pd.DataFrame) -> go.Figure:
    """Promedio por mes del año: unidades e ingresos en dos paneles.

    Args:
        prom: Resultado de ``services.data.estacionalidad``.

    Returns:
        Figura de Plotly (sin doble eje Y).
    """
    p = paleta()
    colores = [p["acento"] if m == 12 else p["principal"] for m in prom["mes"]]
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=(
            "Unidades promedio por mes del año",
            "Ingresos promedio por mes del año (millones de ₽)",
        ),
    )
    fig.add_trace(
        go.Bar(
            x=prom["mes_nombre"], y=prom["item_cnt_month"],
            marker_color=colores, name="Unidades",
            hovertemplate="%{x}<br>%{y:,.0f} unidades<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=prom["mes_nombre"], y=prom["ingresos"] / 1e6,
            marker_color=colores, name="Ingresos",
            hovertemplate="%{x}<br>₽ %{y:,.1f} M<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.update_layout(showlegend=False)
    return _estilo(fig, "Estacionalidad (diciembre resaltado)", alto=520)
