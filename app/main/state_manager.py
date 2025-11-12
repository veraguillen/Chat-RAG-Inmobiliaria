# app/main/state_manager.py
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta # timedelta para expiración de caché

# Importar modelos SQLAlchemy
from app.models.user_state import UserState
from app.models.interaction_models import Interaction
from app.models.appointment_models import Appointment
from app.utils.logger import logger

# --- Constantes de Estados ---
STAGE_MAIN_CHAT = "main_chat"  # Nuevo estado para chat principal sin selección de empresa
STAGE_SELECTING_BRAND = "selecting_brand"
STAGE_AWAITING_ACTION = "awaiting_action_choice"
STAGE_AWAITING_QUERY_FOR_RAG = "awaiting_query_for_rag"  # Estado para recibir la consulta después de seleccionar "Consultar información"
STAGE_MAIN_CHAT_RAG = "main_chat_rag"
STAGE_CALENDLY_INITIATE = "calendly_initiate"  # Estado para iniciar proceso de agendamiento
STAGE_PROVIDING_SCHEDULING_INFO = "providing_scheduling_info"
STAGE_COLLECTING_NAME = "collecting_name"
STAGE_COLLECTING_EMAIL = "collecting_email"
STAGE_COLLECTING_PHONE = "collecting_phone"
STAGE_COLLECTING_PURPOSE = "collecting_purpose"

# --- Gestión de Estado y Suscripción del Usuario ---
async def get_or_create_user_state(db_session: AsyncSession, user_id: str, platform: str, display_name: Optional[str] = None) -> UserState:
    """
    ✨ Encuentra o crea un perfil de usuario personalizado.
    Usa la combinación mágica de (user_id, platform) como llave única.
    """
    stmt = select(UserState).filter_by(user_id=user_id, platform=platform)
    result = await db_session.execute(stmt)
    user_state = result.scalar_one_or_none()
    
    current_time_utc = datetime.now(timezone.utc)

    if user_state is None:
        logger.info(f"Nuevo UserState para {platform}:{user_id}. Creando...")
        user_state = UserState(
            user_id=user_id,
            platform=platform,
            collected_name=display_name,
            stage=STAGE_MAIN_CHAT,  # Cambiado a STAGE_MAIN_CHAT
            is_subscribed=True,
            last_interaction_at=current_time_utc
        )
        db_session.add(user_state)
        try:
            await db_session.commit()
            await db_session.refresh(user_state)
            logger.info(f"Nuevo UserState creado y guardado para {platform}:{user_id}. ID: {user_state.id}, Stage: {user_state.stage}")
        except Exception as e:
            logger.error(f"Error al guardar nuevo UserState para {platform}:{user_id}: {e}", exc_info=True)
            await db_session.rollback()
            raise
    else:
        # Actualizar solo el timestamp y el nombre si es necesario
        user_state.last_interaction_at = current_time_utc
        if display_name and user_state.collected_name != display_name:
            user_state.collected_name = display_name
            db_session.add(user_state)
            try:
                await db_session.commit()
                logger.debug(f"Nombre de usuario actualizado para {platform}:{user_id}")
            except Exception as e:
                logger.error(f"Error al actualizar nombre de usuario {platform}:{user_id}: {e}", exc_info=True)
                await db_session.rollback()
        
        logger.debug(f"UserState existente para {platform}:{user_id}. Stage:'{user_state.stage}'. Timestamp actualizado.")
    
    return user_state

async def update_user_state_db(db_session: AsyncSession, user_state_obj: UserState, updates: Dict[str, Any]):
    """✨ Actualiza la magia detrás de escena para mantener fresca la experiencia del usuario."""
    updated_fields_log = {}
    changed_besides_timestamp = False
    user_key = f"{user_state_obj.platform}:{user_state_obj.user_id}"
    
    for key, value in updates.items():
        if hasattr(user_state_obj, key):
            current_value = getattr(user_state_obj, key)
            if current_value != value:
                setattr(user_state_obj, key, value)
                updated_fields_log[key] = value
                changed_besides_timestamp = True
        else:
            logger.warning(f"Intento de actualizar campo inexistente '{key}' en UserState para {user_key}.")
    
    user_state_obj.last_interaction_at = datetime.now(timezone.utc) # Asegurar que onupdate funcione o actualizar manualmente
    
    try:
        # Asegurar que obtenemos la referencia más reciente desde la DB
        db_user_state = await db_session.get(UserState, (user_state_obj.user_id, user_state_obj.platform))
        
        if db_user_state:
            # Actualizar también la referencia de DB directamente
            for key, value in updates.items():
                if hasattr(db_user_state, key):
                    setattr(db_user_state, key, value)
            db_user_state.last_interaction_at = user_state_obj.last_interaction_at
            
            await db_session.commit()
            
            if changed_besides_timestamp:
                logger.info(f"UserState actualizado para {user_key}: {updated_fields_log}")
            else:
                logger.debug(f"UserState timestamp actualizado para {user_key}")
        else:
            logger.warning(f"UserState no encontrado en DB para {user_key} durante actualización")
            
    except Exception as e:
        logger.error(f"Error al actualizar UserState para {user_key}: {e}", exc_info=True)
        await db_session.rollback()
        raise

