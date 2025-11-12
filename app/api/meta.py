# app/api/meta.py
import httpx
import json
import re
import os
import asyncio
from fastapi import APIRouter, HTTPException, Request, Response, status, BackgroundTasks, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any
from ..core.database import get_db_session
from datetime import datetime, timezone, timedelta
from typing import Union, Dict, List, Any, Optional
import logging
from app.core.config import settings
from app.utils.logger import logger

# Crear instancia global de TokenManager al inicio
token_manager = None
http_client_meta = None

class TokenManager:
    def __init__(self):
        self.token: Optional[str] = None
        self.expiration: Optional[datetime] = None 
        self.phone_number_id: Optional[str] = None
        self.messenger_token: Optional[str] = None
        self.messenger_expiration: Optional[datetime] = None
        self._load_initial_tokens()

    def _load_initial_tokens(self):
        if not settings:
            logger.critical("TokenManager: Settings no disponibles al inicializar.")
            return
            
        # --- CORRECCIONES AQUÍ ---
        if settings.WHATSAPP_ACCESS_TOKEN: # Usar MAYÚSCULAS
            self.token = settings.WHATSAPP_ACCESS_TOKEN
            self.expiration = datetime.now(timezone.utc) + timedelta(hours=1) 
            logger.info(f"TokenManager: WhatsApp token inicial cargado desde settings. Validez asumida por ~1 hora.")
            logger.debug(f"TokenManager (inicial): WhatsApp token: '{self.token[:10] if self.token else 'N/A'}...', Len: {len(self.token) if self.token else 0}")
        else:
            logger.warning("TokenManager: WHATSAPP_ACCESS_TOKEN no encontrado en settings.")

        self.phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID # Usar MAYÚSCULAS
        if not self.phone_number_id:
            logger.warning("TokenManager: WHATSAPP_PHONE_NUMBER_ID no encontrado en settings.")

        if settings.MESSENGER_PAGE_ACCESS_TOKEN: # Usar MAYÚSCULAS
            self.messenger_token = settings.MESSENGER_PAGE_ACCESS_TOKEN
            self.messenger_expiration = datetime.now(timezone.utc) + timedelta(hours=1)
            logger.info("TokenManager: Messenger token inicial cargado desde settings.")
        else:
            logger.warning("TokenManager: MESSENGER_PAGE_ACCESS_TOKEN no encontrado en settings.")
        # --- FIN CORRECCIONES ---

    def get_whatsapp_token(self) -> Optional[str]:
        if not settings: 
            logger.error("TokenManager: get_whatsapp_token llamado pero settings no está disponible.")
            return None

        # --- CORRECCIONES AQUÍ ---
        if settings.WHATSAPP_ACCESS_TOKEN and self.token != settings.WHATSAPP_ACCESS_TOKEN:
            logger.info("TokenManager: WhatsApp token en settings ha cambiado, actualizando token interno.")
            self.token = settings.WHATSAPP_ACCESS_TOKEN
            self.expiration = datetime.now(timezone.utc) + timedelta(hours=1) 

        if self.token and self.expiration and datetime.now(timezone.utc) < self.expiration:
            logger.debug("TokenManager: Devolviendo token de WhatsApp existente y válido.")
            return self.token
        
        if self.token and self.expiration: # Expiró o está a punto de expirar
            logger.warning(f"TokenManager: Token de WhatsApp ha expirado (según lógica interna) o está ausente y settings lo tiene.")
            if settings.WHATSAPP_ACCESS_TOKEN:
                self.token = settings.WHATSAPP_ACCESS_TOKEN
                self.expiration = datetime.now(timezone.utc) + timedelta(hours=1)
                logger.info(f"TokenManager: Token de WhatsApp (re)cargado de settings.")
                return self.token
            else: 
                logger.error("TokenManager: Token de WhatsApp expirado y no se pudo recargar de settings (WHATSAPP_ACCESS_TOKEN no presente).")
                self.token = None 
                self.expiration = None
                return None
        
        if not self.token and settings.WHATSAPP_ACCESS_TOKEN:
            logger.info("TokenManager: Token interno era None, cargando de settings.")
            self.token = settings.WHATSAPP_ACCESS_TOKEN
            self.expiration = datetime.now(timezone.utc) + timedelta(hours=1)
            return self.token
        # --- FIN CORRECCIONES ---
            
        logger.error("TokenManager: No hay token de WhatsApp válido disponible y no se pudo obtener de settings.")
        return None

    def get_phone_number_id(self) -> Optional[str]:
        if not settings: return None
        # --- CORRECCIÓN AQUÍ ---
        if settings.WHATSAPP_PHONE_NUMBER_ID and self.phone_number_id != settings.WHATSAPP_PHONE_NUMBER_ID:
             self.phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
             logger.info(f"TokenManager: WHATSAPP_PHONE_NUMBER_ID actualizado/cargado desde settings: {self.phone_number_id}")
        # --- FIN CORRECCIÓN ---
        return self.phone_number_id

    def invalidate_whatsapp_token(self):
        logger.warning("TokenManager: Invalidando token de WhatsApp actual (probablemente debido a error 401/403 de API).")
        self.token = None
        self.expiration = None

    def get_messenger_token(self) -> Optional[str]:
        if not settings: return None
        # --- CORRECCIÓN AQUÍ ---
        if settings.MESSENGER_PAGE_ACCESS_TOKEN and self.messenger_token != settings.MESSENGER_PAGE_ACCESS_TOKEN:
            self.messenger_token = settings.MESSENGER_PAGE_ACCESS_TOKEN
            self.messenger_expiration = datetime.now(timezone.utc) + timedelta(hours=1)
        # --- FIN CORRECCIÓN ---
        
        if self.messenger_token and self.messenger_expiration and datetime.now(timezone.utc) < self.messenger_expiration:
            return self.messenger_token
        # ... (lógica de expiración y recarga para messenger token si es necesaria) ...
        logger.error("TokenManager: No hay token de Messenger válido disponible.")
        return None


