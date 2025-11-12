#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script para regenerar el archivo .env con la configuración correcta para WhatsApp Business API.
Soluciona problemas de codificación y asegura que los tokens estén correctamente formateados.
"""

import os
import sys
from getpass import getpass
import re

def clean_token(token):
    """Limpia un token para asegurar que no tiene caracteres especiales o espacios"""
    if not token:
        return ""
    # Eliminar espacios al inicio y final
    token = token.strip()
    # Reemplazar caracteres no ASCII con su equivalente o eliminarlos
    token = re.sub(r'[^\x00-\x7F]+', '', token)
    return token

def main():
    print("\n" + "="*50)
    print("REGENERACIÓN DE ARCHIVO .ENV PARA WHATSAPP")
    print("="*50 + "\n")
    
    env_path = os.path.join(os.getcwd(), ".env")
    backup_path = os.path.join(os.getcwd(), ".env.backup")
    
    # Hacer backup del archivo .env existente si existe
    if os.path.exists(env_path):
        try:
            with open(env_path, 'rb') as f_in:
                content = f_in.read()
                
            with open(backup_path, 'wb') as f_out:
                f_out.write(content)
                
            print(f"✓ Backup del archivo .env original creado en {backup_path}")
        except Exception as e:
            print(f"⚠️ No se pudo hacer backup del archivo original: {str(e)}")
    
    # Solicitar los valores necesarios
    print("\nIntroduce los valores para las variables de entorno:")
    
    whatsapp_access_token = getpass("WHATSAPP_ACCESS_TOKEN (no se mostrará mientras escribes): ")
    whatsapp_verify_token = input("WHATSAPP_VERIFY_TOKEN: ")
    whatsapp_phone_id = input("WHATSAPP_PHONE_NUMBER_ID: ")
    
    # Limpiar los valores
    whatsapp_access_token = clean_token(whatsapp_access_token)
    whatsapp_verify_token = clean_token(whatsapp_verify_token)
    whatsapp_phone_id = clean_token(whatsapp_phone_id)
    
    # Crear el contenido del archivo .env
    env_content = f"""# Archivo .env regenerado para WhatsApp Business API
# Generado automáticamente por fix_env.py

# Tokens para WhatsApp Business API
WHATSAPP_ACCESS_TOKEN={whatsapp_access_token}
WHATSAPP_VERIFY_TOKEN={whatsapp_verify_token}
WHATSAPP_PHONE_NUMBER_ID={whatsapp_phone_id}

# URL base para webhooks (opcional)
# BASE_URL=https://tu-dominio.com

"""
    
    # Guardar el archivo con codificación UTF-8
    try:
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print(f"\n✓ Archivo .env generado correctamente con codificación UTF-8 en {env_path}")
    except Exception as e:
        print(f"\n❌ Error al generar el archivo .env: {str(e)}")
        return
    
    print("\n" + "="*50)
    print("IMPORTANTE: META WEBHOOK VERIFICATION")
    print("="*50)
    print("\nAsegúrate que el valor de WHATSAPP_VERIFY_TOKEN:")
    print(f"  '{whatsapp_verify_token}'")
    print("\nCoincida EXACTAMENTE con el configurado en Meta Developer Portal.")
    print("\nSi no coinciden, el webhook no funcionará correctamente.")
    print("="*50)
    
    print("\n✓ Proceso completado. Reinicia la aplicación para aplicar los cambios.")

if __name__ == "__main__":
    main()
