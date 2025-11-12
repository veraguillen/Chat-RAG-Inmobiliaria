# app/main/webhook_handler.py
from __future__ import annotations

import re
import httpx

# Palabras para detección de contenido inapropiado
INAPPROPRIATE_WORDS = [
    "tonto", "estúpido", "idiota", "imbécil", "inútil", "basura", "mierda",
    "pendejo", "estupidez", "incompetente", "ridículo", "absurdo", "pésimo",
    "basura", "porquería", "malo", "horrible", "patetico", "odio", "detesto",
    "no sirves", "no funciona", "no entiende", "aprende", "no sabes"
]

# Conjunto de palabras clave para reiniciar la conversación
RESET_KEYWORDS = {"menu", "menú", "reiniciar", "reset", "cancelar", "volver"}

# Conjunto de palabras clave para salir/terminar la conversación
EXIT_KEYWORDS = {"salir", "adios", "adiós", "chao", "hasta luego", "terminar", "finalizar"}

# Palabras clave que pueden indicar intención de agendar
SCHEDULING_KEYWORDS = {
    "agendar", "cita", "reunión", "reunir", "hablar", "charlar", "conversar", "calendario", 
    "programar", "fecha", "hora", "disponible", "disponibilidad", "llamada", "disponibles",
    "cuando", "cuándo", "agendar cita", "quiero agendar", "calendly", "agenda", "reuniones",
    "atendiendo", "horario", "horarios", "consulta", "consultar", "llamarme", "videollamada",
    "consultoría", "consultoria", "zoom", "meet", "teams"
}

# Palabras clave que pueden indicar solicitud de información de contacto
CONTACT_INFO_KEYWORDS = {
    "contacto", "contactar", "comunicar", "comunicarme", "email", "correo", "teléfono", "telefono",
    "whatsapp", "número", "numero", "celular", "móvil", "movil", "dirección", "direccion", 
    "ubicación", "ubicacion", "sitio web", "página", "pagina", "sitio", "web", "redes sociales",
    "facebook", "instagram", "twitter", "linkedin", "contactarles", "contactarlos", "contactarte",
    "datos de contacto", "información de contacto", "contactarme", "cómo contacto", "como contacto",
    "cómo les contacto", "como les contacto", "cómo te contacto", "como te contacto",
    "donde los encuentro", "dónde los encuentro", "donde los hallo", "dónde los hallo",
    "donde puedo encontrarlos", "dónde puedo encontrarlos", "manera de contactar"
}

# Palabras clave para búsqueda de propiedades
PROPERTY_SEARCH_KEYWORDS = {
    "propiedad", "casa", "departamento", "apartamento", "terreno", "local", "oficina",
    "venta", "renta", "alquiler", "comprar", "vender", "buscar", "encontrar",
    "precio", "ubicación", "habitaciones", "baños", "metros", "área", "zona",
    "recomendación", "recomendaciones", "sugerencia", "opciones"
}

def _contains_contact_info_keywords(text: str) -> bool:
    """Detecta si el texto contiene palabras clave relacionadas con solicitud de información de contacto."""
    text_normalized = text.lower()
    
    # Buscar coincidencias exactas de palabras clave
    if any(keyword in text_normalized for keyword in CONTACT_INFO_KEYWORDS):
        return True
    
    # Patrones de frases comunes para solicitar contacto
    contact_phrases = [
        "como (te|los|les) (puedo )?contact",  # Cómo los contacto, cómo te puedo contactar, etc.
        "(datos|informacion|información) (de |para )?contacto",
        "(medio|forma|manera) (de |para )?contact",
        "(quiero|necesito|me gustaria|me gustaría) contacta",
        "(como|cómo) (puedo )?(comunicarme|contactar)"
    ]
    
    # Buscar patrones usando expresiones regulares
    for pattern in contact_phrases:
        if re.search(pattern, text_normalized):
            return True
            
    return False

def _contains_scheduling_keywords(text: str) -> bool:
    """Detecta si el texto contiene palabras clave relacionadas con agendamiento."""
    text_normalized = text.lower()
    return any(keyword in text_normalized for keyword in SCHEDULING_KEYWORDS)

def _contains_property_search_keywords(text: str) -> bool:
    """Detecta si el texto contiene palabras clave relacionadas con búsqueda de propiedades."""
    text_normalized = text.lower()
    return any(keyword in text_normalized for keyword in PROPERTY_SEARCH_KEYWORDS)

