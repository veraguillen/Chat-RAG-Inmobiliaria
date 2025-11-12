# app/main/routes.py
from fastapi import APIRouter, Query, Depends, Request, HTTPException, Body, BackgroundTasks
from fastapi.responses import PlainTextResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional
import json
import os
import locale
from datetime import datetime, timezone, date

# Configurar el locale a español para los nombres de los meses
try:
    locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
except locale.Error:
    print("Locale 'es_ES.UTF-8' no disponible. Usando locale por defecto.")
    pass

# Configurar las plantillas
templates = Jinja2Templates(directory="templates")

# Importamos el meta_router para WhatsApp API
from ..api.meta import meta_router

# Importar la instancia 'settings' y la función 'get_db_session'
from ..core.config import settings # Importa la instancia settings ya inicializada
from ..core.database import get_db_session # NOMBRE CORRECTO de la dependencia de BD
from .webhook_handler import process_webhook_payload
from ..utils.logger import logger

router = APIRouter()

# Incluimos el meta_router como parte del router principal
router.include_router(meta_router, prefix="/meta", tags=["Meta API"])

# Incluir el router de propiedades
from ..api.properties import router as properties_router
router.include_router(properties_router, tags=["Properties"])

# Acceder al token de verificación desde el objeto settings
# Asegúrate de que 'WHATSAPP_VERIFY_TOKEN' sea el nombre del atributo en tu clase Settings
# que se popula desde la variable de entorno VERIFY_TOKEN.
if settings and hasattr(settings, 'WHATSAPP_VERIFY_TOKEN'):
    VERIFY_TOKEN_FROM_SETTINGS = settings.WHATSAPP_VERIFY_TOKEN
else:
    VERIFY_TOKEN_FROM_SETTINGS = None # Fallback si settings o el atributo no están
    logger.error("CRÍTICO [routes.py]: No se pudo cargar WHATSAPP_VERIFY_TOKEN desde settings. La verificación del Webhook fallará.")


@router.get("/", tags=["Root"])
async def read_root(request: Request):
    # Este endpoint es opcional, principalmente para pruebas de que la app está viva.
    port = os.getenv("WEBSITES_PORT", "Puerto no definido (revisar WEBSITES_PORT en Azure App Service)")
    db_status = "desconocido"
    rag_status = "desconocido"
    
    # Acceder al estado de la aplicación de forma segura usando hasattr
    db_ok = hasattr(request.app.state, 'is_db_ready') and request.app.state.is_db_ready
    db_status = "lista" if db_ok else "no_lista"
    
    rag_ok = hasattr(request.app.state, 'is_rag_ready') and request.app.state.is_rag_ready
    rag_status = "listo" if rag_ok else "no_listo"
        
    return {
        "project": settings.PROJECT_NAME, 
        "version": settings.PROJECT_VERSION,
        "status_message": "Servicio Activo",
        "database_status": db_status,
        "rag_status": rag_status,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "docs_url": "/docs",
        "redoc_url": "/redoc"
    }

@router.get("/webhook", response_class=PlainTextResponse, tags=["Webhook Verification"])
async def verify_webhook_route(
    # Los parámetros vienen de la query de la URL, FastAPI los mapea
    request: Request,
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token") # Este es el token que envía Meta
):
    """Endpoint de verificación de webhook (redirecciona al nuevo endpoint en api/meta)"""
    logger.info(f"LEGACY GET /webhook: Redirigiendo solicitud de verificación a meta_router")
    
    # Importar el endpoint meta_router.webhook_verification
    from ..api.meta import webhook_verification
    
    # Redirigir al nuevo endpoint manteniendo compatibilidad
    return await webhook_verification(request, hub_mode, hub_challenge, hub_verify_token)