# Inicializar el token_manager y preparación para el cliente HTTP
def init_meta_token_manager():
    global token_manager
    # Inicializar TokenManager
    token_manager = TokenManager()
    return token_manager

# Crear el cliente HTTP para Meta API (será llamado desde el ciclo de vida de la app)
def create_meta_client():
    """Crea y configura un cliente HTTP para la API de Meta.
    
    Este cliente debe ser gestionado mediante el ciclo de vida de la aplicación,
    creándolo al inicio y cerrándolo al apagado.
    
    Returns:
        httpx.AsyncClient: Cliente HTTP configurado para la API de Meta
    """
    # Configurar cliente HTTP para la API de Meta
    _BASE_URL_META_CLIENT = "https://graph.facebook.com"
    _HTTP_TIMEOUT_META_CLIENT = 30.0
    
    if settings and hasattr(settings, 'http_client_timeout'):
        _HTTP_TIMEOUT_META_CLIENT = float(settings.http_client_timeout)
    
    meta_client = httpx.AsyncClient(
        base_url=f"{_BASE_URL_META_CLIENT}/{settings.META_API_VERSION}",
        timeout=_HTTP_TIMEOUT_META_CLIENT,
        headers={"Content-Type": "application/json"}
    )
    
    logger.info(f"Cliente HTTP para Meta API creado. Base URL: {meta_client.base_url}")
    return meta_client

# Inicializar solo el token_manager al importar el módulo
# El cliente HTTP se inicializará en el lifespan de la app
if settings:
    init_meta_token_manager()
else:
    logger.warning("No se pudo inicializar el TokenManager: settings no disponible")


# Crear router para endpoints relacionados con Meta (WhatsApp/Messenger)
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status, BackgroundTasks

# Definimos el router para endpoints de Meta/WhatsApp
meta_router = APIRouter()

