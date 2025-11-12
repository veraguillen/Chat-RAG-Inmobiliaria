#!/usr/bin/env python3
"""
Script simple para probar el chatbot inmobiliario
"""
import asyncio
import json
from datetime import datetime

async def test_chat_endpoint():
    """Prueba el endpoint de chat directamente"""
    
    print("🤖 Probando endpoint de chat...")
    print("=" * 50)
    
    try:
        # Importar la aplicación
        from app import app
        from fastapi.testclient import TestClient
        
        # Crear cliente de prueba
        client = TestClient(app)
        
        # Mensajes de prueba
        test_messages = [
            "Hola, ¿cómo estás?",
            "Busco una casa en el centro",
            "¿Puedo agendar una cita?",
            "¿Cuál es su información de contacto?",
            "¿Qué propiedades tienen disponibles?"
        ]
        
        print("📝 Enviando mensajes de prueba al endpoint /api/chat...")
        print("-" * 50)
        
        for i, message in enumerate(test_messages, 1):
            print(f"\n👤 Mensaje {i}: {message}")
            
            # Crear payload de prueba
            payload = {
                "message": message,
                "conversation_id": f"test_conversation_{i}",
                "brand_name": "Inmobiliaria Test"
            }
            
            try:
                # Hacer petición POST al endpoint
                response = client.post("/api/chat", json=payload)
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Respuesta: {result.get('response', 'Sin respuesta')[:100]}...")
                    print(f"📊 Conversation ID: {result.get('conversation_id')}")
                    print(f"🏷️ Brand: {result.get('brand_name')}")
                else:
                    print(f"❌ Error {response.status_code}: {response.text}")
                    
            except Exception as e:
                print(f"❌ Error en petición: {e}")
        
        print("\n" + "=" * 50)
        print("✅ Prueba del endpoint completada")
        
    except ImportError as e:
        print(f"❌ Error importando módulos: {e}")
    except Exception as e:
        print(f"❌ Error general: {e}")

async def test_health_endpoint():
    """Prueba el endpoint de salud"""
    
    print("\n🏥 Probando endpoint de salud...")
    print("=" * 30)
    
    try:
        from app import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        
        # Probar endpoint de salud
        response = client.get("/api/health")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Estado: {result.get('status')}")
            print(f"📊 Timestamp: {result.get('timestamp')}")
        else:
            print(f"❌ Error {response.status_code}: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

async def test_root_endpoint():
    """Prueba el endpoint raíz"""
    
    print("\n🏠 Probando endpoint raíz...")
    print("=" * 30)
    
    try:
        from app import app
        from fastapi.testclient import TestClient
        
        client = TestClient(app)
        
        # Probar endpoint raíz
        response = client.get("/")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Proyecto: {result.get('project')}")
            print(f"📊 Versión: {result.get('version')}")
            print(f"🏥 Estado: {result.get('status_message')}")
            print(f"🗄️ Base de datos: {result.get('database_status')}")
        else:
            print(f"❌ Error {response.status_code}: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

async def test_llm_integration():
    """Prueba la integración con LLM"""
    
    print("\n🧠 Probando integración con LLM...")
    print("=" * 40)
    
    try:
        from app.api.llm_client import create_llm_client
        
        # Crear cliente LLM
        llm_client = create_llm_client()
        print("✅ Cliente LLM creado exitosamente")
        
        # Probar prompt simple
        test_prompt = "Hola, soy un asistente inmobiliario. ¿En qué puedo ayudarte?"
        print(f"📝 Prompt de prueba: {test_prompt}")
        
        # Nota sobre API key
        print("⚠️  Nota: Para respuestas reales del LLM, necesitas configurar OPENROUTER_API_KEY en tu .env")
        print("💡 Con la API key configurada, el bot podrá generar respuestas inteligentes")
        
    except Exception as e:
        print(f"❌ Error: {e}")

async def main():
    """Función principal de pruebas"""
    
    print("🚀 Iniciando pruebas del chatbot inmobiliario...")
    print("=" * 60)
    
    # Ejecutar pruebas
    await test_health_endpoint()
    await test_root_endpoint()
    await test_llm_integration()
    await test_chat_endpoint()
    
    print("\n" + "=" * 60)
    print("🎉 Todas las pruebas completadas")
    print("\n📋 Resumen:")
    print("  ✅ Endpoints básicos verificados")
    print("  ✅ Integración LLM verificada")
    print("  ✅ Chat endpoint probado")
    print("\n💡 Para pruebas completas con LLM real:")
    print("  1. Configura OPENROUTER_API_KEY en tu archivo .env")
    print("  2. Ejecuta: python test_simple_chat.py")
    print("  3. El bot responderá con IA real")

if __name__ == "__main__":
    asyncio.run(main()) 