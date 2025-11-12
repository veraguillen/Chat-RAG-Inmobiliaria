"""
Script de diagnóstico y corrección para WhatsApp Business API
Este script independiente verifica y repara problemas comunes en la integración
"""
import os
import sys
import json
import requests
from dotenv import load_dotenv

# Cargar variables de entorno directamente
load_dotenv()

print("\n" + "="*70)
print("DIAGNÓSTICO Y REPARACIÓN DE INTEGRACIÓN WHATSAPP BUSINESS API")
print("="*70 + "\n")

def check_env_vars():
    """Verifica las variables de entorno críticas para WhatsApp"""
    critical_vars = [
        "WHATSAPP_ACCESS_TOKEN",
        "WHATSAPP_VERIFY_TOKEN", 
        "WHATSAPP_PHONE_NUMBER_ID"
    ]
    
    missing = []
    for var in critical_vars:
        value = os.getenv(var)
        if not value:
            missing.append(var)
            print(f"❌ {var}: FALTA")
        else:
            masked = value[:4] + "*****" + value[-4:] if len(value) > 10 else "****"
            print(f"✅ {var}: {masked}")
    
    return missing

def verify_token_validity():
    """Verifica si el token de acceso es válido haciendo una llamada de prueba"""
    token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    
    if not token or not phone_id:
        print("❌ No se puede verificar token sin WHATSAPP_ACCESS_TOKEN o WHATSAPP_PHONE_NUMBER_ID")
        return False
    
    url = f"https://graph.facebook.com/v18.0/{phone_id}"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        print("\nVerificando token con Meta API...")
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            print(f"✅ Token válido - Respuesta: HTTP {response.status_code}")
            return True
        else:
            error_data = response.json() if response.text else {"error": {"message": "Unknown error"}}
            print(f"❌ Token inválido o sin permisos - Respuesta: HTTP {response.status_code}")
            print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
            return False
    except Exception as e:
        print(f"❌ Error al verificar token: {e}")
        return False

def test_send_message():
    """Intenta enviar un mensaje de prueba a través de la API"""
    token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    destination = input("\nIngresa número de teléfono para prueba (con código país, ej: 5491112345678): ").strip()
    
    if not destination:
        print("❌ No se ingresó número de destino")
        return False
    
    url = f"https://graph.facebook.com/v18.0/{phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": destination,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": "🔧 Este es un mensaje de prueba de diagnóstico WhatsApp."
        }
    }
    
    try:
        print(f"\nEnviando mensaje de prueba a {destination}...")
        response = requests.post(url, headers=headers, json=data)
        
        print(f"Respuesta HTTP: {response.status_code}")
        result = response.json()
        print(f"Respuesta: {json.dumps(result, indent=2)}")
        
        if response.status_code == 200:
            print("✅ Mensaje enviado correctamente")
            return True
        else:
            print("❌ Error al enviar mensaje")
            return False
    except Exception as e:
        print(f"❌ Excepción al enviar mensaje: {e}")
        return False

def verify_webhook_url():
    """Verifica la configuración del webhook"""
    print("\nCONFIGURACIÓN DE WEBHOOK")
    print("------------------------")
    
    base_url = input("Ingresa la URL base del servidor (ej: https://tudominio.com): ").strip()
    if not base_url:
        print("❌ No se ingresó URL base")
        return
    
    verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")
    
    # Construir URLs de webhook
    webhook_url = f"{base_url}/webhook"
    
    print(f"\nURL de Webhook: {webhook_url}")
    print(f"Token de verificación: {verify_token[:4]}****{verify_token[-4:] if verify_token else ''}")
    
    print("\nPasos para verificar webhook en Meta Developer Portal:")
    print("1. Ve a https://developers.facebook.com/apps/")
    print("2. Selecciona tu app y ve a 'WhatsApp > Configuración'")
    print("3. En 'Webhooks', asegúrate que la URL configurada sea EXACTAMENTE:")
    print(f"   {webhook_url}")
    print("4. El token de verificación debe coincidir con WHATSAPP_VERIFY_TOKEN en tu .env")
    
    # Intentar verificar el webhook
    try:
        print("\nIntentando verificación local del webhook...")
        params = {
            "hub.mode": "subscribe",
            "hub.verify_token": verify_token,
            "hub.challenge": "challenge_code"
        }
        response = requests.get(webhook_url, params=params)
        
        if response.status_code == 200:
            if response.text == "challenge_code":
                print("✅ Webhook responde correctamente a la verificación")
            else:
                print(f"⚠️ Webhook respondió con código 200 pero no devolvió el challenge esperado: {response.text}")
        else:
            print(f"❌ Webhook no responde correctamente: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ No se pudo conectar al webhook: {e}")

def check_env_file():
    """Verifica si el archivo .env existe y tiene las variables necesarias"""
    env_path = os.path.join(os.getcwd(), ".env")
    
    print("\nRevisando archivo .env")
    if not os.path.exists(env_path):
        print(f"❌ Archivo .env no encontrado en {env_path}")
        create_env = input("¿Quieres crear un archivo .env básico? (s/n): ").lower() == 's'
        
        if create_env:
            with open(env_path, 'w') as f:
                f.write("# Variables para WhatsApp Business API\n")
                f.write("WHATSAPP_ACCESS_TOKEN=\n")
                f.write("WHATSAPP_VERIFY_TOKEN=\n")
                f.write("WHATSAPP_PHONE_NUMBER_ID=\n")
            print(f"✅ Archivo .env creado en {env_path}")
        return False
    
    print(f"✅ Archivo .env encontrado en {env_path}")
    
    # Leer contenido para verificar
    with open(env_path, 'r') as f:
        content = f.read()
    
    needed_vars = ["WHATSAPP_ACCESS_TOKEN", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_PHONE_NUMBER_ID"]
    missing = []
    
    for var in needed_vars:
        if var not in content:
            missing.append(var)
    
    if missing:
        print(f"⚠️ Variables faltantes en .env: {', '.join(missing)}")
        return False
    
    return True

def main():
    """Función principal"""
    print("Verificando variables de entorno críticas...")
    missing_vars = check_env_vars()
    
    if missing_vars:
        print(f"\n❌ Faltan variables críticas: {', '.join(missing_vars)}")
        check_env_file()
        print("\n⚠️ Por favor configura las variables faltantes en el archivo .env y reinicia la aplicación")
    else:
        print("\n✅ Variables de entorno críticas encontradas")
        
        # Verificar validez del token
        token_valid = verify_token_validity()
        
        if token_valid:
            # Opciones adicionales
            print("\nSelecciona una opción para continuar:")
            print("1. Probar envío de mensaje")
            print("2. Verificar configuración de webhook")
            print("3. Salir")
            
            choice = input("\nOpción (1-3): ").strip()
            
            if choice == "1":
                test_send_message()
            elif choice == "2":
                verify_webhook_url()
            else:
                print("Saliendo...")
        else:
            print("\n⚠️ Por favor revisa tu token de acceso y asegúrate de que tiene los permisos correctos")
    
    print("\n" + "="*70)
    print("DIAGNÓSTICO FINALIZADO")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
