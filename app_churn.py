import os
import joblib
import pandas as pd
from typing import Literal
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

# Inicialización de la aplicación con metadata profesional para Swagger UI (/docs)
app = FastAPI(
    title="API de Inferencia de Churn",
    description="Servicio REST de alta disponibilidad para la predicción de abandono de clientes utilizando Scikit-Learn.",
    version="1.0.0"
)

# Carga segura del modelo serializado para evitar caídas catastróficas en el despliegue
try:
    pipeline_predictor = joblib.load("pipeline_churn.joblib")
except Exception as e:
    pipeline_predictor = None
    print(f"🚨 ERROR CRÍTICO DE ARRANQUE: No se pudo cargar el modelo 'pipeline_churn.joblib'. Detalle: {e}")


# 1. CONTRATO FORMAL DE DATOS (Pydantic Schema)
# Reemplaza el 'dict' genérico por validación de tipos estricta para los 15 parámetros de negocio.
class ClienteInput(BaseModel):
    customer_age: int = Field(..., description="Edad del cliente", ge=18, le=100)
    tenure_months: int = Field(..., description="Meses de antigüedad en la empresa", ge=0)
    monthly_charge: float = Field(..., description="Cargo mensual facturado", ge=0.0)
    total_charges: float = Field(..., description="Cargos totales acumulados", ge=0.0)
    support_tickets: int = Field(..., description="Tickets de soporte técnico abiertos", ge=0)
    late_payments: int = Field(..., description="Cantidad de pagos atrasados registrados", ge=0)
    avg_monthly_usage_gb: float = Field(..., description="Consumo promedio de internet en GB", ge=0.0)
    has_streaming: int = Field(..., description="Indica si posee servicio de streaming (0 o 1)", ge=0, le=1)
    has_security_pack: int = Field(..., description="Indica si posee pack de seguridad (0 o 1)", ge=0, le=1)
    is_promo: int = Field(..., description="Indica si el cliente entró por promoción (0 o 1)", ge=0, le=1)
    num_products: int = Field(..., description="Cantidad de productos contratados", ge=1)
    # IMPORTANTE: estos valores deben coincidir EXACTAMENTE con las categorías
    # vistas por el modelo durante el entrenamiento (ver churn_sintetico.csv).
    # Usar categorías en inglés (como en una entrega anterior) hace que el
    # OrdinalEncoder del pipeline las trate como "unknown" (unknown_value=-1)
    # para TODAS las variables categóricas, anulando su efecto en la predicción.
    contract_type: Literal["mensual", "anual", "bianual"] = Field(
        ..., description="Tipo de contrato vigente"
    )
    payment_method: Literal["debito", "credito", "efectivo", "transferencia"] = Field(
        ..., description="Método de pago utilizado"
    )
    internet_service: Literal["fibra", "cable", "movil", "ninguno"] = Field(
        ..., description="Tipo de tecnología de internet"
    )
    region: Literal["centro", "norte", "sur", "oeste"] = Field(
        ..., description="Región geográfica del cliente"
    )

    # Configuración de ejemplo para pruebas interactivas en la documentación técnica
    model_config = {
        "json_schema_extra": {
            "example": {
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
        }
    }


@app.get("/", status_code=status.HTTP_200_OK)
def saludo():
    """Endpoint base de bienvenida e información del servicio."""
    return {
        "sistema": "Módulo Backend - Predicción de Churn",
        "estado": "Operacional",
        "documentacion": "/docs"
    }


# 2. ENDPOINT DE SALUD (Health Check)
# Requisito indispensable en entornos MLOps y orquestadores de contenedores.
@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """Valida que la infraestructura responda y el modelo esté correctamente cargado en memoria."""
    if pipeline_predictor is not None:
        return {
            "status": "healthy",
            "model_loaded": True,
            "environment": os.getenv("DOCKER_CONTAINER", "false")
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio no está saludable: El archivo del modelo ('pipeline_churn.joblib') no pudo ser cargado en memoria."
        )


# 3. ENDPOINT DE INFERENCIA MEJORADO
# Utiliza códigos de estado HTTP semánticos y esquemas estructurados.
@app.post("/predecir", status_code=status.HTTP_200_OK)
def pedir_prediccion(datos: ClienteInput):
    """Recibe los datos validados del cliente, procesa la inferencia en el pipeline y retorna el resultado."""
    if pipeline_predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio no disponible: El modelo predictivo no se encuentra cargado en el servidor."
        )
    
    try:
        # Convertimos de forma segura el esquema estructurado de Pydantic a un diccionario
        datos_dict = datos.model_dump()
        
        # Transformamos en DataFrame para que el pipeline de Scikit-Learn conserve los nombres de columnas
        df_entrada = pd.DataFrame([datos_dict])
        
        # Ejecución del pipeline de Machine Learning
        prediccion = pipeline_predictor.predict(df_entrada)
        
        # Retorno exitoso formal
        return {"resultado": int(prediccion[0])}
        
    except Exception as e:
        # Si algo falla internamente, se levanta una verdadera excepción HTTP 500 (Internal Server Error)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno durante el procesamiento de la inferencia: {str(e)}"
        )