def contains_inappropriate_content(text: str) -> bool:
    """
    Detecta si un texto contiene palabras inapropiadas o insultos.
    
    Args:
        text: El texto a analizar
        
    Returns:
        True si contiene contenido inapropiado, False en caso contrario
    """
    text_lower = text.lower()
    
    # Verificar insultos directos
    for word in INAPPROPRIATE_WORDS:
        if word in text_lower:
            return True
            
    # Verificar frases de frustración
    frustration_patterns = [
        r"\bque (?:mal|pesimo|horrible)\b",
        r"\bno (?:sirves|funciona|entiendes?)\b",
        r"\best[aá]s (?:mal|equivocad[oa]|confundid[oa])\b",
        r"\beres (?:un[ao]? )?(?:ton|idiot|estupid|inutil)"
    ]
    
    for pattern in frustration_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False

# Import state constants from state_manager
from app.main.state_manager import (
    STAGE_MAIN_CHAT,
    STAGE_COLLECTING_NAME,
    STAGE_COLLECTING_EMAIL,
    STAGE_COLLECTING_PHONE,
    STAGE_COLLECTING_PURPOSE,
    STAGE_PROVIDING_SCHEDULING_INFO,
    remove_last_user_message_from_history
)
from typing import Dict, Any, Optional, List, Union, Set, TYPE_CHECKING
from datetime import date, timedelta, datetime, timezone
from unidecode import unidecode

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

# Importaciones de la aplicación
from app.core.config import settings
from app.utils.logger import logger
import app.utils.validation_utils as local_validators

# Importaciones condicionales para evitar importaciones circulares
if TYPE_CHECKING:
    from app.models.webhook_models import WhatsAppMessage

async def get_property_recommendations(user_query: str, db_session: AsyncSession) -> str:
    """
    Obtiene recomendaciones de propiedades basadas en la consulta del usuario.
    
    Args:
        user_query: Consulta del usuario
        db_session: Sesión de base de datos
        
    Returns:
        Respuesta con recomendaciones de propiedades
    """
    try:
        from app.api.properties import get_property_recommendations as api_get_recommendations
        
        # Llamar al endpoint de recomendaciones
        properties = await api_get_recommendations(user_query=user_query, limit=3, db=db_session)
        
        if not properties:
            return f"Basándome en tu consulta '{user_query}', no encontré propiedades que se ajusten a tus necesidades en este momento. ¿Podrías intentar con otros criterios o contactar directamente con nosotros para una búsqueda personalizada?"
        
        # Formatear la respuesta
        response_parts = [f"Basándome en tu consulta '{user_query}', aquí tienes algunas opciones que podrían interesarte:"]
        
        for i, prop in enumerate(properties, 1):
            response_parts.append(f"\n{i}. *{prop.title}*")
            response_parts.append(f"   💰 {prop.currency} {prop.price:,.2f}")
            response_parts.append(f"   🏠 {prop.property_type.title()} en {prop.location}")
            
            if prop.bedrooms:
                response_parts.append(f"   🛏️ {prop.bedrooms} habitaciones")
            if prop.bathrooms:
                response_parts.append(f"   🚿 {prop.bathrooms} baños")
            if prop.area_m2:
                response_parts.append(f"   📏 {prop.area_m2} m²")
            
            if prop.description:
                desc = prop.description[:100] + "..." if len(prop.description) > 100 else prop.description
                response_parts.append(f"   📝 {desc}")
        
        response_parts.append("\n¿Te gustaría que te ayude a agendar una visita o necesitas más información sobre alguna de estas propiedades?")
        
        return "\n".join(response_parts)
        
    except Exception as e:
        logger.error(f"Error al obtener recomendaciones de propiedades: {e}", exc_info=True)
        return f"Basándome en tu consulta '{user_query}', te puedo ayudar a encontrar propiedades que se ajusten a tus necesidades. ¿Podrías especificar más detalles como ubicación, precio, tipo de propiedad o número de habitaciones?"

