"""
API de Chat Principal - Integración de RAG, Prompts y LLM

Este módulo proporciona el endpoint principal para el chat que integra:
- Recuperación de documentos relevantes (RAG)
- Prompts personalizados por marca
- Generación de respuestas con LLM
"""

import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

from app.utils.logger import logger
# from app.ai.rag_retriever import search_relevant_documents  # RAG eliminado durante refactorización
# from app.ai.rag_prompt_builder import BRAND_PROFILES, normalize_brand_name_for_search  # RAG eliminado
from app.api.llm_client import generate_chat_completion

# Crear router para chat
chat_router = APIRouter(prefix="/api/chat", tags=["Chat API"])

class ChatRequest(BaseModel):
    """Modelo para solicitudes de chat con soporte para información de usuario y contexto de marca"""
    message: str
    conversation_id: str
    brand_name: Optional[str] = None
    user_info: Optional[Dict[str, Any]] = None

@chat_router.post("")
async def process_chat(request: Request, chat_request: ChatRequest):
    """
    Endpoint principal de chat simplificado para single-tenant
    
    El flujo es:
    1. Construcción del prompt para asistente inmobiliario
    2. Generación de respuesta con LLM
    """
    logger.info(f"CHAT: Procesando mensaje para conversación: {chat_request.conversation_id}")
    
    try:
        # Preparar mensaje del sistema para asistente inmobiliario
        system_message = """Eres un asistente inmobiliario profesional y experto. Tu función es ayudar a los clientes con:

- Información sobre propiedades disponibles
- Asesoramiento sobre compra, venta o alquiler
- Explicación de procesos inmobiliarios
- Recomendaciones personalizadas según las necesidades del cliente

INSTRUCCIONES:
- Sé profesional pero amigable
- Proporciona información clara y precisa
- Si no tienes información específica, sugiere contactar directamente
- Mantén un tono de confianza y experiencia

INFORMACIÓN DE CONTACTO:
Para consultas específicas sobre propiedades o citas, puedes contactar directamente con nuestro equipo de ventas."""

        # Generar respuesta con LLM
        llm_response = await generate_chat_completion(
            system_message=system_message,
            user_message=chat_request.message
        )
        
        # Construir respuesta
        return {
            "response": llm_response,
            "conversation_id": chat_request.conversation_id,
            "brand_name": "Inmobiliaria",
            "documents_retrieved": 0,  # RAG eliminado
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"CHAT: Error al procesar consulta: {str(e)}", exc_info=True)
        error_response = "Lo siento, ha ocurrido un problema al procesar tu consulta. Por favor, intenta de nuevo."
        
        raise HTTPException(
            status_code=500, 
            detail={
                "error": str(e),
                "fallback_message": error_response
            }
        )