@meta_router.get("/webhook", include_in_schema=False)
async def webhook_verification(
    request: Request,
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token")
):
    """
    Endpoint para verificación del webhook de WhatsApp/Meta.
    
    Meta envía una solicitud GET para verificar que el webhook sea válido.
    Debemos responder con el challenge si el token de verificación es correcto.
    """
    logger.info(f"META GET /webhook: Solicitud de verificación recibida. Mode: {hub_mode}, Challenge: {hub_challenge}")
    
    verify_token = settings.WHATSAPP_VERIFY_TOKEN
    
    if not hub_mode or not hub_verify_token:
        logger.warning("META GET /webhook: Faltan parámetros obligatorios (hub.mode o hub.verify_token)")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required parameters"
        )
    
    if hub_mode != "subscribe":
        logger.warning(f"META GET /webhook: Modo de verificación no soportado: {hub_mode}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported hub.mode: {hub_mode}"
        )
    
    if not verify_token or hub_verify_token != verify_token:
        logger.warning(f"META GET /webhook: Token de verificación inválido. Recibido: '{hub_verify_token}', Esperado: '{verify_token}'")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid verification token"
        )
    
    if not hub_challenge:
        logger.warning("META GET /webhook: Falta hub.challenge en la solicitud de verificación")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing hub.challenge"
        )
    
    logger.info(f"META GET /webhook: Verificación exitosa. Respondiendo con challenge: {hub_challenge}")
    return Response(content=hub_challenge)

