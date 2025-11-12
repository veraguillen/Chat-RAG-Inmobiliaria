# app/core/config_simple.py - Configuración simplificada para desarrollo
import os
from pathlib import Path
from typing import Optional, List
from pydantic import PostgresDsn, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Definición de rutas base
PROJECT_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT_DIR / "data"
LOG_DIR = PROJECT_ROOT_DIR / "logs"

class SimpleSettings(BaseSettings):
    """Configuración simplificada para desarrollo"""
    
    # Información del Proyecto
    PROJECT_NAME: str = "Chatbot Inmobiliaria"
    PROJECT_VERSION: str = "1.0.0"
    
    # Configuración del Servidor
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    PROJECT_SITE_URL: str = "http://localhost:8000"
    
    # Base de Datos
    DATABASE_URL: PostgresDsn = Field(default="postgresql://postgres:password@localhost:5432/chatvalerga")
    
    # LLM
    OPENROUTER_API_KEY: str = Field(default="test_api_key")
    OPENROUTER_MODEL_CHAT: str = "meta-llama/llama-3-8b-instruct"
    OPENROUTER_CHAT_ENDPOINT: str = "https://openrouter.ai/api/v1"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1000
    LLM_HTTP_TIMEOUT: float = 45.0
    
    # WhatsApp/Meta
    WHATSAPP_PHONE_NUMBER_ID: str = Field(default="test_phone_id")
    WHATSAPP_ACCESS_TOKEN: str = Field(default="test_token")
    WHATSAPP_VERIFY_TOKEN: str = Field(default="test_verify", validation_alias="VERIFY_TOKEN")
    META_API_VERSION: str = "v22.0"
    
    # CORS - Simplificado
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # RAG
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-mpnet-base-v2"
    VECTOR_COLLECTION_NAME: str = "chatbot_docs_v1"
    RAG_DEFAULT_K: int = 4
    RAG_K_FETCH_MULTIPLIER: int = 1
    CHUNK_SIZE: int = 1200
    CHUNK_OVERLAP: int = 150
    RAG_SIMILARITY_THRESHOLD: float = 0.3
    
    # Caché
    CACHE_TTL: int = 3600
    
    # Palabras clave de salida
    EXIT_CONVERSATION_KEYWORDS: List[str] = ["salir", "adiós", "cancelar", "terminar"]
    
    # Rutas de directorios
    @property
    def LOG_DIR_PATH(self) -> Path:
        return LOG_DIR

    @property
    def DATA_DIR_PATH(self) -> Path:
        return DATA_DIR

    # Configuración de Pydantic
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

# Crear directorios necesarios
LOG_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Instancia global
try:
    settings = SimpleSettings()
    print(f"✅ Configuración simple cargada: {settings.PROJECT_NAME} v{settings.PROJECT_VERSION}")
except Exception as e:
    print(f"❌ Error al cargar configuración simple: {e}")
    settings = None 