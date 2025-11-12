#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Demo para cliente - Envío de mensajes a WhatsApp
Este script permite demostrar la funcionalidad de envío de mensajes a WhatsApp
como parte de la integración con WhatsApp Business API.
"""

import os
import sys
import json
import time
import requests
from dotenv import load_dotenv
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich import print as rprint

# Cargar variables de entorno
load_dotenv()

# Configurar consola con formato enriquecido
console = Console()

def show_header():
    """Muestra el encabezado de la demostración"""
    console.clear()
    console.rule("[bold blue]Tradex IA - Demostración WhatsApp Business API[/bold blue]", style="blue")
    console.print(Panel(
        "Esta herramienta permite demostrar la funcionalidad de envío de mensajes a WhatsApp.\n"
        "Utiliza la API oficial de Meta para WhatsApp Business.",
        title="Información",
        border_style="blue"
    ))

def check_environment():
    """Verifica que las variables de entorno necesarias estén disponibles"""
    required_vars = [
        "WHATSAPP_ACCESS_TOKEN", 
        "WHATSAPP_PHONE_NUMBER_ID"
    ]
    
    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        console.print(f"[bold red]Error:[/bold red] Faltan variables de entorno necesarias: {', '.join(missing)}")
        console.print("Por favor, configure las variables en el archivo .env")
        return False
    
    return True

def send_whatsapp_message(phone_number, message_text):
    """Envía un mensaje a través de WhatsApp Business API"""
    console.print(f"[bold]Enviando mensaje a:[/bold] +{phone_number}")
    
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    
    # URL de la API de WhatsApp
    url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
    
    # Encabezados de la solicitud
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Datos del mensaje
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone_number,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message_text
        }
    }
    
    # Simular animación de envío
    with console.status("[bold green]Conectando con API de WhatsApp...[/bold green]"):
        time.sleep(1.5)
    
    try:
        # Realizar la solicitud a la API
        with console.status("[bold green]Enviando mensaje...[/bold green]"):
            response = requests.post(url, headers=headers, json=data)
            time.sleep(1)
        
        # Procesar la respuesta
        if response.status_code == 200:
            result = response.json()
            message_id = result.get("messages", [{}])[0].get("id", "No ID")
            
            console.print(Panel(
                f"[green]✓[/green] Mensaje enviado exitosamente\n"
                f"ID del mensaje: [bold]{message_id}[/bold]",
                title="Éxito",
                border_style="green"
            ))
            return True
        else:
            error_msg = "Error desconocido"
            try:
                error_data = response.json()
                error_msg = error_data.get("error", {}).get("message", "Error desconocido")
            except:
                pass
            
            console.print(Panel(
                f"[red]✗[/red] Error al enviar mensaje\n"
                f"Código HTTP: [bold]{response.status_code}[/bold]\n"
                f"Mensaje: [bold]{error_msg}[/bold]",
                title="Error",
                border_style="red"
            ))
            return False
    except Exception as e:
        console.print(Panel(
            f"[red]✗[/red] Excepción durante el envío\n"
            f"Error: [bold]{str(e)}[/bold]",
            title="Error",
            border_style="red"
        ))
        return False

def show_message_templates():
    """Muestra plantillas de mensajes predefinidos para la demostración"""
    templates = [
        "👋 Hola, soy el asistente virtual de Tradex. ¿En qué puedo ayudarte hoy?",
        "🤖 Gracias por contactar con Tradex IA. Estoy aquí para resolver tus consultas.",
        "📊 Te confirmo que he recibido tu solicitud. Nuestro equipo la procesará pronto.",
        "✅ Tu operación se ha completado exitosamente. ¿Necesitas algo más?",
        "🔍 Estoy buscando la información que necesitas. Dame un momento por favor."
    ]
    
    console.print(Panel(
        "\n".join([f"{i+1}. {template}" for i, template in enumerate(templates)]),
        title="Plantillas de Mensajes",
        border_style="blue"
    ))
    
    return templates

def main():
    """Función principal de la demostración"""
    show_header()
    
    if not check_environment():
        return
    
    console.print("\n[bold yellow]== Demostración de Envío de Mensajes ==[/bold yellow]")
    
    # Solicitar número de teléfono
    while True:
        phone = Prompt.ask("\n[bold]Ingrese número de teléfono destino[/bold] (formato internacional, sin +)")
        
        if phone.strip() and phone.strip().isdigit():
            break
        else:
            console.print("[red]Por favor ingrese un número válido (solo dígitos)[/red]")
    
    # Mostrar plantillas y opciones de mensaje
    templates = show_message_templates()
    
    while True:
        console.print("\n[bold]Seleccione una opción:[/bold]")
        console.print("1. Usar plantilla")
        console.print("2. Escribir mensaje personalizado")
        console.print("3. Salir")
        
        option = Prompt.ask("Opción", choices=["1", "2", "3"], default="1")
        
        if option == "3":
            break
            
        if option == "1":
            template_idx = int(Prompt.ask(
                "\n[bold]Seleccione número de plantilla[/bold]", 
                choices=[str(i+1) for i in range(len(templates))],
                default="1"
            )) - 1
            message = templates[template_idx]
        else:
            message = Prompt.ask("\n[bold]Escriba su mensaje personalizado[/bold]")
        
        # Confirmar envío
        if Confirm.ask(f"\n¿Enviar este mensaje a +{phone}?\n\n{message}"):
            send_whatsapp_message(phone, message)
            
            # Preguntar si desea enviar otro mensaje
            if not Confirm.ask("\n¿Desea enviar otro mensaje?"):
                break
    
    console.rule("[bold blue]Fin de la demostración[/bold blue]", style="blue")
    console.print("\n[bold green]¡Gracias por utilizar la demostración de Tradex IA![/bold green]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Demostración interrumpida por el usuario[/yellow]")
        sys.exit(0)
