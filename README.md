# Web app · Predict Future Sales

Aplicación en **Streamlit** para un equipo de negocio de la cadena 1C Company. Tiene dos secciones:

- 📊 **Dashboard:** analítica de las ventas históricas (enero 2013 – octubre 2015). **Funciona sin el API.**
- 🔮 **Predicción:** estima las unidades que venderá un producto en una tienda en **noviembre 2015**, para una o varias
  combinaciones tienda-producto, consumiendo el API de predicción.

> **La web app no carga el modelo:** solo lo usa a través del API, por HTTP/JSON.

- **Equipo:** Jorge Perez ([@Jorge25001019](https://github.com/Jorge25001019)) · Liza Alvarado ([@lizaalvarado](https://github.com/lizaalvarado)).
- **Repositorios del proyecto:**
  - Investigación (Proyectos #1 y #2): https://github.com/lizaalvarado/proyecto_product_development
  - API de predicción: https://github.com/lizaalvarado/predict_future_sales_api
  - Web app (este repositorio): https://github.com/lizaalvarado/predict_future_sales_webapp

> Uso de IA: el proyecto permite el uso de herramientas de IA, específicamente Claude Code dentro de VSCode.

```
Web app (Streamlit :8501) ──── HTTP / JSON ────►  API (FastAPI :8000) ── full_pipeline.pkl
 ├─ Dashboard: lee data/ (no necesita el API)
 └─ Predicción: arma el JSON y llama al API
```

---

## Instalación

Requiere **Python 3.12**.

```bash
git clone https://github.com/lizaalvarado/predict_future_sales_webapp.git
cd predict_future_sales_webapp
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py              # http://localhost:8501
```

Si `st.dataframe` falla con `Symbol not found ... protobuf`, reinstala pyarrow:
`pip install --force-reinstall --no-deps pyarrow`.

### URL del API (`SALES_API_URL`)

Por defecto la app busca el API en `http://127.0.0.1:8000` (valor en `core/config.py`). Para usar otra dirección, define
la variable de entorno **antes** de iniciar Streamlit:

```bash
# Windows (PowerShell)
$env:SALES_API_URL = "http://127.0.0.1:8000"
# Mac/Linux
export SALES_API_URL="http://127.0.0.1:8000"
```

### Correr API + web app juntas

Se necesitan **dos terminales**:

```bash
# Terminal 1 — API (repositorio predict_future_sales_api)
cd predict_future_sales_api
.venv\Scripts\activate
uvicorn app.main:app --reload            # http://127.0.0.1:8000/docs

# Terminal 2 — web app (este repositorio)
cd predict_future_sales_webapp
.venv\Scripts\activate
streamlit run app.py                     # http://localhost:8501
```

Debajo del menú lateral se ve el estado del API: 🟢 conectado · 🔴 sin conexión. Con el API apagado, el Dashboard
funciona igual y la Predicción muestra *"No se pudo conectar con el API. Verifica que esté corriendo en …"*.

---

## Estructura (por capas)

```
predict_future_sales_webapp/
├── app.py                   # Configuración de página, menú y vista activa
├── .streamlit/config.toml   # Tema claro y oscuro (paleta del equipo)
├── core/config.py           # Rutas, URL del API, menú, nombres en español, paleta
├── services/
│   ├── data.py              # Carga con caché, filtros, agregaciones, KPIs, lookup del mes 34
│   └── api.py               # Cliente HTTP del API y manejo de errores (no dibuja nada)
├── components/
│   ├── menu.py              # Tarjetas del menú y estado del API
│   ├── filtros.py           # Fila de filtros del Dashboard
│   ├── kpis.py              # Tarjetas de KPIs
│   ├── graficas.py          # Gráficas Plotly que siguen el tema activo
│   ├── formularios.py       # Formulario de una combinación y matriz de varias
│   └── modales.py           # Modales (st.dialog) de resultados
├── views/
│   ├── dashboard.py         # Vista Dashboard
│   └── prediccion.py        # Vista Predicción
├── data/                    # Archivos ligeros exportados (Fase A)
├── docs/capturas/           # Capturas de pantalla
├── tests/test_webapp.py     # Pruebas de servicios e interfaz (pytest + AppTest)
├── requirements.txt         # streamlit, plotly, pandas, numpy, requests, pyarrow
└── requirements-dev.txt     # pytest, ruff
```

**Regla de capas:** `views/` arma la pantalla, `components/` dibuja piezas reutilizables, `services/` obtiene datos
(archivo o API) sin dibujar nada y `core/` guarda la configuración.

---

## Origen de los datos (`data/`)

`sales_train.csv` pesa más de 100 MB y **no se sube** a GitHub. Los archivos de `data/` se generan en el repositorio de
investigación con el notebook `notebooks/06_export_artifacts.ipynb` (carpeta `exports/`), usando **el mismo código del
entrenamiento** (`clean_sales` y `build_feature_matrix`):

| Archivo | Tamaño | Contenido | Uso |
|---|---|---|---|
| `ventas_mensuales.parquet` | 7.6 MB | Unidades e ingresos por mes, tienda y producto (1.6 M filas) | Dashboard |
| `catalogo_tiendas.parquet` | < 0.1 MB | `shop_id`, nombre (ruso), ciudad y tipo de tienda | Nombres "ID – nombre" |
| `catalogo_productos.parquet` | 0.7 MB | `item_id`, nombre, categoría, grupo y subcategoría | Nombres y búsqueda |
| `features_mes34.parquet` | 3.3 MB | Las 31 columnas del API para los 214,200 pares de `test.csv` (noviembre 2015) | Lags automáticos |
| `valores_tipicos.json` | < 0.1 MB | Medianas, modas, rango del precio y par típico | Valores iniciales |

Las ventas aplican la limpieza del EDA: sin los 6 duplicados exactos, sin el precio negativo, sin los 2 outliers extremos y
con las tiendas duplicadas unificadas (0→57, 1→58, 11→10).

---

## Decisión de diseño: lags automáticos

- Un **lag** es la venta del mismo par tienda-producto en un mes anterior (`lag_1` = mes anterior). Son las variables más
  importantes del modelo, pero un usuario de negocio no las conoce de memoria.
- Por eso la app **no pide los lags**: el usuario elige **tienda y producto**, y la app toma los lags, las medias del mes
  anterior y el ciclo de vida de `features_mes34.parquet`. Ese archivo se generó con `build_feature_matrix`, el mismo código
  del entrenamiento, así que no hay riesgo de calcular los lags de otra manera.
- **Mes a predecir:** noviembre 2015 (`date_block_num = 34`), el objetivo de la competencia. Se muestra fijo, y las
  variables de calendario (mes, año, días, fines de semana) se derivan de él.
- **Tiendas y productos seleccionables:** solo los de `test.csv` (42 tiendas × 5,100 productos). Como `test.csv` es un
  producto cartesiano, cualquier combinación elegida existe y nunca se arma una combinación imposible.
- El historial se **muestra** al usuario (solo lectura) para que entienda la predicción.
- **Única variable editable:** el **precio del mes anterior**, para análisis de "¿qué pasaría si…?". Tiene la opción
  **"No disponible"**, que se envía como `null` (el modelo usa la mediana de la categoría). Al cambiar el precio, la app
  recalcula `delta_price` = (precio − precio histórico) / precio histórico. El precio histórico se recupera de los datos
  como `precio_original / (1 + delta_original)`.

### Validaciones de coherencia (las hace la web app, no el API)

| Riesgo | Cómo se evita |
|---|---|
| Combinación tienda-producto inexistente | Solo se eligen tiendas y productos de `test.csv` (producto cartesiano) |
| Categoría, ciudad o tipo de tienda que no corresponden | Se derivan del producto y de la tienda; se muestran solo lectura |
| Calendario incoherente | El mes es fijo (noviembre 2015) y su calendario se deriva |
| Lags inventados | Vienen del histórico y no se editan |
| Precio absurdo | Slider/campo limitado al rango observado (p1–p99: 49 a 6,999 ₽), ampliado si el precio real del par queda fuera |

---

## Dashboard

- **Filtros** (fila horizontal): tienda (selección múltiple), categoría de producto (selección múltiple) y rango de meses.
- **KPIs:** unidades vendidas, ingresos, ventas mensuales promedio, tienda con más ventas y producto más vendido.
- **Gráficas** (una por fila, a todo el ancho):
  1. Evolución mensual, en dos paneles (unidades con línea de tendencia e ingresos). Diciembre en ámbar; la leyenda indica
     el cambio anual de la tendencia.
  2. Unidades por tienda (barras ordenadas).
  3. Unidades por categoría y top 15 productos.
  4. Heatmap tienda × mes o categoría × mes (selector).
  5. Estacionalidad: promedio por mes del año, en dos paneles (unidades e ingresos; sin doble eje Y).
- **Tabla desplegable** con los datos filtrados.
- Tiendas y productos se muestran como **"ID – nombre"** (los nombres originales están en ruso). Las categorías, columnas
  y tipos de tienda aparecen en español.

### Fórmula de los KPIs

| KPI | Valor | Porcentaje (solo con filtros activos) |
|---|---|---|
| Unidades vendidas | Σ `item_cnt_month` filtrado | Unidades filtradas ÷ unidades sin filtros × 100 |
| Ingresos | Σ (`item_price` × `item_cnt_day`), en millones de ₽ | Ingresos filtrados ÷ ingresos sin filtros × 100 |
| Ventas mensuales promedio | Unidades filtradas ÷ meses del rango | Promedio filtrado ÷ promedio sin filtros × 100 |
| Tienda con más ventas | Tienda con más unidades en el filtro | Sus unidades ÷ unidades filtradas × 100 |
| Producto más vendido | Producto con más unidades en el filtro | Sus unidades ÷ unidades filtradas × 100 |

"Sin filtros" = todas las tiendas, todas las categorías y todos los meses (ene-2013 a oct-2015).

---

## Predicción

### Una combinación
Formulario con secciones plegables:
1. **Tienda y producto:** listas con búsqueda que muestran "ID – nombre" y envían el ID. Categoría, subcategoría, ciudad y
   tipo de tienda en solo lectura.
2. **Mes a predecir:** noviembre 2015 (fijo) y su calendario.
3. **Historial de ventas:** lags, medias y ciclo de vida (solo lectura).
4. **Precio:** slider con el rango observado y la opción "No disponible".

Valores iniciales: la **combinación típica**. La tienda es la de más transacciones en 2015 (31, *ТЦ Семеновский*) y el producto
es el más vendido en 2015 entre los de `test.csv`, sin contar la bolsa de compra, los servicios ni las tarjetas de pago
(3731, *Grand Theft Auto V* para PC). El precio inicial es el del par o, si no tiene, la mediana.
**Predecir** llama a `/predict_one_row` y abre un modal con las unidades estimadas, la fecha y hora
(`dd/mm/aaaa - HH:mm:ss`) y el UUID.

### Varias combinaciones
Matriz donde cada **fila es una variable** y cada **columna un par** ("Par 1", "Par 2", …), con las mismas secciones. El
precio usa un campo numérico, porque un slider no cabe en una columna angosta. Los botones **➕ / ➖** agregan un par típico
o quitan el último (de 1 a 8). **Predecir n pares** (*Predecir 1 par* si hay uno) llama a `/predict_multiple_rows` y abre un modal con una tabla: par,
tienda, producto, predicción ("—" si la fila falló), error, fecha y UUID.

En **"Opciones de prueba"** se puede agregar al lote una fila inválida (sin `shop_id`), para demostrar que el API marca el
error en esa fila sin detener las demás.

### Mensajes de error

| Caso | Mensaje |
|---|---|
| El API no está corriendo | "No se pudo conectar con el API. Verifica que esté corriendo en {url}." |
| El API tarda más de 10 s | "El API tardó demasiado en responder. Intenta de nuevo." |
| El API rechaza los datos (422) | "El API rechazó los datos: {detalle}" |
| El modelo no genera un valor válido (500) | "El modelo no pudo generar una predicción válida." |

---

## Identidad visual

Paleta sobria, azul petróleo + ámbar, con buen contraste y distinguible para daltonismo. Se definen el **tema claro** (por
defecto) y el **tema oscuro** en `.streamlit/config.toml`; se cambia desde el menú ⋮ → *Settings*. Las gráficas usan el tema
de Streamlit en Plotly (`theme="streamlit"`): textos, ejes y cuadrícula toman los colores del tema activo en el navegador y
se adaptan al instante al cambiarlo. Los colores de las series salen de la paleta del tema detectado con
`st.context.theme.type`.

| Uso | Tema claro | Tema oscuro |
|---|---|---|
| Color principal | `#1F6F8B` | `#4FA3C7` |
| Fondo | `#FFFFFF` | `#0F1720` |
| Fondo secundario | `#F1F4F7` | `#1A2430` |
| Texto | `#1F2933` | `#E5E9EF` |
| Acento (diciembre, top productos) | `#D9822B` | `#E8A85C` |

---

## Pruebas y estilo

```bash
pip install -r requirements-dev.txt
pytest -q          # 12 pruebas (2 requieren el API corriendo; si no, se omiten)
ruff check .       # PEP 8 (79 caracteres), tipos y docstrings estilo Google
```

---

## Capturas

Capturas de la app corriendo con el API (`docs/capturas/`).

### Dashboard — tema claro
![Dashboard en tema claro](docs/capturas/dashboard_claro.png)

### Dashboard — tema oscuro
![Dashboard en tema oscuro](docs/capturas/dashboard_oscuro.png)

### Predicción de una combinación
Formulario con la combinación típica (tienda 31 × *Grand Theft Auto V* para PC).

![Formulario de una combinación](docs/capturas/prediccion_una.png)

Modal con la respuesta del API: 9.47 unidades, fecha y hora de la solicitud y UUID.

![Modal con el resultado de una combinación](docs/capturas/prediccion_una_modal.png)

### Predicción de varias combinaciones
Matriz con 3 pares (columnas) y la sección *Tienda y producto* abierta.

![Matriz de varias combinaciones](docs/capturas/prediccion_varias.png)

Modal con los resultados del lote. Se agregó la fila inválida de prueba (sin `shop_id`): el API predice los otros 3
pares y marca el error solo en esa fila.

![Modal con los resultados de varias combinaciones](docs/capturas/prediccion_varias_modal.png)

### Swagger del API
Documentación interactiva del API en `http://127.0.0.1:8000/docs`.

![Swagger del API](docs/capturas/swagger.png)
