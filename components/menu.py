"""Menú lateral con tarjetas y estado del API."""

from typing import Any

import streamlit as st


def menu_lateral(opciones: list[dict[str, str]], activa: str) -> str:
    """Dibuja el menú como tarjetas (ícono, nombre y frase).

    Args:
        opciones: Elementos de ``config.MENU``.
        activa: Clave de la vista seleccionada.

    Returns:
        Clave de la vista seleccionada después de la interacción.
    """
    st.sidebar.markdown("## Predict Future Sales")
    st.sidebar.caption("1C Company · ventas de ene-2013 a oct-2015")
    for opcion in opciones:
        tarjeta = st.sidebar.container(border=True)
        tarjeta.markdown(f"### {opcion['icono']} {opcion['nombre']}")
        tarjeta.caption(opcion["frase"])
        es_activa = opcion["clave"] == activa
        if tarjeta.button(
            "Viendo esta sección" if es_activa else "Abrir",
            key=f"menu_{opcion['clave']}",
            type="primary" if es_activa else "secondary",
            width="stretch",
            disabled=es_activa,
        ):
            activa = opcion["clave"]
            st.session_state["vista"] = activa
            st.rerun()
    return activa


def estado_api(estado: dict[str, Any], url: str) -> None:
    """Muestra si el API está conectado (🟢) o no (🔴).

    Args:
        estado: Resultado de ``services.api.estado_api``.
        url: URL configurada del API.
    """
    st.sidebar.divider()
    if estado["conectado"] and estado["modelo_cargado"]:
        st.sidebar.markdown(f"🟢 **API conectado** · {estado['modelo']}")
    elif estado["conectado"]:
        st.sidebar.markdown("🟠 **API activo, modelo no cargado**")
    else:
        st.sidebar.markdown("🔴 **API sin conexión**")
        st.sidebar.caption(
            "El Dashboard funciona sin el API; la Predicción lo necesita."
        )
    st.sidebar.caption(f"URL: `{url}`")
    if st.sidebar.button("Revisar conexión", width="stretch"):
        st.rerun()