@meta_router.post("/webhook", include_in_schema=False)
async def receive_webhook_events(
    request: Request, 
    background_tasks: BackgroundTasks, 
    db_session: AsyncSession = Depends(get_db_session)
):
    """
    Endpoint para recibir eventos de webhook de WhatsApp/Meta.
    
    Este endpoint responde inmediatamente con 200 OK y delega el procesamiento
    a una tarea en segundo plano para evitar timeouts y reintentos de Meta.
    """
    logger.info("META POST /webhook: Solicitud de mensaje entrante recibida.")
    
    try:
        # Leer el payload del request
        try:
            payload_dict = await request.json()
            logger.debug(f"  Payload JSON recibido (preview): {json.dumps(payload_dict, indent=2, ensure_ascii=False)[:1000]}...")
        except json.JSONDecodeError as json_err:
            raw_body_content = "No se pudo leer el cuerpo crudo."
            try:
                raw_body_bytes = await request.body()
                raw_body_content = raw_body_bytes.decode(errors='replace')[:500] # Preview del cuerpo crudo
            except Exception as body_read_err:
                logger.debug(f"  Error adicional al intentar leer el cuerpo crudo: {body_read_err}")
            logger.error(f"Error al parsear JSON del webhook: {json_err}. Cuerpo crudo (preview): {raw_body_content}", exc_info=True)
            raise HTTPException(status_code=400, detail=f"Payload JSON inválido: {str(json_err)}")
        except Exception as e_read_req:
            logger.error(f"Error inesperado al obtener JSON del request: {e_read_req}", exc_info=True)
            raise HTTPException(status_code=400, detail="Error al leer el cuerpo de la solicitud.")

        # Validación básica del payload
        if not isinstance(payload_dict, dict) or 'object' not in payload_dict:
            logger.warning(f"Payload inválido recibido: {str(payload_dict)[:200]}...")
            return {"status": "success", "message": "Payload inválido, pero se aceptó para evitar reintentos."}

        # Añadir la tarea en segundo plano para procesar el payload
        from ..main.webhook_handler import process_webhook_payload_in_background
        background_tasks.add_task(
            process_webhook_payload_in_background,
            payload=payload_dict,
            request=request
        )
        
        logger.info("META POST /webhook: Payload aceptado y encolado para procesamiento en segundo plano.")
        
        # Responder inmediatamente con 200 OK para evitar reintentos de Meta
        return {
            "status": "accepted", 
            "message": "Evento de webhook recibido y encolado para procesamiento.",
            "processed_in_background": True,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    except HTTPException as http_exc:
        logger.warning(f"META POST /webhook: HTTPException: {http_exc.detail}")
        raise http_exc
    except Exception as e_processing:
        error_id = f"err_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        logger.error(f"META POST /webhook [{error_id}]: Error inesperado: {e_processing}", exc_info=True)
        
        return {
            "status": "error",
            "error_id": error_id,
            "message": "Error interno del servidor, pero se aceptó la notificación.",
            "processed_in_background": False,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

async def send_whatsapp_message(
    to: str, 
    message_payload: Union[str, Dict[str, Any]],
    interactive_buttons: Optional[List[Dict[str, Any]]] = None,
    request: Optional[Request] = None
) -> Optional[Dict[str, Any]]:
    # Obtener el cliente HTTP desde el contexto actual
    http_client = None
    
    # Intentar obtener el cliente HTTP desde el request si está disponible
    if request and hasattr(request.app.state, 'meta_http_client'):
        http_client = request.app.state.meta_http_client
    
    # Si no tenemos request o el cliente no está en el estado, intentar obtenerlo desde contexto actual
    if http_client is None:
        # Intentar obtener el contexto actual si estamos en un endpoint FastAPI
        try:
            from fastapi import Request
            from starlette.concurrency import iterate_in_threadpool
            import inspect
            
            # Buscar el request en la pila de llamadas
            frame = inspect.currentframe()
            while frame:
                if 'request' in frame.f_locals and isinstance(frame.f_locals['request'], Request):
                    if hasattr(frame.f_locals['request'].app.state, 'meta_http_client'):
                        http_client = frame.f_locals['request'].app.state.meta_http_client
                        break
                frame = frame.f_back
        except Exception as e:
            logger.debug(f"No se pudo obtener el request actual: {e}")
    
    # Si después de todo no tenemos cliente, reportar error
    if http_client is None:
        logger.error("send_whatsapp_message: Cliente HTTP para Meta API no disponible. No se puede enviar mensaje.")
        return {"error": True, "status_code": "CLIENT_NOT_AVAILABLE", "details": "HTTP client for Meta not available."}

    access_token = token_manager.get_whatsapp_token()
    phone_number_id = token_manager.get_phone_number_id()
    
    if not access_token:
        logger.error("send_whatsapp_message: No se pudo obtener el token de acceso de WhatsApp.")
        return {"error": True, "status_code": "TOKEN_ERROR", "details": "Missing WhatsApp Access Token."}
    if not phone_number_id:
        logger.error("send_whatsapp_message: No se pudo obtener el WhatsApp Phone Number ID.")
        return {"error": True, "status_code": "CONFIG_ERROR", "details": "Missing WhatsApp Phone Number ID."}

    # Asegurar que el 'to' no tenga '+' u otros caracteres que Meta no espera para el WABA ID
    recipient_waid = re.sub(r'\D', '', to)  # Quita todo lo que no sea dígito
    
    # Usar la versión de la API desde la configuración del cliente HTTP
    # La URL base ya incluye la versión correcta
    url_path = f"/{phone_number_id}/messages"
    
    data_to_send: Dict[str, Any]

    if interactive_buttons and isinstance(interactive_buttons, list) and len(interactive_buttons) > 0:
        logger.info(f"Preparando mensaje interactivo con botones para {recipient_waid}")
        # ... (tu lógica de formateo de botones, que parece buena) ...
        api_buttons_formatted = []
        for btn_def in interactive_buttons:
            if isinstance(btn_def, dict) and btn_def.get("type") == "reply" and \
               isinstance(btn_def.get("reply"), dict) and \
               isinstance(btn_def["reply"].get("id"), str) and \
               isinstance(btn_def["reply"].get("title"), str):
                
                button_title = btn_def["reply"]["title"][:20] # Truncar a 20 chars
                button_id = btn_def["reply"]["id"][:256]     # Truncar a 256 chars
                api_buttons_formatted.append({"type": "reply", "reply": {"id": button_id, "title": button_title}})
            else:
                logger.error(f"Formato de botón interactivo no válido omitido: {btn_def}")

        if not api_buttons_formatted:
            logger.error(f"No se pudieron formatear botones válidos para {recipient_waid}. Intentando enviar como texto simple.")
            text_fallback = message_payload if isinstance(message_payload, str) else \
                            (message_payload.get("text", "Se produjo un error al mostrar las opciones.") if isinstance(message_payload, dict) else "Error.")
            # Evitar recursión infinita si message_payload es complejo y no string/dict con text
            if isinstance(text_fallback, str):
                return await send_whatsapp_message(to, text_fallback) 
            else:
                logger.error("Fallback a texto simple falló porque el payload no es string/dict con 'text'. No se envía mensaje.")
                return {"error": True, "status_code": "PAYLOAD_ERROR", "details": "Invalid payload for text fallback."}


        body_text_interactive = (message_payload if isinstance(message_payload, str) else
                                 message_payload.get("text", "Por favor, selecciona una opción:") if isinstance(message_payload, dict) else
                                 "Por favor, selecciona una opción:")

        data_to_send = {
            "messaging_product": "whatsapp", "recipient_type": "individual", "to": recipient_waid,
            "type": "interactive",
            "interactive": {"type": "button", "body": {"text": body_text_interactive},"action": {"buttons": api_buttons_formatted}}
        }
    else: 
        text_content_simple = (message_payload if isinstance(message_payload, str) else
                               message_payload.get("text") if isinstance(message_payload, dict) and "text" in message_payload else
                               str(message_payload)) # Fallback a convertir a string
        
        logger.info(f"Preparando mensaje de texto simple para {recipient_waid}: '{text_content_simple[:70]}...'")
        data_to_send = {
            "messaging_product": "whatsapp", "recipient_type": "individual", "to": recipient_waid,
            "type": "text", "text": {"preview_url": False, "body": text_content_simple}
        }

    logger.debug(f"Enviando POST a Meta API. Path con versión: {url_path}")
    logger.debug(f"Payload de WhatsApp a enviar: {json.dumps(data_to_send, ensure_ascii=False, indent=2)}")

    # Implementar reintentos para errores de red
    max_retries = 3
    retry_delay = 1  # segundos
    last_exception = None
    
    try:
        for attempt in range(1, max_retries + 1):
            try:
                # Intento de envío
                logger.debug(f"Intento {attempt}/{max_retries} de envío a Meta API")
                response = await http_client.post(url_path, headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}, json=data_to_send)
                
                # Loguear siempre la respuesta de Meta, incluso si no es un error de status
                response_status = response.status_code
                response_content_text = "No se pudo leer contenido de respuesta."
                try:
                    response_content_bytes = await response.aread()
                    response_content_text = response_content_bytes.decode(errors='replace')
                except Exception as e_read_resp:
                    logger.warning(f"No se pudo leer/decodificar contenido de respuesta de Meta: {e_read_resp}")

                logger.debug(f"Respuesta de Meta API: Status={response_status}, Contenido (preview)='{response_content_text[:300]}...'")

                response.raise_for_status() # Lanza error para >= 400
                
                try:
                    response_data = json.loads(response_content_text) # Parsear el texto que ya leímos
                    logger.info(f"Mensaje de WhatsApp enviado exitosamente a {recipient_waid}. Respuesta de Meta (parseada): {response_data}")
                    return response_data
                except json.JSONDecodeError:
                    logger.error(f"Respuesta exitosa (status {response_status}) de Meta pero no es JSON válido: '{response_content_text}'")
                    return {"error": False, "status_code": response_status, "details": "Success status but invalid JSON response from Meta.", "raw_response": response_content_text}

            except httpx.HTTPStatusError as e_status:
                # El cuerpo del error ya fue logueado arriba si response_content_text se leyó
                logger.error(f"Error HTTP ({e_status.response.status_code}) al enviar mensaje de WhatsApp a {recipient_waid}. URL: {e_status.request.url}.")
                
                error_json_details = {}
                try:
                    # Intenta parsear response_content_text (que ya contiene el cuerpo del error)
                    error_json_details = json.loads(response_content_text) 
                except json.JSONDecodeError: # Si el cuerpo del error no es JSON
                    logger.warning("El cuerpo del error HTTP de Meta no es JSON válido.")
                    error_json_details = {"raw_error_body": response_content_text}
                
                # Chequeo específico para invalidar token
                error_code_from_meta = error_json_details.get("error", {}).get("code")
                if error_code_from_meta == 190: # Subcódigo para token inválido/expirado
                    logger.warning(f"Error de token de Meta (código {error_code_from_meta}). Invalidando token de WhatsApp.")
                    token_manager.invalidate_whatsapp_token()
                
                return {"error": True, "status_code": e_status.response.status_code, "details_dict": error_json_details, "raw_body": response_content_text}
            
            except httpx.RequestError as e_req: # Errores de red, DNS, etc.
                last_exception = e_req
                # Si no es el último intento, reintentamos
                if attempt < max_retries:
                    logger.warning(f"Error de red al enviar mensaje de WhatsApp a {recipient_waid} (intento {attempt}/{max_retries}): {e_req}. Reintentando en {retry_delay}s...")
                    await asyncio.sleep(retry_delay)
                    # Incrementar el delay para el próximo reintento (backoff exponencial)
                    retry_delay *= 2
                else:
                    # Si hemos agotado los reintentos, logueamos el error final
                    logger.error(f"Error de red al enviar mensaje de WhatsApp a {recipient_waid} después de {max_retries} intentos: {e_req}", exc_info=True)
                    return {"error": True, "status_code": "NETWORK_ERROR", "details": str(e_req), "attempts": max_retries}
    
    except Exception as e_general: # Cualquier otra excepción
        logger.error(f"Error inesperado al enviar mensaje de WhatsApp a {recipient_waid}: {e_general}", exc_info=True)
        return {"error": True, "status_code": "UNKNOWN_SEND_ERROR", "details": str(e_general)}


async def send_messenger_message(
    recipient_id: str,
    message_text: str,
    quick_replies: Optional[List[Dict[str, Any]]] = None,
    request: Optional[Request] = None
) -> Optional[Dict[str, Any]]:
    # Obtener el cliente HTTP desde el contexto actual
    http_client = None
    
    # Intentar obtener el cliente HTTP desde el request si está disponible
    if request and hasattr(request.app.state, 'meta_http_client'):
        http_client = request.app.state.meta_http_client
    
    # Si no tenemos request o el cliente no está en el estado, intentar obtenerlo desde contexto actual
    if http_client is None:
        # Intentar obtener el contexto actual si estamos en un endpoint FastAPI
        try:
            from fastapi import Request
            import inspect
            
            # Buscar el request en la pila de llamadas
            frame = inspect.currentframe()
            while frame:
                if 'request' in frame.f_locals and isinstance(frame.f_locals['request'], Request):
                    if hasattr(frame.f_locals['request'].app.state, 'meta_http_client'):
                        http_client = frame.f_locals['request'].app.state.meta_http_client
                        break
                frame = frame.f_back
        except Exception as e:
            logger.debug(f"No se pudo obtener el request actual: {e}")
    
    # Si después de todo no tenemos cliente, reportar error
    if http_client is None:
        logger.error("send_messenger_message: Cliente HTTP para Meta API no disponible.")
        return {"error": True, "status_code": "CLIENT_NOT_AVAILABLE", "details": "HTTP client for Meta not available."}
        
    # TODO: Completar implementación de envío a Messenger cuando se requiera
    # Actualmente esta es una implementación parcial para demostrar la inyección de dependencias
    logger.warning("send_messenger_message: Función no completamente implementada")
    return {"error": True, "status_code": "NOT_IMPLEMENTED"}

@meta_router.get("/whatsapp_test", include_in_schema=True)
async def test_whatsapp_integration(
    phone: str = Query(..., description="Número telefónico destino con código de país (ej: 5491134567890)"),
    message: str = Query("Este es un mensaje de prueba desde la API", description="Mensaje a enviar"),
    request: Request = None
):
    """
    Endpoint de diagnóstico para probar la integración con WhatsApp.
    Envía un mensaje de prueba al número especificado y devuelve el resultado.
    
    Nota: Este endpoint solo debe usarse para diagnóstico y puede ser deshabilitado en producción.
    """
    # Configurar temporalmente el nivel de logging a INFO para esta función
    import sys
    root_logger = logging.getLogger()
    original_level = root_logger.level
    root_logger.setLevel(logging.INFO)
    
    # Asegurar que hay un handler de consola
    if not any(isinstance(h, logging.StreamHandler) for h in root_logger.handlers):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    print("=" * 80)  # Separador para facilitar la visualización en consola
    print("DIAGNÓSTICO DE WHATSAPP - INICIO")
    print("=" * 80)
    
    logger.info(f"META GET /whatsapp_test: Iniciando prueba de envío a WhatsApp para número {phone}")
    print(f"INFO: META GET /whatsapp_test: Iniciando prueba de envío a WhatsApp para número {phone}")
    
    # Verificar variables de entorno críticas
    env_vars = {
        "WHATSAPP_ACCESS_TOKEN": settings.WHATSAPP_ACCESS_TOKEN,
        "WHATSAPP_VERIFY_TOKEN": settings.WHATSAPP_VERIFY_TOKEN,
        "WHATSAPP_PHONE_NUMBER_ID": settings.WHATSAPP_PHONE_NUMBER_ID,
    }
    
    # Mostrar diagnóstico de variables (ocultando parte del token por seguridad)
    env_status = {}
    for name, value in env_vars.items():
        if value:
            # Mostrar solo los primeros 4 y últimos 4 caracteres del token
            masked_value = value[:4] + '****' + value[-4:] if len(value) > 12 else '****'
            status = "PRESENTE"
        else:
            masked_value = "VACÍO"
            status = "FALTANTE"
        env_status[name] = {"status": status, "value": masked_value}
        print(f"VARIABLE: {name} - ESTADO: {status}")
    
    # Verificar si alguna variable está vacía o es None
    missing_vars = [k for k, v in env_vars.items() if not v]
    if missing_vars:
        error_msg = f"META TEST: Faltan variables de entorno críticas: {', '.join(missing_vars)}"
        logger.error(error_msg)
        print(f"ERROR: {error_msg}")
        
        return {
            "success": False,
            "error": "Configuración incompleta",
            "missing_variables": missing_vars,
            "environment_status": env_status,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    try:
        # Modificar mensaje para incluir información de diagnóstico
        diagnostic_message = f"""
📱 MENSAJE DE PRUEBA WHATSAPP 📱
----------------------------------
{message}
----------------------------------
⏰ Timestamp: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
📍 Server: {request.url.hostname if request else 'Unknown'}
"""
        print(f"INFO: Intentando enviar mensaje a {phone}")
        # Intentar enviar el mensaje
        send_result = await send_whatsapp_message(
            to=phone,
            message_payload=diagnostic_message,
            request=request
        )
        
        # Registrar el resultado
        if send_result and not send_result.get("error", False):
            success_msg = f"META TEST: Mensaje de prueba enviado exitosamente a {phone}"
            logger.info(success_msg)
            print(f"ÉXITO: {success_msg}")
            result = {
                "success": True,
                "message": "Mensaje de prueba enviado correctamente",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "api_response": send_result,
                "environment_status": env_status
            }
        else:
            error_details = send_result.get("details", "Sin detalles") if send_result else "Respuesta vacía"
            error_msg = f"META TEST: Error al enviar mensaje de prueba: {error_details}"
            logger.error(error_msg)
            print(f"ERROR: {error_msg}")
            result = {
                "success": False,
                "error": "Error al enviar mensaje",
                "details": error_details,
                "api_response": send_result,
                "environment_status": env_status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            
    except Exception as e:
        error_msg = f"META TEST: Excepción al enviar mensaje de prueba: {e}"
        logger.exception(error_msg)
        print(f"EXCEPCIÓN: {error_msg}")
        result = {
            "success": False,
            "error": f"Excepción: {str(e)}",
            "traceback": traceback.format_exc(),
            "environment_status": env_status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    
    # Restaurar nivel de logging original
    root_logger.setLevel(original_level)
    
    print("=" * 80)
    print("DIAGNÓSTICO DE WHATSAPP - FIN")
    print("=" * 80)
    
    return result

@meta_router.get("/whatsapp_diagnose", include_in_schema=True)
async def diagnose_whatsapp_config():
    """
    Endpoint de diagnóstico para verificar la configuración de WhatsApp sin enviar mensajes.
    """
    print("\n" + "=" * 80)
    print("DIAGNÓSTICO DE CONFIGURACIÓN WHATSAPP")
    print("=" * 80)
    
    # Resultados de diagnóstico
    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment_variables": {},
        "http_client": {"available": False},
        "router_config": {"available": False},
        "token_manager": {"available": False}
    }
    
    # 1. Verificar variables de entorno
    env_vars = {
        "WHATSAPP_ACCESS_TOKEN": getattr(settings, "WHATSAPP_ACCESS_TOKEN", None),
        "WHATSAPP_VERIFY_TOKEN": getattr(settings, "WHATSAPP_VERIFY_TOKEN", None),
        "WHATSAPP_PHONE_NUMBER_ID": getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", None),
        "META_API_VERSION": getattr(settings, "META_API_VERSION", None) or "v18.0",
    }
    
    for name, value in env_vars.items():
        if value:
            masked_value = value[:4] + '****' + value[-4:] if len(value) > 12 else '****'
            status = "OK"
        else:
            masked_value = "VACÍO"
            status = "FALTANTE"
        
        results["environment_variables"][name] = {
            "status": status,
            "value_preview": masked_value
        }
        print(f"VARIABLE: {name} - ESTADO: {status}")
    
    # 2. Verificar token manager
    try:
        if token_manager:
            token_status = "OK" if token_manager.get_whatsapp_token() else "Token no disponible"
            results["token_manager"] = {
                "available": True,
                "status": token_status
            }
            print(f"TOKEN MANAGER: Disponible - Estado: {token_status}")
        else:
            print("TOKEN MANAGER: No disponible")
    except Exception as e:
        results["token_manager"]["error"] = str(e)
        print(f"TOKEN MANAGER ERROR: {e}")
    
    # 3. Construir URL de la API para probar
    try:
        api_version = env_vars["META_API_VERSION"]
        phone_id = env_vars["WHATSAPP_PHONE_NUMBER_ID"]
        
        if phone_id:
            api_url = f"https://graph.facebook.com/{api_version}/{phone_id}/messages"
            results["api_url"] = {
                "url": api_url,
                "valid": bool(phone_id)
            }
            print(f"API URL: {api_url} - Válida: {bool(phone_id)}")
        else:
            results["api_url"] = {
                "url": "No se puede construir (falta PHONE_NUMBER_ID)",
                "valid": False
            }
            print("API URL: No se puede construir (falta PHONE_NUMBER_ID)")
    except Exception as e:
        results["api_url"] = {
            "error": str(e),
            "valid": False
        }
        print(f"API URL ERROR: {e}")
    
    print("=" * 80)
    print("DIAGNÓSTICO DE CONFIGURACIÓN WHATSAPP - FIN")
    print("=" * 80 + "\n")
    
    return results