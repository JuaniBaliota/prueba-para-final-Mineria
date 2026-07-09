import os
import streamlit as st
import requests

st.title("🔮 Predicción de Abandono (Churn) de Clientes")
st.write("Completa los datos del cliente para saber si se va a dar de baja.")

# --- LA MODIFICACIÓN CLAVE ---
# Si estamos en Docker, usaremos la URL 'http://backend:8080/predecir'.
# Si estamos en local (sin variable), usaremos 'http://127.0.0.1:8080/predecir'.
API_URL = os.getenv("API_URL", "http://127.0.0.1:8080/predecir")

# Componentes de entrada (Ahora con selectores categóricos profesionales)
customer_age = st.number_input("Edad del Cliente", min_value=18, max_value=100, value=45)
tenure_months = st.number_input("Meses de Antigüedad", min_value=0, max_value=120, value=1)
monthly_charge = st.number_input("Cargo Mensual ($)", min_value=0.0, value=500.0)
total_charges = st.number_input("Cargos Totales ($)", min_value=0.0, value=500.0)
support_tickets = st.number_input("Tickets de Soporte Abiertos", min_value=0, value=2)
late_payments = st.number_input("Pagos Atrasados", min_value=0, value=0)
avg_monthly_usage_gb = st.number_input("Consumo de Internet Promedio (GB)", min_value=0.0, value=10.0)

has_streaming = st.selectbox("¿Tiene Streaming?", options=[0, 1], format_func=lambda x: "Sí" if x == 1 else "No")
has_security_pack = st.selectbox("¿Tiene Pack de Seguridad?", options=[0, 1], format_func=lambda x: "Sí" if x == 1 else "No")
is_promo = st.selectbox("¿Es de Promoción?", options=[0, 1], format_func=lambda x: "Sí" if x == 1 else "No")
num_products = st.number_input("Cantidad de Productos", min_value=1, max_value=10, value=2)

# Selectores para variables categóricas (Mejora solicitada por el profesor)
# NOTA: los valores deben coincidir EXACTAMENTE con las categorías vistas
# por el modelo durante el entrenamiento (dataset churn_sintetico.csv).
# Un mismatch acá hace que el OrdinalEncoder del pipeline trate estos
# valores como desconocidos y anule su efecto en la predicción.
contract_type = st.selectbox(
    "Tipo de Contrato",
    options=["mensual", "anual", "bianual"],
    format_func=lambda x: {"mensual": "Mensual", "anual": "Anual", "bianual": "Bianual"}[x]
)
payment_method = st.selectbox(
    "Método de Pago",
    options=["debito", "credito", "efectivo", "transferencia"],
    format_func=lambda x: {"debito": "Débito", "credito": "Crédito", "efectivo": "Efectivo", "transferencia": "Transferencia"}[x]
)
internet_service = st.selectbox(
    "Servicio de Internet",
    options=["fibra", "cable", "movil", "ninguno"],
    format_func=lambda x: {"fibra": "Fibra", "cable": "Cable", "movil": "Móvil", "ninguno": "Ninguno"}[x]
)
region = st.selectbox(
    "Región",
    options=["centro", "norte", "sur", "oeste"],
    format_func=lambda x: {"centro": "Centro", "norte": "Norte", "sur": "Sur", "oeste": "Oeste"}[x]
)

if st.button("🔥 Calcular Churn"):
    datos_cliente = {
        "customer_age": customer_age,
        "tenure_months": tenure_months,
        "monthly_charge": monthly_charge,
        "total_charges": total_charges,
        "support_tickets": support_tickets,
        "late_payments": late_payments,
        "avg_monthly_usage_gb": avg_monthly_usage_gb,
        "has_streaming": has_streaming,
        "has_security_pack": has_security_pack,
        "is_promo": is_promo,
        "num_products": num_products,
        "contract_type": contract_type,
        "payment_method": payment_method,
        "internet_service": internet_service,
        "region": region
    }
    
    try:
        # Se envía la petición con timeout para no dejar colgada la GUI
        respuesta = requests.post(API_URL, json=datos_cliente, timeout=10)
        
        if respuesta.status_code == 200:
            resultado = respuesta.json()
            if resultado["resultado"] == 1:
                st.error("🚨 ¡Alerta! El modelo predice que el cliente se va a dar de BAJA (Churn).")
            else:
                st.success("💚 ¡Buenas noticias! El modelo predice que el cliente se QUEDA.")
        else:
            st.error(f"Error en la API ({respuesta.status_code}): {respuesta.text}")
            
    except requests.exceptions.RequestException as e:
        st.error(f"No se pudo conectar con el backend en {API_URL}. Verifica que el contenedor esté corriendo. Error: {e}")