async def reset_user_to_main_chat(db_session: AsyncSession, user_state_obj: UserState, force: bool = False):
    """Resetea el estado del usuario al chat principal."""
    user_key = f"{user_state_obj.platform}:{user_state_obj.user_id}"
    
    if force or user_state_obj.stage != STAGE_MAIN_CHAT:
        logger.info(f"Reseteando UserState para {user_key} a STAGE_MAIN_CHAT")
        await update_user_state_db(db_session, user_state_obj, {
            "stage": STAGE_MAIN_CHAT,
            "session_explicitly_ended": False
        })
    else:
        logger.debug(f"UserState para {user_key} ya está en STAGE_MAIN_CHAT")

async def update_user_subscription_status(db_session: AsyncSession, user_id: str, platform: str, is_subscribed: bool):
    """Actualiza el estado de suscripción del usuario."""
    stmt = select(UserState).filter_by(user_id=user_id, platform=platform)
    result = await db_session.execute(stmt)
    user_state = result.scalar_one_or_none()
    
    if user_state:
        user_state.is_subscribed = is_subscribed
        user_state.last_interaction_at = datetime.now(timezone.utc)
        await db_session.commit()
        logger.info(f"Estado de suscripción actualizado para {platform}:{user_id} -> {is_subscribed}")
    else:
        logger.warning(f"UserState no encontrado para actualizar suscripción: {platform}:{user_id}")

async def is_user_subscribed(db_session: AsyncSession, user_id: str, platform: str) -> bool:
    """Verifica si el usuario está suscrito."""
    stmt = select(UserState).filter_by(user_id=user_id, platform=platform)
    result = await db_session.execute(stmt)
    user_state = result.scalar_one_or_none()
    
    if user_state:
        return user_state.is_subscribed
    else:
        logger.warning(f"UserState no encontrado para verificar suscripción: {platform}:{user_id}")
        return False

# --- Gestión del Historial de Conversación ---
async def get_conversation_history(db_session: AsyncSession, user_id: str, platform: str) -> List[Dict[str, str]]:
    """Obtiene el historial de conversación del usuario."""
    # TODO: Implementar lógica de historial de conversación
    return []

async def add_to_conversation_history(db_session: AsyncSession, user_id: str, platform: str, 
                                   role: str, content: str, include_timestamp: bool = True):
    """Añade un mensaje al historial de conversación."""
    # TODO: Implementar lógica para añadir mensajes al historial
    pass

async def clear_conversation_history(db_session: AsyncSession, user_id: str, platform: str):
    """Limpia el historial de conversación del usuario."""
    # TODO: Implementar lógica para limpiar historial
    pass

async def remove_last_user_message_from_history(user_key: str):
    """Elimina el último mensaje del usuario del historial."""
    # TODO: Implementar lógica para eliminar último mensaje
    pass

# --- Funciones de compatibilidad ---
async def reset_user_to_brand_selection(db_session: AsyncSession, user_state_obj: UserState, force: bool = False):
    """Función de compatibilidad que redirige a reset_user_to_main_chat."""
    await reset_user_to_main_chat(db_session, user_state_obj, force)

async def get_company_selection_message(db_session: AsyncSession, user_state_obj: UserState) -> str:
    """Función de compatibilidad que retorna mensaje de bienvenida."""
    return "¡Hola! Soy tu asistente inmobiliario. ¿En qué puedo ayudarte hoy?"

async def get_action_selection_message(company_name: Optional[str], user_state_obj: UserState) -> Dict[str, Any]:
    """Función de compatibilidad que retorna mensaje de acciones disponibles."""
    return {
        "text": "¿En qué puedo ayudarte hoy?",
        "buttons": [
            {"id": "action_properties", "title": "🏠 Buscar Propiedades"},
            {"id": "action_schedule", "title": "🗓️ Agendar Cita"},
            {"id": "action_contact", "title": "📞 Información de Contacto"}
        ]
    }

async def get_user_state_details(db_session: AsyncSession, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
    """Obtiene detalles del estado del usuario."""
    stmt = select(UserState).filter_by(user_id=user_id, platform=platform)
    result = await db_session.execute(stmt)
    user_state = result.scalar_one_or_none()
    
    if user_state:
        return {
            "user_id": user_state.user_id,
            "platform": user_state.platform,
            "stage": user_state.stage,
            "is_subscribed": user_state.is_subscribed,
            "collected_name": user_state.collected_name,
            "collected_email": user_state.collected_email,
            "collected_phone": user_state.collected_phone,
            "purpose_of_inquiry": user_state.purpose_of_inquiry,
            "last_interaction_at": user_state.last_interaction_at.isoformat() if user_state.last_interaction_at else None
        }
    return None
