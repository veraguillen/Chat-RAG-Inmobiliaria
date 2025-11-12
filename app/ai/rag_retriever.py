# app/ai/rag_retriever.py - Stub para desarrollo sin RAG
"""
Stub del módulo rag_retriever para desarrollo sin RAG
Este archivo permite que la aplicación funcione sin el sistema RAG completo
"""

import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

# Variable global para indicar que LangChain no está disponible
LANGCHAIN_OK = False

async def load_rag_components(db_engine=None):
    """
    Stub para cargar componentes RAG
    En modo desarrollo sin RAG, retorna None
    """
    logger.info("RAG: Modo desarrollo - componentes RAG no cargados")
    return None

async def verify_vector_db_access():
    """
    Stub para verificar acceso a base de datos vectorial
    En modo desarrollo sin RAG, retorna éxito simulado
    """
    logger.info("RAG: Modo desarrollo - verificación de vector DB simulada")
    return {
        "success": True,
        "message": "Modo desarrollo - RAG deshabilitado",
        "details": "Sistema RAG no disponible en modo desarrollo"
    }

async def search_relevant_documents(query: str, k: int = 4, **kwargs) -> List[Dict[str, Any]]:
    """
    Stub para búsqueda de documentos relevantes
    En modo desarrollo sin RAG, retorna lista vacía
    """
    logger.info(f"RAG: Búsqueda simulada para query: {query}")
    return []

def get_rag_status() -> Dict[str, Any]:
    """
    Obtiene el estado del sistema RAG
    En modo desarrollo, indica que RAG está deshabilitado
    """
    return {
        "enabled": False,
        "status": "disabled",
        "message": "RAG deshabilitado en modo desarrollo",
        "langchain_available": False
    }

# Funciones adicionales que podrían ser llamadas
async def initialize_embeddings():
    """Stub para inicializar embeddings"""
    logger.info("RAG: Inicialización de embeddings simulada")
    return None

async def create_vector_store():
    """Stub para crear vector store"""
    logger.info("RAG: Creación de vector store simulada")
    return None

def get_embedding_model():
    """Stub para obtener modelo de embeddings"""
    logger.info("RAG: Modelo de embeddings simulado")
    return None 