async def update_user_profile(
    db_session: AsyncSession,
    user_id: str,
    platform: str,
    profile_name: str
) -> None:
    """
    Actualiza la información del perfil del usuario en la base de datos.
    Si el usuario no existe, crea un nuevo registro.
    """
    from app.models.user_state import UserState
    try:
        # Buscar el usuario por ID y plataforma
        user_state = await db_session.get(UserState, (user_id, platform))
        
        if not user_state:
            # Si no existe, crear un nuevo registro
            user_state = UserState(
                user_id=user_id,
                platform=platform,
                collected_name=profile_name,
                is_subscribed=True,
                stage=STAGE_MAIN_CHAT
            )
            db_session.add(user_state)
        else:
            # Actualizar el nombre si es diferente
            if user_state.collected_name != profile_name:
                user_state.collected_name = profile_name
        
        await db_session.commit()
        logger.info(f"Perfil de usuario actualizado: {user_id} en {platform}")
        
    except Exception as e:
        logger.error(f"Error actualizando perfil de usuario {user_id}: {e}")
        await db_session.rollback()
        raise

async def _handle_contact_info_request() -> str:
    """Genera una respuesta con la información de contacto de la inmobiliaria."""
    try:
        # Obtener información de contacto desde la configuración
        company_name = getattr(settings, "INMOBILIARIA_NOMBRE", "Nuestra Inmobiliaria")
        contact_email = getattr(settings, "INMOBILIARIA_EMAIL", "")
        contact_phone = getattr(settings, "INMOBILIARIA_PHONE", "")
        website = getattr(settings, "INMOBILIARIA_WEBSITE", "")
        scheduling_url = getattr(settings, "CALENDLY_GENERAL_SCHEDULING_LINK", "")
        
        # Construir mensaje con la información de contacto
        message = f"*Información de contacto de {company_name}*\n\n"
        message += "Aquí tienes los datos disponibles para contactar:\n\n"
        
        # Siempre incluir el enlace de agendamiento
        if scheduling_url:
            message += f"🗓️ *Agendar una cita:* {scheduling_url}\n"
        
        # Incluir sitio web si está disponible
        if website:
            message += f"🌐 *Sitio web:* {website}\n"
            
        # Incluir email si está disponible
        if contact_email:
            message += f"📧 *Email:* {contact_email}\n"
            
        # Incluir teléfono si está disponible
        if contact_phone:
            message += f"📞 *Teléfono:* {contact_phone}\n"
            
        message += "\n¿Hay algo más en lo que pueda ayudarte?"
        return message
    except Exception as e:
        logger.error(f"Error al generar información de contacto: {str(e)}", exc_info=True)
        return "Disculpa, tuvimos un problema al recuperar la información de contacto. Por favor, intenta nuevamente más tarde."

async def _handle_providing_scheduling_info(
    db_session: AsyncSession, 
    current_user_state_obj: Any
) -> Optional[Union[str, Dict[str, Any]]]:
    """Maneja la provisión de información de agendamiento."""
    sender_user_id_for_log = f"{current_user_state_obj.platform}:{current_user_state_obj.user_id}"
    
    logger.info(f"_handle_providing_scheduling_info: Iniciando para usuario {sender_user_id_for_log}")

    if not settings.CALENDLY_EVENT_TYPE_URI or not settings.CALENDLY_API_KEY:
        logger.error(f"_handle_providing_scheduling_info: CRÍTICO - CALENDLY_EVENT_TYPE_URI o CALENDLY_API_KEY no están configurados. Usuario: {sender_user_id_for_log}")
        return "Lo siento, hay un problema con la configuración de nuestro sistema de agendamiento. Por favor, intenta más tarde."

    company_name = getattr(settings, "INMOBILIARIA_NOMBRE", "nuestro equipo")
    user_first_name = current_user_state_obj.collected_name.split()[0] if current_user_state_obj.collected_name else "tú"
    logger.debug(f"_handle_providing_scheduling_info: Compañía: '{company_name}', Nombre usuario: '{user_first_name}'")

    response_parts = [f"¡Genial, {user_first_name}! Me alegra poder ayudarte."]
    purpose = current_user_state_obj.purpose_of_inquiry
    if not purpose or purpose.startswith("🗓️") or purpose.startswith("❓"):
        purpose = "tu consulta"
    response_parts.append(f"Para coordinar tu cita sobre '{purpose}' con *{company_name}*, te comparto lo siguiente:")
    
    # Usar directamente CALENDLY_GENERAL_SCHEDULING_LINK para garantizar consistencia
    if hasattr(settings, "CALENDLY_GENERAL_SCHEDULING_LINK") and settings.CALENDLY_GENERAL_SCHEDULING_LINK:
        scheduling_link_url = settings.CALENDLY_GENERAL_SCHEDULING_LINK
        link_message_part = f"\n📌 *Aquí tienes el enlace para elegir el horario que mejor te convenga:*\n\n{scheduling_link_url}\n"
        logger.info(f"_handle_providing_scheduling_info: Usando enlace general de agendamiento: {scheduling_link_url}")
    else:
        logger.warning(f"_handle_providing_scheduling_info: No se pudo proporcionar enlace de agendamiento para {sender_user_id_for_log} porque CALENDLY_GENERAL_SCHEDULING_LINK no está configurado.")
        link_message_part = "\n❌ No pude generar un enlace de agendamiento. Por favor, escribe 'menu' e intenta nuevamente."
    
    response_parts.append(link_message_part)
    response_parts.append("\nRecibirás una confirmación por correo después de agendar. Si necesitas ayuda con algo más, no dudes en preguntar o escribe 'menu' para ver otras opciones.")
    
    final_response_message = "\n\n".join(filter(None, response_parts))
    
    logger.info(f"_handle_providing_scheduling_info: Respuesta de agendamiento preparada para {sender_user_id_for_log}.")
    return final_response_message

