"""Vista Dashboard: analítica de las ventas históricas (no usa el API)."""

import streamlit as st

from components import filtros, graficas, kpis
from core import config
from services import data


def render() -> None:
    """Arma la pantalla del Dashboard."""
    st.title("📊 Dashboard de ventas")
    st.caption(
        "Ventas mensuales de 1C Company de enero 2013 a octubre 2015 "
        "(sin duplicados ni outliers extremos; tiendas duplicadas "
        "unificadas). Funciona sin el API."
    )

    ventas = data.cargar_ventas()
    tiendas = data.cargar_tiendas()
    productos = data.cargar_productos()
    categorias = sorted(ventas["cat_group"].dropna().unique().tolist())
    meses = list(range(0, config.ULTIMO_MES_HISTORICO + 1))

    sel_tiendas, sel_cats, rango = filtros.fila_filtros(
        tiendas=tiendas["shop_id"].tolist(),
        etiqueta_tienda=lambda t: tiendas.at[t, "etiqueta"],
        categorias=categorias,
        meses=meses,
        etiqueta_mes=data.etiqueta_mes,
    )
    filtrado = data.filtrar_ventas(ventas, sel_tiendas, sel_cats, rango)
    hay_filtros = bool(sel_tiendas or sel_cats) or rango != (
        meses[0],
        meses[-1],
    )

    if filtrado.empty:
        st.warning("No hay ventas con estos filtros. Prueba con otros.")
        return

    indicadores = data.calcular_kpis(filtrado, ventas)
    nombre_tienda = nombre_producto = None
    if indicadores["tienda_top"] is not None:
        nombre_tienda = data.recortar(
            tiendas.at[indicadores["tienda_top"], "etiqueta"], 28
        )
        nombre_producto = data.recortar(
            productos.at[indicadores["producto_top"], "etiqueta"], 28
        )
    kpis.fila_kpis(indicadores, hay_filtros, nombre_tienda, nombre_producto)

    # 1. Evolución mensual con tendencia y diciembre resaltado
    serie = data.serie_mensual(filtrado)
    tendencia, cambio = data.tendencia_anual(serie)
    graficas.mostrar(graficas.serie_mensual(serie, tendencia, cambio))
    st.caption(
        f"La tendencia ajustada cambia **{cambio:+.1f} % por año** "
        "respecto a la venta media mensual (en el EDA, con todos los "
        "datos: −22 %). Diciembre (en ámbar) es el mes más alto cada año."
    )

    # 2. Ventas por tienda
    graficas.mostrar(
        graficas.barras_horizontales(
            data.ventas_por_tienda(filtrado),
            etiqueta="tienda",
            titulo="Unidades vendidas por tienda",
        )
    )

    # 3. Ventas por categoría y productos más vendidos
    graficas.mostrar(
        graficas.barras_horizontales(
            data.ventas_por_categoria(filtrado),
            etiqueta="cat_group",
            titulo="Unidades vendidas por categoría",
            alto_fila=26,
        )
    )
    graficas.mostrar(
        graficas.barras_horizontales(
            data.top_productos(filtrado, n=15),
            etiqueta="producto",
            titulo="Top 15 productos más vendidos",
            color=graficas.paleta()["acento"],
            alto_fila=26,
        )
    )

    # 4. Heatmap tienda o categoría × mes
    por = st.segmented_control(
        "Heatmap por",
        options=["shop_id", "cat_group"],
        format_func=lambda o: "Tienda" if o == "shop_id" else "Categoría",
        default="shop_id",
    )
    por = por or "shop_id"
    nombre = "tienda" if por == "shop_id" else "categoría"
    graficas.mostrar(
        graficas.heatmap(
            data.matriz_heatmap(filtrado, por),
            titulo=f"Unidades por {nombre} y mes",
        )
    )

    # 5. Estacionalidad
    graficas.mostrar(graficas.estacionalidad(data.estacionalidad(filtrado)))
    st.caption(
        "Promedio de cada mes calendario entre los años disponibles "
        "(noviembre y diciembre solo tienen 2013 y 2014)."
    )

    with st.expander(f"Ver datos filtrados ({len(filtrado):,} filas)"):
        st.dataframe(
            data.tabla_detalle(filtrado),
            hide_index=True,
            width="stretch",
        )
