"""Pruebas de servicios y de la interfaz (Streamlit AppTest)."""

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from core import config
from services import api, data

URL_FALSA = "http://127.0.0.1:9"  # puerto sin servicio
API_ACTIVA = api.estado_api()["modelo_cargado"]
requiere_api = pytest.mark.skipif(
    not API_ACTIVA, reason="El API no está corriendo en " + config.API_URL
)


# ---------------------------------------------------------------- servicios
def test_tipos_python():
    datos = data.a_tipos_python(
        {"a": np.int16(3), "b": np.float32(1.5), "c": float("nan"),
         "d": "ТЦ", "e": None}
    )
    assert datos == {"a": 3, "b": 1.5, "c": None, "d": "ТЦ", "e": None}
    assert type(datos["a"]) is int and type(datos["b"]) is float


def test_formato_fecha():
    assert api.formato_fecha("2026-12-04 20:10:36") == "04/12/2026 - 20:10:36"


def test_fila_mes34_par_tipico():
    fila = data.fila_mes34(31, 3731)
    assert len(fila) == 31 and "ID" not in fila
    assert fila["item_cnt_month_lag_12"] is None  # GTA V PC salió en 2015
    assert fila["date_block_num"] == config.MES_PREDICCION


def test_precio_sin_cambios_conserva_delta():
    fila = data.fila_mes34(31, 3731)
    igual = data.aplicar_precio(fila, fila["item_avg_price_lag_1"])
    assert igual == fila


def test_precio_cambia_delta_y_null():
    fila = data.fila_mes34(31, 3731)
    hist = data.precio_historico(fila)
    nueva = data.aplicar_precio(fila, hist * 1.1)
    assert nueva["delta_price"] == pytest.approx(0.1)
    sin_precio = data.aplicar_precio(fila, None)
    assert sin_precio["item_avg_price_lag_1"] is None
    assert sin_precio["delta_price"] is None


def test_kpis_sin_filtros_son_100():
    ventas = data.cargar_ventas()
    kpis = data.calcular_kpis(ventas, ventas)
    assert kpis["pct_unidades"] == pytest.approx(100)
    assert kpis["tienda_top"] == 31


def test_opciones_son_las_de_test():
    tiendas, productos = data.opciones_prediccion()
    assert len(tiendas) == 42 and len(productos) == 5100


def test_api_apagada_mensaje_conexion():
    estado = api.estado_api(url=URL_FALSA)
    assert estado["conectado"] is False
    resultado = api.predecir_una({"shop_id": 1}, url=URL_FALSA)
    assert not resultado.ok and resultado.tipo_error == "conexion"
    assert "No se pudo conectar con el API" in resultado.mensaje


@requiere_api
def test_prediccion_coincide_con_submission():
    resultado = api.predecir_una(data.fila_mes34(31, 3731))
    assert resultado.ok
    assert resultado.datos["item_cnt_month"] == 9.47


@requiere_api
def test_api_422_mensaje():
    fila = data.fila_mes34(31, 3731)
    del fila["shop_id"]
    resultado = api.predecir_una(fila)
    assert resultado.tipo_error == "rechazo"
    assert "shop_id" in resultado.mensaje


# ------------------------------------------------------------- interfaz
def test_dashboard_sin_errores():
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value.startswith("📊")
    assert len(at.metric) == 5


def test_prediccion_sin_errores_y_mas_menos():
    at = AppTest.from_file("../app.py", default_timeout=60)
    at.session_state["vista"] = "prediccion"
    at.run()
    assert not at.exception
    assert at.title[0].value.startswith("🔮")
    boton_mas = next(b for b in at.button if "Agregar par" in b.label)
    boton_mas.click().run()
    assert len(at.session_state["pares"]) == 2
    boton_menos = next(b for b in at.button if "Quitar par" in b.label)
    boton_menos.click().run()
    assert len(at.session_state["pares"]) == 1
