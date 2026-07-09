# 🔮 Sistema de Predicción de Abandono de Clientes (Churn) - Segundo Parcial ISTEA

Este proyecto corresponde a la Entrega 2 del Segundo Parcial para la materia Laboratorio de Minería de Datos. Consiste en una solución productiva local que despliega un modelo de Machine Learning serializado a través de una API de inferencia y una interfaz gráfica de usuario (GUI).

---

## 📐 1. Diagrama de Arquitectura Local

La solución se compone de dos microservicios principales interconectados de forma local mediante una red puente aislada en Docker:

```text
[ Cliente (Navegador Web) ]
             │
             ▼ (Puerto 8501)
┌────────────────────────────────────────┐
│         GUI (Streamlit Container)       │
└────────────────────────────────────────┘
             │
             ▼ HTTP POST /predecir (Puerto 8080)
┌────────────────────────────────────────┐
│       Backend (FastAPI Container)      │
│  ┌──────────────────────────────────┐  │
│  │    pipeline_churn.joblib         │  │
│  └──────────────────────────────────┘  │
└────────────────────────────────────────┘
```

---

## ⚙️ 2. Requisitos Previos

- [Docker](https://www.docker.com/) y Docker Compose instalados (para el despliegue en contenedores).
- Python 3.10+ (solo si se quiere correr en local sin Docker).

---

## 🚀 3. Ejecución con Docker Compose (modo recomendado)

Desde la raíz del proyecto (donde está `docker-compose.yml`):

```bash
docker compose up --build
```

Esto construye y levanta dos contenedores:

| Servicio | Puerto | Descripción |
|---|---|---|
| `backend` | 8080 | API FastAPI de inferencia |
| `frontend` | 8501 | GUI Streamlit |

Una vez arriba:

- GUI: [http://localhost:8501](http://localhost:8501)
- API (Swagger/OpenAPI): [http://localhost:8080/docs](http://localhost:8080/docs)
- Health check: [http://localhost:8080/health](http://localhost:8080/health)

Dentro de Docker, la GUI se comunica con el backend usando el nombre del servicio (`http://backend:8080/predecir`), definido en la variable de entorno `API_URL` del `docker-compose.yml`. No hace falta editar ningún archivo para que esto funcione.

Para bajar los contenedores:

```bash
docker compose down
```

---

## 💻 4. Ejecución en local (sin Docker)

Si Docker no está disponible en el equipo, se puede correr cada servicio directamente con Python.

**Backend:**

```bash
python -m venv mi_entorno
mi_entorno\Scripts\activate        # Windows
source mi_entorno/bin/activate     # Linux/Mac
pip install -r requirements.txt
uvicorn app_churn:app --host 0.0.0.0 --port 8080
```

**Frontend** (en otra terminal, con el mismo entorno activado):

```bash
streamlit run gui_churn.py --server.port=8501
```

En este modo, la GUI usa por defecto `http://127.0.0.1:8080/predecir`, ya que no hay una variable de entorno `API_URL` definida (esa variable solo la inyecta Docker Compose).

---

## 📡 5. Documentación de la API

### `GET /`
Endpoint de bienvenida.

**Response 200:**
```json
{
  "sistema": "Módulo Backend - Predicción de Churn",
  "estado": "Operacional",
  "documentacion": "/docs"
}
```

### `GET /health`
Verifica que el modelo esté cargado en memoria. Usado por Docker Compose para el healthcheck.

**Response 200 (modelo cargado):**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "environment": "true"
}
```
El campo `environment` refleja la variable `DOCKER_CONTAINER`, definida en `docker-compose.yml` para el servicio `backend`. Al ejecutar la API en local (sin Docker), este campo devuelve `"false"` por defecto.

**Response 503 (modelo no disponible):**
```json
{
  "detail": "El servicio no está saludable: El archivo del modelo ('pipeline_churn.joblib') no pudo ser cargado en memoria."
}
```

### `POST /predecir`
Recibe los datos del cliente y devuelve la predicción de churn.

**Request:**
```json
{
  "customer_age": 45,
  "tenure_months": 12,
  "monthly_charge": 500.0,
  "total_charges": 6000.0,
  "support_tickets": 2,
  "late_payments": 0,
  "avg_monthly_usage_gb": 25.5,
  "has_streaming": 1,
  "has_security_pack": 0,
  "is_promo": 0,
  "num_products": 2,
  "contract_type": "mensual",
  "payment_method": "debito",
  "internet_service": "fibra",
  "region": "centro"
}
```

> **Nota:** las categorías (`contract_type`, `payment_method`, `internet_service`, `region`) deben coincidir exactamente con las vistas por el modelo durante el entrenamiento (`churn_sintetico.csv`), que están en español. Un valor fuera de ese conjunto es rechazado con 422 por el schema Pydantic; y si se usaran valores "parecidos pero distintos" que igual pasaran la validación, el `OrdinalEncoder` del pipeline los trataría como categoría desconocida (`unknown_value=-1`), anulando su efecto real en la predicción.

**Response 200:**
```json
{
  "resultado": 1
}
```
`resultado`: `1` indica que el modelo predice abandono (churn), `0` indica que el cliente se mantiene.

**Response 422:** si el payload no cumple el schema (campo faltante, tipo incorrecto, valor fuera de rango o categoría no reconocida). FastAPI devuelve automáticamente el detalle de qué campo falló.

**Response 503:** si el modelo no está cargado en el servidor.

La documentación interactiva completa (Swagger UI), donde se pueden probar todos los endpoints desde el navegador, está disponible en `/docs` una vez que la API está corriendo.

---

## 🧪 6. Ejecutar las Pruebas

El proyecto incluye 8 tests con `pytest`, cubriendo tanto el caso exitoso como los principales casos de rechazo (campo faltante, tipo incorrecto, rango inválido, valor binario inválido, categoría desconocida).

Con el entorno virtual activado y las dependencias instaladas:

```bash
pytest -v test_app.py
```

> **Nota:** si se corre `pytest -v` sin especificar el archivo estando parado dentro de la carpeta del entorno virtual, pytest va a intentar recolectar también los tests internos de las librerías instaladas (numpy, pandas, scikit-learn, etc.), lo cual genera errores ajenos al proyecto. Por eso se recomienda siempre indicar el archivo explícitamente.

---

## ⚠️ 7. Estado de la Validación

Este proyecto fue desarrollado y probado inicialmente en local, debido a restricciones de virtualización (WSL2) en los equipos utilizados para el desarrollo. La validación completa del despliegue con `docker compose up --build` se realizó en **GitHub Codespaces**, donde se confirmó:

- Build exitoso de ambas imágenes (`backend` y `frontend`), sin errores.
- Comunicación entre contenedores a través de la red interna `churn_network`, usando el nombre de servicio `backend` (no `localhost`), resuelta mediante la variable de entorno `API_URL`.
- Healthcheck del backend en estado `healthy`, verificado con `docker compose ps`.
- GUI accesible y funcional desde una URL pública de Codespaces (`*.app.github.dev`), no desde `localhost`.

**Extracto del log de `docker compose up --build`** (fragmento representativo; se omiten las llamadas repetidas a `/health` del healthcheck automático):

```
[+] Building 158.3s (20/20) FINISHED
 ✔ parcial-mlops-churn-backend                Built
 ✔ parcial-mlops-churn-frontend               Built
 ✔ Network parcial-mlops-churn_churn_network  Created
 ✔ Container parcial-mlops-churn-backend-1    Created
 ✔ Container parcial-mlops-churn-frontend-1   Created
Attaching to backend-1, frontend-1
backend-1  | INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
frontend-1 |   You can now view your Streamlit app in your browser.
frontend-1 |   URL: http://0.0.0.0:8501
backend-1  | INFO:     172.18.0.3:40288 - "POST /predecir HTTP/1.1" 200 OK
backend-1  | INFO:     172.18.0.3:51512 - "POST /predecir HTTP/1.1" 200 OK
```

La IP `172.18.0.3` corresponde al contenedor `frontend` dentro de la red interna de Docker — confirma que la petición viajó por la red de Compose y no por `localhost`.

**`docker compose ps`:**

```
NAME                             SERVICE    STATUS
parcial-mlops-churn-backend-1    backend    Up (healthy)
parcial-mlops-churn-frontend-1   frontend   Up
```

Capturas de pantalla de la GUI funcionando (con la URL de Codespaces visible en la barra de direcciones) y el log completo se incluyen como evidencia adjunta en la entrega.