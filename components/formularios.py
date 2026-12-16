"""Formularios de Predicción: una combinación y matriz de varias.

Los componentes no leen archivos: la vista les pasa un :class:`Catalogo`
con las opciones y una función que devuelve las variables del par.

Decisión de lags automáticos: tienda y producto se eligen de ``test.csv``;
los lags, medias, calendario y ciclo de vida salen de
``features_mes34.parquet`` (solo lectura). El único dato editable es el
precio, con la opción "No disponible" (se envía como ``null``).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import streamlit as st

from core import config

DISPONIBLE = "DISP"


@dataclass
class Catalogo:
    """Opciones y búsquedas que necesita el formulario.

    Attributes:
        tiendas: IDs de tienda seleccionables (los de ``test.csv``).
        productos: IDs de producto seleccionables (los de ``test.csv``).
        etiqueta_tienda: Devuelve "ID – nombre" de una tienda.
        etiqueta_producto: Devuelve "ID – nombre" de un producto.
        obtener_fila: Devuelve las 31 variables de un par (mes 34).
        aplicar_precio: Aplica el precio y recalcula ``delta_price``.
        par_tipico: Tienda y producto de la combinación típica.
        precio: Rango y mediana del precio (``min``, ``max``, ``mediana``).
    """

    tiendas: list[int]
    productos: list[int]
    etiqueta_tienda: Callable[[int], str]
    etiqueta_producto: Callable[[int], str]
    obtener_fila: Callable[[int, int], dict[str, Any]]
    aplicar_precio: Callable[[dict[str, Any], float | None], dict[str, Any]]
    par_tipico: dict[str, int]
    precio: dict[str, float]


# --------------------------------------------------------------------------
# Formato de valores de solo lectura
# --------------------------------------------------------------------------


def formato_valor(columna: str, valor: Any) -> str:  # noqa: ANN401
    """Texto legible de una variable histórica (solo lectura).

    Args:
        columna: Nombre de la columna.
        valor: Valor de la variable (``None`` = sin dato).

    Returns:
        Texto para mostrar al usuario.
    """
    if valor is None:
        if columna == "months_since_last_sale":
            return "Nunca vendió"
        if columna in ("item_avg_price_lag_1", "delta_price"):
            return "Sin precio previo"
        return "Sin registro (se imputa 0)"
    if columna in ("is_new_item", "is_december"):
        return "Sí" if valor else "No"
    if columna == "item_avg_price_lag_1":
        return f"{valor:,.2f} ₽"
    if columna in config.HISTORIAL_PAR:
        return f"{valor:,.0f} unidades"
    if columna in config.HISTORIAL_MEDIAS:
        return f"{valor:,.2f}"
    if columna == "month":
        return config.MESES_LARGOS_ES[int(valor) - 1]
    if isinstance(valor, float) and valor.is_integer():
        return f"{valor:,.0f}"
    return str(valor)


def _rango_precio(
    catalogo: Catalogo, precio: float | None
) -> tuple[float, float]:
    """Rango del slider de precio, ampliado para incluir el del par.

    Args:
        catalogo: Catálogo con el rango observado (p1–p99).
        precio: Precio del par (puede quedar fuera del rango típico).

    Returns:
        Mínimo y máximo del slider.
    """
    minimo = float(catalogo.precio["min"])
    maximo = float(catalogo.precio["max"])
    if precio is not None:
        minimo, maximo = min(minimo, precio), max(maximo, precio)
    return minimo, maximo


def _iniciar(clave: str, valor: Any) -> None:  # noqa: ANN401
    """Pone un valor inicial en ``session_state`` si la clave no existe.

    Args:
        clave: Clave del widget.
        valor: Valor inicial.
    """
    if clave not in st.session_state:
        st.session_state[clave] = valor


# --------------------------------------------------------------------------
# Una combinación
# --------------------------------------------------------------------------


def formulario_una(catalogo: Catalogo) -> dict[str, Any]:
    """Dibuja el formulario de una combinación tienda-producto.

    Args:
        catalogo: Opciones y búsquedas.

    Returns:
        ``{"fila": payload para el API, "tienda": etiqueta,
        "producto": etiqueta}``.
    """
    _iniciar("una_tienda", catalogo.par_tipico["shop_id"])
    _iniciar("una_producto", catalogo.par_tipico["item_id"])

    with st.expander("1 · Tienda y producto", expanded=True):
        col_t, col_p = st.columns(2)
        tienda = col_t.selectbox(
            "Tienda",
            options=catalogo.tiendas,
            format_func=catalogo.etiqueta_tienda,
            key="una_tienda",
            help="Escribe para buscar. Solo tiendas de test.csv.",
        )
        producto = col_p.selectbox(
            "Producto",
            options=catalogo.productos,
            format_func=catalogo.etiqueta_producto,
            key="una_producto",
            help="Escribe para buscar por ID o nombre. Solo productos de "
            "test.csv.",
        )
        fila = catalogo.obtener_fila(tienda, producto)
        _atributos(fila, st.columns(4))

    with st.expander("2 · Mes a predecir"):
        _mes_prediccion(fila)

    with st.expander("3 · Historial de ventas (automático, solo lectura)"):
        _historial(fila)

    with st.expander("4 · Precio", expanded=True):
        fila_final = _precio_una(catalogo, fila, tienda, producto)

    return {
        "fila": fila_final,
        "tienda": catalogo.etiqueta_tienda(tienda),
        "producto": catalogo.etiqueta_producto(producto),
    }


def _atributos(fila: dict[str, Any], columnas: list[Any]) -> None:
    """Muestra categoría, subcategoría, ciudad y tipo (solo lectura).

    Args:
        fila: Variables del par.
        columnas: Cuatro columnas de Streamlit.
    """
    valores = [
        ("Categoría", fila["cat_group"]),
        ("Subcategoría", fila["subcategory"]),
        ("Ciudad", fila["city"]),
        (
            "Tipo de tienda",
            config.TIPO_TIENDA_ES.get(fila["shop_type"], fila["shop_type"]),
        ),
    ]
    for columna, (etiqueta, valor) in zip(columnas, valores, strict=True):
        columna.text_input(
            etiqueta,
            value=str(valor),
            disabled=True,
            help="Se deriva de la tienda o del producto; no se edita.",
        )


def _mes_prediccion(fila: dict[str, Any]) -> None:
    """Muestra el mes fijo (noviembre 2015) y su calendario derivado.

    Args:
        fila: Variables del par.
    """
    st.text_input(
        "Mes a predecir",
        value="Noviembre 2015 (date_block_num = 34)",
        disabled=True,
        help="Es el mes objetivo de la competencia; no se puede cambiar.",
    )
    columnas = st.columns(len(config.CALENDARIO))
    for columna, (clave, etiqueta) in zip(
        columnas, config.CALENDARIO.items(), strict=True
    ):
        columna.metric(etiqueta, formato_valor(clave, fila[clave]))


def _historial(fila: dict[str, Any]) -> None:
    """Muestra lags, medias y ciclo de vida del par (solo lectura).

    Args:
        fila: Variables del par.
    """
    st.caption(
        "Se calculan automáticamente con las ventas hasta octubre 2015, con "
        "el mismo código que entrenó el modelo. Un lag es la venta del "
        "mismo par en un mes anterior."
    )
    grupos = [
        ("Ventas del par", config.HISTORIAL_PAR),
        ("Medias del mes anterior", config.HISTORIAL_MEDIAS),
        ("Ciclo de vida", config.CICLO_VIDA),
    ]
    for titulo, variables in grupos:
        st.markdown(f"**{titulo}**")
        columnas = st.columns(4)
        for i, (clave, etiqueta) in enumerate(variables.items()):
            columnas[i % 4].metric(
                etiqueta, formato_valor(clave, fila[clave])
            )


def _precio_una(
    catalogo: Catalogo, fila: dict[str, Any], tienda: int, producto: int
) -> dict[str, Any]:
    """Control del precio para una combinación.

    Args:
        catalogo: Opciones y búsquedas.
        fila: Variables originales del par.
        tienda: ID de la tienda.
        producto: ID del producto.

    Returns:
        Fila con el precio elegido y ``delta_price`` recalculado.
    """
    precio_par = fila["item_avg_price_lag_1"]
    minimo, maximo = _rango_precio(catalogo, precio_par)
    clave_disp = f"una_disp_{tienda}_{producto}"
    clave_precio = f"una_precio_{tienda}_{producto}"
    _iniciar(clave_disp, DISPONIBLE if precio_par is not None else "NA")
    _iniciar(
        clave_precio,
        float(precio_par if precio_par is not None
              else catalogo.precio["mediana"]),
    )
    st.caption(
        "El modelo usa el **precio promedio del producto en el mes "
        "anterior** (octubre 2015, en toda la cadena) y cuánto cambió "
        "respecto a su precio histórico. Cámbialo para simular \"¿qué "
        "pasaría si…?\"."
    )
    col_disp, col_precio = st.columns([1, 2])
    disponibilidad = col_disp.selectbox(
        "¿Enviar un precio?",
        options=[DISPONIBLE, config.CODIGO_NA],
        format_func=lambda o: "Usar un precio"
        if o == DISPONIBLE
        else "No disponible (null)",
        key=clave_disp,
        help="\"Usar un precio\" envía el valor del control de la "
        "derecha. \"No disponible\" envía null y el modelo usa la "
        "mediana de precio de la categoría (como con un producto nuevo).",
    )
    precio = col_precio.slider(
        "Precio del mes anterior (₽)",
        min_value=minimo,
        max_value=maximo,
        step=1.0,
        key=clave_precio,
        disabled=disponibilidad == config.CODIGO_NA,
        help="Rango observado (p1–p99) de los precios del mes anterior.",
    )
    elegido = None if disponibilidad == config.CODIGO_NA else float(precio)
    nueva = catalogo.aplicar_precio(fila, elegido)
    original = formato_valor("item_avg_price_lag_1", precio_par)
    st.caption(
        f"Precio real del producto en octubre 2015: **{original}** · "
        f"Cambio vs. su precio histórico (`delta_price`): "
        f"**{formato_valor('delta_price', _pct(nueva['delta_price']))}**"
    )
    return nueva


def _pct(delta: float | None) -> str | None:
    """Convierte ``delta_price`` en texto de porcentaje.

    Args:
        delta: Cambio relativo (0.1 = +10 %).

    Returns:
        Texto como ``"+10.0 %"``, o ``None``.
    """
    return None if delta is None else f"{delta * 100:+.1f} %"


# --------------------------------------------------------------------------
# Varias combinaciones (matriz: filas = variables, columnas = pares)
# --------------------------------------------------------------------------


def _claves_par(id_par: int) -> list[str]:
    """Claves de ``session_state`` que pertenecen a un par.

    Args:
        id_par: Identificador interno del par.

    Returns:
        Lista de claves existentes del par.
    """
    prefijos = (f"m_tienda_{id_par}", f"m_producto_{id_par}",
                f"m_disp_{id_par}_", f"m_precio_{id_par}_")
    return [c for c in st.session_state if str(c).startswith(prefijos)]


def iniciar_pares(catalogo: Catalogo) -> None:
    """Crea el primer par (combinación típica) si no existe.

    Args:
        catalogo: Opciones y búsquedas.
    """
    if "pares" not in st.session_state:
        st.session_state["pares"] = []
        agregar_par(catalogo)


def agregar_par(catalogo: Catalogo) -> None:
    """Agrega un par típico al final (máximo ``config.MAX_PARES``).

    Args:
        catalogo: Opciones y búsquedas.
    """
    pares = st.session_state["pares"]
    if len(pares) >= config.MAX_PARES:
        return
    id_par = max(pares, default=-1) + 1
    st.session_state[f"m_tienda_{id_par}"] = catalogo.par_tipico["shop_id"]
    st.session_state[f"m_producto_{id_par}"] = catalogo.par_tipico["item_id"]
    pares.append(id_par)


def quitar_par() -> None:
    """Quita el último par (mínimo uno)."""
    pares = st.session_state["pares"]
    if len(pares) <= 1:
        return
    id_par = pares.pop()
    for clave in _claves_par(id_par):
        del st.session_state[clave]


def matriz_varias(catalogo: Catalogo) -> list[dict[str, Any]]:
    """Dibuja la matriz: cada fila es una variable y cada columna un par.

    Las variables continuas usan campo numérico (un slider no cabe en
    una columna angosta).

    Args:
        catalogo: Opciones y búsquedas.

    Returns:
        Lista con ``{"fila", "tienda", "producto"}`` por cada par.
    """
    pares = st.session_state["pares"]
    anchos = [1.5] + [1] * len(pares)

    def fila_matriz(etiqueta: str) -> list[Any]:
        columnas = st.columns(anchos, vertical_alignment="center")
        columnas[0].markdown(f"**{etiqueta}**")
        return columnas[1:]

    encabezado = st.columns(anchos)
    encabezado[0].markdown("**Variable**")
    for i, columna in enumerate(encabezado[1:]):
        columna.markdown(f"**Par {i + 1}**")

    filas: dict[int, dict[str, Any]] = {}
    seleccion: dict[int, tuple[int, int]] = {}
    with st.expander("1 · Tienda y producto", expanded=True):
        for columna, id_par in zip(fila_matriz("Tienda"), pares, strict=True):
            columna.selectbox(
                "Tienda", options=catalogo.tiendas,
                format_func=catalogo.etiqueta_tienda,
                key=f"m_tienda_{id_par}", label_visibility="collapsed",
            )
        for columna, id_par in zip(
            fila_matriz("Producto"), pares, strict=True
        ):
            columna.selectbox(
                "Producto", options=catalogo.productos,
                format_func=catalogo.etiqueta_producto,
                key=f"m_producto_{id_par}", label_visibility="collapsed",
            )
        for id_par in pares:
            tienda = st.session_state[f"m_tienda_{id_par}"]
            producto = st.session_state[f"m_producto_{id_par}"]
            seleccion[id_par] = (tienda, producto)
            filas[id_par] = catalogo.obtener_fila(tienda, producto)
        lectura = [
            ("Categoría", lambda f: f["cat_group"]),
            ("Ciudad", lambda f: f["city"]),
            (
                "Tipo de tienda",
                lambda f: config.TIPO_TIENDA_ES.get(
                    f["shop_type"], f["shop_type"]
                ),
            ),
        ]
        for etiqueta, obtener in lectura:
            for columna, id_par in zip(
                fila_matriz(etiqueta), pares, strict=True
            ):
                columna.caption(str(obtener(filas[id_par])))

    with st.expander("2 · Mes a predecir"):
        for columna in fila_matriz("Mes"):
            columna.caption("Noviembre 2015")

    with st.expander("3 · Historial de ventas (automático, solo lectura)"):
        variables = {
            **config.HISTORIAL_PAR,
            **config.HISTORIAL_MEDIAS,
            **config.CICLO_VIDA,
        }
        for clave, etiqueta in variables.items():
            for columna, id_par in zip(
                fila_matriz(etiqueta), pares, strict=True
            ):
                columna.caption(formato_valor(clave, filas[id_par][clave]))

    resultado: list[dict[str, Any]] = []
    with st.expander("4 · Precio", expanded=True):
        st.caption(
            "Precio promedio del producto en octubre 2015. \"No "
            "disponible\" envía null (el modelo usa la mediana de la "
            "categoría)."
        )
        disp_cols = fila_matriz("¿Enviar un precio?")
        precio_cols = fila_matriz("Precio del mes anterior (₽)")
        for i, id_par in enumerate(pares):
            tienda, producto = seleccion[id_par]
            fila = filas[id_par]
            precio_par = fila["item_avg_price_lag_1"]
            minimo, maximo = _rango_precio(catalogo, precio_par)
            sufijo = f"{id_par}_{tienda}_{producto}"
            _iniciar(
                f"m_disp_{sufijo}",
                DISPONIBLE if precio_par is not None else "NA",
            )
            _iniciar(
                f"m_precio_{sufijo}",
                float(precio_par if precio_par is not None
                      else catalogo.precio["mediana"]),
            )
            disponibilidad = disp_cols[i].selectbox(
                "Disponibilidad",
                options=[DISPONIBLE, config.CODIGO_NA],
                format_func=lambda o: "Usar precio"
                if o == DISPONIBLE
                else "No disponible",
                key=f"m_disp_{sufijo}",
                label_visibility="collapsed",
            )
            precio = precio_cols[i].number_input(
                "Precio",
                min_value=minimo,
                max_value=maximo,
                step=10.0,
                key=f"m_precio_{sufijo}",
                disabled=disponibilidad == config.CODIGO_NA,
                label_visibility="collapsed",
            )
            elegido = (
                None if disponibilidad == config.CODIGO_NA else float(precio)
            )
            resultado.append(
                {
                    "fila": catalogo.aplicar_precio(fila, elegido),
                    "tienda": catalogo.etiqueta_tienda(tienda),
                    "producto": catalogo.etiqueta_producto(producto),
                }
            )
    return resultado