async def send_whatsapp_message(to: str, message_payload: Union[str, Dict[str, Any]], interactive_buttons=None):
    """Wrapper para enviar mensajes de WhatsApp."""
    from app.api.meta import send_whatsapp_message as _send_whatsapp_message_base
    
    # Obtenemos el request del contexto actual
    import inspect
    frame = inspect.currentframe()
    request = None
    
    # Buscamos request en la pila de llamadas
    while frame:
        if 'request' in frame.f_locals:
            request = frame.f_locals['request']
            break
        frame = frame.f_back
    
    # Llamamos a la función base pasando el request
    return await _send_whatsapp_message_base(to, message_payload, interactive_buttons, request=request)

async def handle_whatsapp_message(
    message_obj_from_payload: WhatsAppMessage,
    user_profile_name_from_webhook: Optional[str],
    platform_name: str,
    db_session: AsyncSession,
    request: Request
) -> Dict[str, Any]:
    """Maneja los mensajes de WhatsApp entrantes."""
    from app.main.state_manager import (
        get_or_create_user_state, update_user_state_db, is_user_subscribed,
        get_conversation_history, add_to_conversation_history
    )
    from app.api.llm_client import get_llm_response
    
    from_phone = message_obj_from_payload.from_number
    user_key = f"{platform_name}:{from_phone}"
    
    user_input_text = ""
    button_id_pressed = None
    
    if message_obj_from_payload.text and hasattr(message_obj_from_payload.text, 'body'):
        user_input_text = message_obj_from_payload.text.body.strip()
    
    if message_obj_from_payload.interactive:
        interactive = message_obj_from_payload.interactive
        if interactive.type == "button_reply" and interactive.button_reply:
            button_id_pressed = interactive.button_reply.id
            user_input_text = interactive.button_reply.title.strip() 
            logger.info(f"Botón presionado ID: '{button_id_pressed}', Título: '{user_input_text}'")
        elif interactive.type == "list_reply" and interactive.list_reply:
            button_id_pressed = interactive.list_reply.id
            user_input_text = interactive.list_reply.title.strip()
            logger.info(f"Opción de lista seleccionada ID: '{button_id_pressed}', Título: '{user_input_text}'")

    if not user_input_text:
        logger.warning(f"Mensaje sin contenido procesable recibido de {user_key}")
        return {"status": "ignored", "reason": "empty_or_unhandled_message_content"}

    logger.info(f"Procesando input para {user_key}: '{user_input_text}' (Botón ID: {button_id_pressed})")

    current_user_state_obj = await get_or_create_user_state(
        db_session=db_session,
        user_id=from_phone,
        platform=platform_name,
        display_name=user_profile_name_from_webhook
    )

    if not await is_user_subscribed(db_session, from_phone, platform_name):
        logger.info(f"Usuario {user_key} no está suscrito. Ignorando mensaje.")
        return {"status": "ignored", "reason": "user_not_subscribed"}
    
    # Verificar si la sesión fue finalizada explícitamente
    if getattr(current_user_state_obj, "session_explicitly_ended", False):
        await update_user_state_db(db_session, current_user_state_obj, {"session_explicitly_ended": False})
        await update_user_state_db(db_session, current_user_state_obj, {"stage": STAGE_MAIN_CHAT})
        
        welcome_message = "¡Bienvenido de nuevo! Soy tu asistente inmobiliario. ¿En qué puedo ayudarte hoy?"
        await send_whatsapp_message(from_phone, welcome_message)
        return {"status": "success", "action": "welcome_back"}

    normalized_input_lower = user_input_text.lower()

    # Detectar comando de salida
    if any(keyword in normalized_input_lower for keyword in EXIT_KEYWORDS):
        farewell_message = "¡Gracias por tu tiempo! Ha sido un gusto poder asistirte. ¡Que tengas un excelente día! 👋"
        await send_whatsapp_message(from_phone, farewell_message)
        await update_user_state_db(db_session, current_user_state_obj, {"session_explicitly_ended": True})
        logger.info(f"Usuario {user_key} terminó conversación.")
        return {"status": "success", "action": "conversation_completely_ended"}
    
    # Detectar comandos para mostrar menú o reiniciar
    if any(keyword in normalized_input_lower for keyword in RESET_KEYWORDS):
        welcome_message = "¡Hola! Soy tu asistente inmobiliario. ¿En qué puedo ayudarte hoy?"
        await send_whatsapp_message(from_phone, welcome_message)
        await update_user_state_db(db_session, current_user_state_obj, {"stage": STAGE_MAIN_CHAT})
        return {"status": "success", "action": "reset_to_main_chat"}
    
    await add_to_conversation_history(db_session, from_phone, platform_name, "user", user_input_text)
    
    current_stage = current_user_state_obj.stage
    logger.info(f"Usuario {user_key} en etapa: {current_stage}, Input: '{user_input_text}'")

    # --- Flujo Principal de la Conversación ---
    if current_stage == STAGE_MAIN_CHAT:
        # Detectar intención de agendamiento
        if _contains_scheduling_keywords(user_input_text):
            logger.info(f"Usuario {user_key} expresó intención de agendamiento: '{user_input_text}'")
            
            if hasattr(settings, "CALENDLY_GENERAL_SCHEDULING_LINK") and settings.CALENDLY_GENERAL_SCHEDULING_LINK:
                company_name = getattr(settings, "INMOBILIARIA_NOMBRE", "nuestro equipo")
                scheduling_message = f"¡Por supuesto! Estaremos encantados de coordinar una cita con *{company_name}*. \n\nAquí tienes el enlace para que elijas el horario que mejor te funcione:\n\n{settings.CALENDLY_GENERAL_SCHEDULING_LINK}\n\nUna vez que confirmes tu cita, recibirás un correo de confirmación con todos los detalles. ¿Te puedo ayudar con algo más?"
                await send_whatsapp_message(from_phone, scheduling_message)
                return {"status": "success", "action": "scheduling_link_sent"}
            else:
                await send_whatsapp_message(from_phone, "Entiendo que quieres agendar una cita. Por favor, escribe 'agendar cita' para que pueda ayudarte con el proceso completo de agendamiento.")
                return {"status": "success", "action": "scheduling_intent_no_url"}
        
        # Detectar solicitud de información de contacto
        if _contains_contact_info_keywords(user_input_text):
            logger.info(f"Usuario {user_key} solicitó información de contacto: '{user_input_text}'")
            contact_info_message = await _handle_contact_info_request()
            await send_whatsapp_message(from_phone, contact_info_message)
            await add_to_conversation_history(db_session, from_phone, platform_name, "assistant", contact_info_message)
            return {"status": "success", "action": "contact_info_provided"}
        
        # Detectar búsqueda de propiedades
        if _contains_property_search_keywords(user_input_text):
            logger.info(f"Usuario {user_key} solicitó búsqueda de propiedades: '{user_input_text}'")
            property_recommendation = await get_property_recommendations(user_input_text, db_session)
            await send_whatsapp_message(from_phone, property_recommendation)
            await add_to_conversation_history(db_session, from_phone, platform_name, "assistant", property_recommendation)
            return {"status": "success", "action": "property_recommendation_provided"}
        
        # Verificar si hay insultos o contenido inapropiado
        if contains_inappropriate_content(user_input_text):
            polite_response = "Entiendo tu frustración. Estoy aquí para ayudarte con información sobre propiedades. ¿Puedo asistirte con algo más?"
            await send_whatsapp_message(from_phone, polite_response)
            remove_last_user_message_from_history(user_key)
            return {"status": "handled", "action": "inappropriate_content_handled"}
        
        # Procesar con LLM para otras consultas
        try:
            # Obtener el cliente HTTP para LLM desde el estado de la aplicación
            llm_http_client = request.app.state.llm_http_client
            if not llm_http_client:
                logger.error(f"Error crítico: Cliente HTTP para LLM no disponible en app.state para usuario {user_key}")
                await send_whatsapp_message(from_phone, "Lo siento, estoy experimentando problemas técnicos. Por favor, intenta más tarde.")
                return {"status": "error", "action": "llm_http_client_not_available"}
            
            # Construir prompt para el LLM
            conversation_history = await get_conversation_history(db_session, from_phone, platform_name)
            company_name = getattr(settings, "INMOBILIARIA_NOMBRE", "nuestra inmobiliaria")
            
            prompt = f"""Eres un asistente inmobiliario amigable y profesional de {company_name}. 
            
Tu objetivo es ayudar a los clientes con:
- Búsqueda y recomendación de propiedades
- Información sobre el mercado inmobiliario
- Agendamiento de citas
- Información de contacto

Historial de conversación:
{conversation_history}

Consulta del usuario: {user_input_text}

Responde de manera amigable, profesional y útil. Si no tienes información específica, sugiere que el usuario proporcione más detalles o agenda una cita para una consulta personalizada."""

            # Obtener respuesta del LLM
            llm_response = await get_llm_response(prompt, http_client=llm_http_client)
            bot_response = llm_response.strip() if llm_response else "No pude generar una respuesta en este momento. ¿Podrías intentar reformular tu pregunta?"
            
            await send_whatsapp_message(from_phone, bot_response)
            await add_to_conversation_history(db_session, from_phone, platform_name, "assistant", bot_response)
            
            return {"status": "success", "action": "llm_response_sent"}
            
        except Exception as e_llm:
            logger.error(f"Error al obtener respuesta del LLM para {user_key}: {e_llm}", exc_info=True)
            await send_whatsapp_message(from_phone, "Lo siento, tuve problemas para procesar tu consulta. Por favor, intenta de nuevo más tarde.")
            return {"status": "error", "source": "llm_call"}

    # Estados de recolección de datos para agendamiento
    elif current_stage == STAGE_COLLECTING_NAME:
        if not user_input_text or len(user_input_text.strip()) < 3:
            await send_whatsapp_message(from_phone, "Por favor, proporciona tu nombre completo (al menos 3 caracteres).")
            return {"status": "error", "action": "invalid_name_for_appointment"}
        
        await update_user_state_db(db_session, current_user_state_obj, {
            "collected_name": user_input_text.strip(),
            "stage": STAGE_COLLECTING_PURPOSE
        })
        
        await send_whatsapp_message(from_phone, f"Gracias {user_input_text.strip().split()[0]}. ¿Cuál es el propósito de tu cita?")
        return {"status": "success", "action": "name_saved_transition_to_purpose_for_appointment"}
        
    elif current_stage == STAGE_COLLECTING_PURPOSE:
        if not user_input_text or len(user_input_text.strip()) < 3:
            await send_whatsapp_message(from_phone, "Por favor, describe brevemente el propósito de tu cita.")
            return {"status": "error", "action": "invalid_purpose_for_appointment"}
        
        await update_user_state_db(db_session, current_user_state_obj, {
            "purpose_of_inquiry": user_input_text.strip(),
            "stage": STAGE_COLLECTING_EMAIL
        })
        
        first_name = current_user_state_obj.collected_name.split()[0] if current_user_state_obj.collected_name else ""  
        await send_whatsapp_message(from_phone, f"Gracias {first_name}. ¿Cuál es tu correo electrónico?")
        return {"status": "success", "action": "purpose_saved_transition_to_email_for_appointment"}
        
    elif current_stage == STAGE_COLLECTING_EMAIL:
        if not local_validators.is_valid_email(user_input_text.strip()):
            await send_whatsapp_message(from_phone, "Por favor, proporciona un correo electrónico válido.")
            return {"status": "error", "action": "invalid_email_for_appointment"}
        
        await update_user_state_db(db_session, current_user_state_obj, {
            "collected_email": user_input_text.strip(),
            "stage": STAGE_COLLECTING_PHONE
        })
        
        first_name = current_user_state_obj.collected_name.split()[0] if current_user_state_obj.collected_name else ""
        await send_whatsapp_message(from_phone, f"Gracias {first_name}. Por último, ¿cuál es tu número de teléfono de contacto?")
        return {"status": "success", "action": "email_saved_transition_to_phone_for_appointment"}
        
    elif current_stage == STAGE_COLLECTING_PHONE:
        phone = user_input_text.strip()
        digits = ''.join(filter(str.isdigit, phone))
        
        if not digits:
            await send_whatsapp_message(from_phone, "Por favor, ingresa un número telefónico que contenga dígitos.")
            return {"status": "error", "action": "invalid_phone_no_digits"}
        elif len(digits) < 8 or len(digits) > 15:
            await send_whatsapp_message(from_phone, "Por favor, ingresa un número telefónico válido (entre 8 y 15 dígitos).")
            return {"status": "error", "action": "invalid_phone_length"}
        elif len(set(digits)) == 1 and len(digits) >= 8:
            await send_whatsapp_message(from_phone, "El número telefónico no parece válido. Por favor, verifica e intenta nuevamente.")
            return {"status": "error", "action": "invalid_phone_repeated_digits"}
        
        await update_user_state_db(db_session, current_user_state_obj, {
            "collected_phone": phone,
            "stage": STAGE_PROVIDING_SCHEDULING_INFO
        })
        
        scheduling_response_msg = await _handle_providing_scheduling_info(db_session, current_user_state_obj)
        if scheduling_response_msg:
            await send_whatsapp_message(from_phone, scheduling_response_msg)
        
        await update_user_state_db(db_session, current_user_state_obj, {"stage": STAGE_MAIN_CHAT})
        return {"status": "success", "action": "all_data_collected_scheduling_info_provided"}
        
    elif current_stage == STAGE_PROVIDING_SCHEDULING_INFO:
        # Transicionar a chat principal
        await update_user_state_db(db_session, current_user_state_obj, {"stage": STAGE_MAIN_CHAT})
        await send_whatsapp_message(from_phone, "¿Hay algo más en lo que pueda ayudarte?")
        return {"status": "success", "action": "transitioned_to_main_chat"}

    else:
        logger.warning(f"Estado no reconocido: {current_stage} para usuario {user_key}. Reiniciando a chat principal.")
        await update_user_state_db(db_session, current_user_state_obj, {"stage": STAGE_MAIN_CHAT})
        await send_whatsapp_message(from_phone, "Parece que nos perdimos un poco. Volvamos al inicio. ¿En qué puedo ayudarte?")
        return {"status": "success", "action": "unhandled_stage_reset"}

