import pytest
from fastapi.testclient import TestClient
from app_churn import app

# Creamos un cliente de pruebas para simular las peticiones a FastAPI
client = TestClient(app)

def test_read_root():
    """Prueba que el endpoint base responda correctamente y exponga la info esperada."""
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["estado"] == "Operacional"
    assert body["documentacion"] == "/docs"

def test_predict_endpoint():
    """Prueba que el endpoint de predicción reciba datos y responda un resultado"""
    payload = {
        "customer_age": 45,
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 0,
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "mensual",
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 200
    assert "resultado" in response.json()


def test_health_endpoint():
    """Prueba que /health exista y devuelva la estructura esperada.
    Si el modelo está cargado devuelve 200, si no, 503 (no debe romper con 404/500)."""
    response = client.get("/health")
    assert response.status_code in (200, 503)
    body = response.json()
    if response.status_code == 200:
        assert body["model_loaded"] is True
    else:
        assert "detail" in body


def test_predict_campo_faltante():
    """Payload sin un campo obligatorio (customer_age) debe ser rechazado con 422,
    no procesado como si faltara un dato cualquiera."""
    payload = {
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 0,
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "mensual",
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
        # falta customer_age a propósito
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 422


def test_predict_tipo_incorrecto():
    """customer_age como texto en vez de número entero: Pydantic debe rechazarlo
    en vez de intentar procesarlo silenciosamente."""
    payload = {
        "customer_age": "cuarenta y cinco",  # tipo incorrecto a propósito
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 0,
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "mensual",
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 422


def test_predict_rango_invalido():
    """customer_age fuera del rango permitido (ge=18, le=100).
    Prueba que las restricciones de negocio, no solo el tipo, se validan."""
    payload = {
        "customer_age": 5,  # fuera de rango a propósito (mínimo es 18)
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 0,
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "mensual",
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 422


def test_predict_binario_invalido():
    """has_streaming solo admite 0 o 1. Enviar 5 debe ser rechazado."""
    payload = {
        "customer_age": 45,
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 5,  # inválido a propósito (solo se permite 0 o 1)
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "mensual",
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 422


def test_predict_categoria_desconocida():
    """contract_type debe pertenecer a un conjunto cerrado de valores.
    Una categoría inventada debe ser rechazada, no aceptada como texto libre."""
    payload = {
        "customer_age": 45,
        "tenure_months": 12,
        "monthly_charge": 50.0,
        "total_charges": 600.0,
        "support_tickets": 1,
        "late_payments": 0,
        "avg_monthly_usage_gb": 15.0,
        "has_streaming": 0,
        "has_security_pack": 1,
        "is_promo": 0,
        "num_products": 2,
        "contract_type": "Contrato_Inventado",  # categoría inexistente a propósito
        "payment_method": "debito",
        "internet_service": "fibra",
        "region": "centro"
    }
    response = client.post("/predecir", json=payload)
    assert response.status_code == 422