@router.post("/webhook", tags=["Webhook Messages"])
async def receive_webhook_route(
    request: Request,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db_session: AsyncSession = Depends(get_db_session)
):
    """Endpoint legacy para recepción de mensajes (redirecciona al nuevo endpoint en api/meta)"""
    logger.info("LEGACY POST /webhook: Redirigiendo solicitud de mensajes a meta_router")
    
    # Importar el endpoint meta_router.receive_webhook_events
    from ..api.meta import receive_webhook_events
    
    # Redirigir al nuevo endpoint manteniendo compatibilidad
    return await receive_webhook_events(request, background_tasks, db_session)

# =========================================================================
# RUTAS PARA PÁGINAS LEGALES
# =========================================================================

@router.get("/privacy-policy", response_class=HTMLResponse, tags=["Legal"])
async def privacy_policy(request: Request):
    """
    Sirve la página de Política de Privacidad.
    """
    return templates.TemplateResponse("privacy_policy.html", {
        "request": request,
        "fecha_actualizacion": date.today().strftime("%d de %B de %Y")
    })

@router.get("/terms-of-service", response_class=HTMLResponse, tags=["Legal"])
async def terms_of_service(request: Request):
    """
    Sirve la página de Términos del Servicio.
    """
    return templates.TemplateResponse("terms_of_service.html", {
        "request": request,
        "fecha_actualizacion": date.today().strftime("%d de %B de %Y")
    })

@router.get("/data-deletion", response_class=HTMLResponse, tags=["Legal"])
async def data_deletion(request: Request):
    """
    Sirve la página de Instrucciones para la Eliminación de Datos.
    """
    return templates.TemplateResponse("data_deletion.html", {
        "request": request,
        "fecha_actualizacion": date.today().strftime("%d de %B de %Y")
    })

@router.get("/diagnose", tags=["debug"])
async def diagnose_env():
    """Diagnóstico rápido de variables de entorno y configuración."""
    import os
    from ..core.config import settings
    
    # Mostrar directamente en consola para forzar visibilidad
    print("\n\n" + "="*50)
    print("DIAGNÓSTICO EMERGENCIA WHATSAPP")
    print("="*50)
    
    # Variables críticas de WhatsApp
    wa_vars = {
        "WHATSAPP_ACCESS_TOKEN": getattr(settings, "WHATSAPP_ACCESS_TOKEN", "NO DEFINIDO"),
        "WHATSAPP_VERIFY_TOKEN": getattr(settings, "WHATSAPP_VERIFY_TOKEN", "NO DEFINIDO"),
        "WHATSAPP_PHONE_NUMBER_ID": getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", "NO DEFINIDO")
    }
    
    # Mostrar las variables críticas (censurando parte del token)
    for name, value in wa_vars.items():
        if value and value != "NO DEFINIDO" and len(value) > 10:
            masked = value[:5] + "****" + value[-5:] 
            print(f"{name}: {masked} (OK)")
        else:
            print(f"{name}: {value} (¡PROBLEMA!)")
    
    # Verificar archivo .env
    env_path = os.path.join(os.getcwd(), ".env")
    env_exists = os.path.exists(env_path)
    print(f"\n.env existe: {env_exists}")
    
    if env_exists:
        try:
            with open(env_path, 'r') as f:
                env_lines = f.readlines()
                
            print("\nVariables en .env:")
            for line in env_lines:
                if line.strip() and not line.startswith('#'):
                    var_name = line.split('=')[0].strip()
                    print(f" - {var_name}: PRESENTE")
        except Exception as e:
            print(f"Error al leer .env: {e}")
            
    # Verificar conexión a Meta API
    import httpx
    print("\nProbando conexión a Meta Graph API...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("https://graph.facebook.com/v18.0/")
            print(f"Respuesta API: HTTP {response.status_code}")
    except Exception as e:
        print(f"Error conectando a Meta API: {e}")
    
    print("="*50 + "\n")
    
    return {
        "diagnóstico": "completo",
        "whatsapp_vars": {k: bool(v and v != "NO DEFINIDO") for k, v in wa_vars.items()},
        "env_file": {
            "exists": env_exists,
            "path": env_path
        },
        "instrucciones": "Revisar los logs de consola para más detalles"
    }