"""Web app de Predict Future Sales: Dashboard y Predicción.

Ejecutar con::

    streamlit run app.py    # http://localhost:8501
"""

import streamlit as st

from components import menu
from core import config
from services import api
from views import dashboard, prediccion

VISTAS = {"dashboard": dashboard.render, "prediccion": prediccion.render}


def main() -> None:
    """Configura la página, dibuja el menú y muestra la vista activa."""
    st.set_page_config(
        page_title="Predict Future Sales",
        page_icon="📈",
        layout="wide",
    )
    if "vista" not in st.session_state:
        st.session_state["vista"] = "dashboard"
    activa = menu.menu_lateral(config.MENU, st.session_state["vista"])
    menu.estado_api(api.estado_api(), config.API_URL)
    VISTAS[activa]()


main()
