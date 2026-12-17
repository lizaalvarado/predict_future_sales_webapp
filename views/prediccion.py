"""Vista Predicción: una o varias combinaciones tienda-producto vía API."""

from typing import Any

import pandas as pd
import streamlit as st

from components import formularios, modales
from core import config
from services import api, data


def _catalogo() -> formularios.Catalogo:
    """Arma el catálogo que necesitan los formularios.

    Returns:
        Opciones de tienda y producto, etiquetas y búsquedas.
    """
    tiendas_cat = data.cargar_tiendas()
    productos_cat = data.cargar_productos()
    tiendas, productos = data.opciones_prediccion()
    tipicos = data.cargar_tipicos()
    return formularios.Catalogo(
        tiendas=tiendas,
        productos=productos,
        etiqueta_tienda=lambda t: tiendas_cat.at[t, "etiqueta"],
        etiqueta_producto=lambda p: data.recortar(
            productos_cat.at[p, "etiqueta"], 70
        ),
        obtener_fila=data.fila_mes34,
        aplicar_precio=data.aplicar_precio,
        par_tipico=tipicos["par_tipico"],
        precio=tipicos["precio"],
    )


def render() -> None:
    """Arma la pantalla de Predicción."""
    st.title("🔮 Predicción de ventas")
    st.caption(
        "Estima las unidades que venderá un producto en una tienda en "
        "**noviembre 2015**. La app no carga el modelo: envía los datos al "
        f"API ({config.API_URL}) y muestra su respuesta."
    )
    with st.expander("¿Cómo funciona? (lags automáticos)"):
        st.markdown(
            "- Eliges **tienda y producto**; solo aparecen los de "
            "`test.csv` (42 tiendas × 5,100 productos), así que toda "
            "combinación existe.\n"
            "- El **historial de ventas** (lags y medias) se toma "
            "automáticamente de los datos, calculado con el mismo código "
            "del entrenamiento. Se muestra, pero no se edita.\n"
            "- Categoría, ciudad, tipo de tienda y calendario se derivan "
            "de la tienda, del producto y del mes; tampoco se editan, "
            "para que nunca se contradigan.\n"
            "- Lo único editable es el **precio** (\"¿qué pasaría si…?\"); "
            "\"No disponible\" lo envía como `null`."
        )
    catalogo = _catalogo()
    una, varias = st.tabs(["Una combinación", "Varias combinaciones"])
    with una:
        _vista_una(catalogo)
    with varias:
        _vista_varias(catalogo)


def _vista_una(catalogo: formularios.Catalogo) -> None:
    """Formulario de una combinación y botón Predecir.

    Args:
        catalogo: Opciones y búsquedas.
    """
    seleccion = formularios.formulario_una(catalogo)
    if st.button("Predecir", type="primary", key="btn_una"):
        with st.spinner("Consultando el API…"):
            resultado = api.predecir_una(seleccion["fila"])
        if not resultado.ok:
            st.error(resultado.mensaje)
            return
        modales.modal_una(
            resultado.datos,
            seleccion["tienda"],
            seleccion["producto"],
            api.formato_fecha(resultado.datos["timestamp"]),
        )


def _vista_varias(catalogo: formularios.Catalogo) -> None:
    """Matriz de varias combinaciones con botones +, − y Predecir.

    Args:
        catalogo: Opciones y búsquedas.
    """
    formularios.iniciar_pares(catalogo)
    n = len(st.session_state["pares"])
    col_mas, col_menos, col_info = st.columns([1, 1, 6])
    if col_mas.button(
        "➕ Agregar par",
        disabled=n >= config.MAX_PARES,
        help=f"Agrega un par típico al final (máximo {config.MAX_PARES}).",
    ):
        formularios.agregar_par(catalogo)
        st.rerun()
    if col_menos.button(
        "➖ Quitar par", disabled=n <= 1, help="Quita el último par."
    ):
        formularios.quitar_par()
        st.rerun()
    col_info.caption(f"{n} de {config.MAX_PARES} pares.")

    pares = formularios.matriz_varias(catalogo)
    filas = [p["fila"] for p in pares]

    with st.expander("Opciones de prueba"):
        prueba = st.checkbox(
            "Agregar al lote una fila inválida (sin `shop_id`) para "
            "demostrar el manejo de errores del API",
            key="incluir_fila_invalida",
        )
    if prueba:
        invalida = {k: v for k, v in filas[0].items() if k != "shop_id"}
        filas = [*filas, invalida]
        pares = [
            *pares,
            {"tienda": "(fila de prueba sin shop_id)",
             "producto": pares[0]["producto"]},
        ]

    sustantivo = "par" if len(filas) == 1 else "pares"
    if st.button(f"Predecir {len(filas)} {sustantivo}", type="primary"):
        with st.spinner("Consultando el API…"):
            resultado = api.predecir_varias(filas)
        if not resultado.ok:
            st.error(resultado.mensaje)
            return
        modales.modal_varias(_tabla_resultados(pares, resultado.datos))


def _tabla_resultados(
    pares: list[dict[str, Any]], respuesta: list[dict[str, Any]]
) -> pd.DataFrame:
    """Une las etiquetas de cada par con la respuesta del API.

    Args:
        pares: Etiquetas de tienda y producto de cada par.
        respuesta: Lista devuelta por ``/predict_multiple_rows``.

    Returns:
        Tabla con Par, Tienda, Producto, Predicción, Error, Fecha y UUID.
        La predicción es texto con 2 decimales, o "—" si la fila falló.
    """
    return pd.DataFrame(
        {
            "Par": [f"Par {i + 1}" for i in range(len(pares))],
            "Tienda": [p["tienda"] for p in pares],
            "Producto": [p["producto"] for p in pares],
            "Predicción (unidades)": [
                "—" if r["item_cnt_month"] is None
                else f"{r['item_cnt_month']:.2f}"
                for r in respuesta
            ],
            "Error": [r["error"] or "" for r in respuesta],
            "Fecha": [api.formato_fecha(r["timestamp"]) for r in respuesta],
            "UUID": [r["uuid"] for r in respuesta],
        }
    )