async def process_webhook_payload_in_background(
    payload_dict: Dict[str, Any], 
    request: Request = None,
    db_session: AsyncSession = None
) -> None:
    """
    Procesa el payload del webhook en segundo plano para evitar timeouts.
    Esta función se llama desde el endpoint /webhook como tarea en segundo plano.
    """
    request_id = f"req_{datetime.now(tz=timezone.utc).strftime('%Y%m%d%H%M%S')}_{id(request)}"
    
    # Logs visibles para diagnóstico
    print("\n" + "=" * 70)
    print("PROCESANDO WEBHOOK EN SEGUNDO PLANO")
    print(f"Request ID: {request_id}")
    print(f"Tipo de payload: {payload_dict.get('object', 'DESCONOCIDO')}")
    print("=" * 70)
    
    logger.info(f"[{request_id}] process_webhook_payload_in_background: Procesando en segundo plano.")
    
    from sqlalchemy.ext.asyncio import AsyncSession as AsyncSessionType
    from sqlalchemy.orm import sessionmaker
    from ..core.database import engine
    
    async_session = sessionmaker(engine, class_=AsyncSessionType, expire_on_commit=False)
    db_session = async_session()
    
    try:
        object_type = payload_dict.get("object")
        if object_type != "whatsapp_business_account":
            print(f"WEBHOOK: Payload no es de 'whatsapp_business_account' (es '{object_type}'). Ignorando.")
            logger.info(f"process_webhook_payload: Payload no es de 'whatsapp_business_account' (es '{object_type}'). Ignorando.")
            return

        from app.models.webhook_models import WhatsAppPayload
        try:
            data = WhatsAppPayload.model_validate(payload_dict)
            logger.debug("process_webhook_payload: Payload validado exitosamente.")
        except Exception as pydantic_error:
            print(f"WEBHOOK ERROR: Error de validación Pydantic: {pydantic_error}")
            logger.error(f"process_webhook_payload: Error de validación Pydantic: {pydantic_error}", exc_info=True)
            return

        if not data.entry:
            print("WEBHOOK: Payload sin 'entry'.")
            logger.info("process_webhook_payload: Payload sin 'entry'.")
            return

        for entry_item in data.entry:
            if not entry_item.changes: continue
            for change_item in entry_item.changes:
                value_item = change_item.value
                if not value_item: continue

                if change_item.field == "messages" and value_item.messages:
                    print(f"WEBHOOK: {len(value_item.messages)} mensaje(s) entrante(s).")
                    logger.info(f"process_webhook_payload: {len(value_item.messages)} mensaje(s) entrante(s).")
                    for msg_obj_payload in value_item.messages:
                        user_profile_name_extracted: Optional[str] = None
                        if value_item.contacts and value_item.contacts[0] and value_item.contacts[0].profile:
                            user_profile_name_extracted = value_item.contacts[0].profile.name
                        
                        current_platform = "whatsapp"
                        
                        if user_profile_name_extracted:
                            await update_user_profile(db_session, msg_obj_payload.from_number, current_platform, user_profile_name_extracted)

                        # Control de mensajes duplicados
                        processed_msg_ids = getattr(process_webhook_payload_in_background, "_processed_msg_ids", set())
                        if msg_obj_payload.id in processed_msg_ids:
                            print(f"WEBHOOK: MENSAJE DUPLICADO DETECTADO Y BLOQUEADO: ID '{msg_obj_payload.id}' de '{msg_obj_payload.from_number}'")
                            logger.warning(f"MENSAJE DUPLICADO DETECTADO Y BLOQUEADO: ID '{msg_obj_payload.id}' de '{msg_obj_payload.from_number}'")
                            continue
                            
                        if len(processed_msg_ids) > 1000:
                            logger.info(f"Limpiando caché de mensajes procesados, tamaño actual: {len(processed_msg_ids)}")
                            processed_msg_ids.clear()
                            
                        processed_msg_ids.add(msg_obj_payload.id)
                        setattr(process_webhook_payload_in_background, "_processed_msg_ids", processed_msg_ids)
                        
                        print(f"WEBHOOK: Procesando msg ID '{msg_obj_payload.id}' de '{msg_obj_payload.from_number}', Tipo '{msg_obj_payload.type}'.")
                        logger.debug(f"Procesando msg ID '{msg_obj_payload.id}' de '{msg_obj_payload.from_number}', Tipo '{msg_obj_payload.type}'.")

                        if msg_obj_payload.type in ['text', 'interactive']:
                            try:
                                print(f"WEBHOOK: Manejando mensaje de texto/interactivo de '{msg_obj_payload.from_number}'")
                                await handle_whatsapp_message(
                                    msg_obj_payload, 
                                    user_profile_name_extracted, 
                                    current_platform, 
                                    db_session,
                                    request
                                )
                            except Exception as e:
                                print(f"WEBHOOK ERROR: Error al procesar mensaje de texto/interactivo: {e}")
                                logger.error(f"Error al procesar mensaje de texto/interactivo: {e}", exc_info=True)
                                continue
    except Exception as e:
        print(f"WEBHOOK ERROR: Error general al procesar payload: {e}")
        logger.error(f"Error general al procesar payload: {e}", exc_info=True)
        return

async def process_webhook_payload(payload: dict, db_session: AsyncSession, request: Request):
    """Función de compatibilidad que mantiene la interfaz original."""
    logger.warning("process_webhook_payload: Este método está obsoleto. Usa process_webhook_payload_in_background en su lugar.")
    return await process_webhook_payload_in_background(payload, request)