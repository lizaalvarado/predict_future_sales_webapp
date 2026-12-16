"""Cliente HTTP del API de predicción y manejo de errores.

No dibuja nada: devuelve un :class:`ResultadoAPI` con el tipo de error y
un mensaje claro en español para que la vista lo muestre.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import requests

from core import config

MENSAJES = {
    "conexion": "No se pudo conectar con el API. Verifica que esté "
    "corriendo en {url}.",
    "timeout": "El API tardó demasiado en responder. Intenta de nuevo.",
    "rechazo": "El API rechazó los datos: {detail}",
    "modelo": "El modelo no pudo generar una predicción válida.",
    "no_disponible": "El API está activo, pero el modelo no está cargado.",
    "otro": "Respuesta inesperada del API (código {codigo}).",
}


@dataclass
class ResultadoAPI:
    """Resultado de una llamada al API.

    Attributes:
        ok: ``True`` si el API respondió 200.
        datos: Cuerpo de la respuesta (dict o lista) cuando ``ok``.
        tipo_error: ``conexion``, ``timeout``, ``rechazo``, ``modelo``,
            ``no_disponible`` u ``otro``.
        mensaje: Mensaje en español para el usuario.
    """

    ok: bool
    datos: Any = None
    tipo_error: str | None = None
    mensaje: str | None = None


def _post(
    ruta: str,
    payload: Any,  # noqa: ANN401 - objeto o arreglo JSON
    url: str = config.API_URL,
    timeout: float = config.API_TIMEOUT,
) -> ResultadoAPI:
    """Envía un POST al API y traduce los errores a mensajes en español.

    Args:
        ruta: Endpoint (``/predict_one_row`` o ``/predict_multiple_rows``).
        payload: Cuerpo JSON (ya con tipos de Python).
        url: URL base del API.
        timeout: Segundos máximos de espera.

    Returns:
        Resultado con los datos o con el error.
    """
    try:
        respuesta = requests.post(
            f"{url}{ruta}", json=payload, timeout=timeout
        )
    except requests.Timeout:
        return ResultadoAPI(False, None, "timeout", MENSAJES["timeout"])
    except requests.ConnectionError:
        return ResultadoAPI(
            False, None, "conexion", MENSAJES["conexion"].format(url=url)
        )
    if respuesta.status_code == 200:
        return ResultadoAPI(True, respuesta.json())
    detalle = _detalle(respuesta)
    if respuesta.status_code == 422:
        mensaje = MENSAJES["rechazo"].format(detail=detalle)
        return ResultadoAPI(False, None, "rechazo", mensaje)
    if respuesta.status_code == 500:
        return ResultadoAPI(False, None, "modelo", MENSAJES["modelo"])
    if respuesta.status_code == 503:
        return ResultadoAPI(
            False, None, "no_disponible", MENSAJES["no_disponible"]
        )
    mensaje = MENSAJES["otro"].format(codigo=respuesta.status_code)
    return ResultadoAPI(False, None, "otro", mensaje)


def _detalle(respuesta: requests.Response) -> str:
    """Extrae el campo ``detail`` de una respuesta de error.

    Args:
        respuesta: Respuesta HTTP del API.

    Returns:
        Texto del detalle (o el cuerpo crudo si no es JSON).
    """
    try:
        detalle = respuesta.json().get("detail", respuesta.text)
    except ValueError:
        return respuesta.text
    return detalle if isinstance(detalle, str) else str(detalle)


def predecir_una(
    fila: dict[str, Any], url: str = config.API_URL
) -> ResultadoAPI:
    """Llama a ``/predict_one_row``.

    Args:
        fila: Las 31 columnas del par (tipos de Python, ``None`` = null).
        url: URL base del API.

    Returns:
        Resultado con ``uuid``, ``item_cnt_month`` y ``timestamp``.
    """
    return _post("/predict_one_row", fila, url=url)


def predecir_varias(
    filas: list[dict[str, Any]], url: str = config.API_URL
) -> ResultadoAPI:
    """Llama a ``/predict_multiple_rows``.

    Args:
        filas: De 1 a 1,000 filas (tipos de Python, ``None`` = null).
        url: URL base del API.

    Returns:
        Resultado con una lista de predicciones (una por fila).
    """
    return _post("/predict_multiple_rows", filas, url=url)


def estado_api(
    url: str = config.API_URL, timeout: float = config.HEALTH_TIMEOUT
) -> dict[str, Any]:
    """Consulta ``/health`` con un timeout corto.

    Args:
        url: URL base del API.
        timeout: Segundos máximos de espera.

    Returns:
        ``{"conectado": bool, "modelo_cargado": bool, "modelo": str|None}``.
    """
    try:
        respuesta = requests.get(f"{url}/health", timeout=timeout)
        datos = respuesta.json()
    except (requests.RequestException, ValueError):
        return {"conectado": False, "modelo_cargado": False, "modelo": None}
    return {
        "conectado": respuesta.status_code == 200,
        "modelo_cargado": bool(datos.get("model_loaded")),
        "modelo": datos.get("model"),
    }


def formato_fecha(timestamp: str) -> str:
    """Convierte ``YYYY-MM-DD HH:MM:SS`` en ``dd/mm/aaaa - HH:mm:ss``.

    Args:
        timestamp: Fecha y hora que devuelve el API.

    Returns:
        Fecha en el formato de la interfaz (o el texto original si no se
        puede interpretar).
    """
    try:
        fecha = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(timestamp)
    return fecha.strftime("%d/%m/%Y - %H:%M:%S")
