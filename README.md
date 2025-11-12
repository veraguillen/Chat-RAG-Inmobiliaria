# Integración Frontend - Chatbot Inmobiliaria

## 🚀 URLs de Desarrollo

- **API Base**: `http://localhost:8000`
- **Documentación Swagger**: `http://localhost:8000/docs`


## 📋 Endpoints Principales

### 1. **Estado de la Aplicación**
```http
GET /
```
**Respuesta:**
```json
{
  "project": "Chatbot Inmobiliaria",
  "version": "1.0.0",
  "status": "Servicio Activo",
  "database_status": "lista",
  "rag_status": "listo",
  "timestamp_utc": "2026-01-15T10:30:00Z"
}
```

### 2. **Chat - Enviar Mensaje**
```http
POST /api/chat
Content-Type: application/json

{
  "user_id": "user_123",
  "phone_number": "+34612345678",
  "message": "Hola, busco una casa en el centro",
  "session_id": "session_456"
}
```

**Respuesta:**
```json
{
  "response": "¡Hola! Te ayudo a encontrar la casa perfecta. ¿Qué tipo de propiedad buscas?",
  "user_state": {
    "current_stage": "STAGE_PROPERTY_TYPE",
    "conversation_data": {
      "user_id": "user_123",
      "last_message": "Hola, busco una casa en el centro"
    }
  },
  "timestamp": "2026-01-15T10:30:00Z"
}
```

### 3. **Propiedades - Listar**
```http
GET /api/properties?location=centro&max_price=200000&min_bedrooms=2
```

**Respuesta:**
```json
{
  "properties": [
    {
      "id": 1,
      "title": "Apartamento en el centro",
      "price": 150000,
      "location": "Centro de la ciudad",
      "property_type": "apartamento",
      "bedrooms": 2,
      "bathrooms": 1,
      "area": 75,
      "description": "Hermoso apartamento en el centro",
      "images": ["url1.jpg", "url2.jpg"],
      "features": ["ascensor", "terraza", "parking"]
    }
  ],
  "total": 1,
  "filters_applied": {
    "location": "centro",
    "max_price": 200000,
    "min_bedrooms": 2
  }
}
```

### 4. **Propiedades - Detalle**
```http
GET /api/properties/{property_id}
```

### 5. **Propiedades - Recomendaciones**
```http
POST /api/properties/recommendations
Content-Type: application/json

{
  "user_preferences": {
    "location": "centro",
    "max_price": 200000,
    "min_bedrooms": 2,
    "property_type": "apartamento"
  },
  "user_id": "user_123"
}
```

### 6. **Estado del Usuario**
```http
GET /api/user/{user_id}/state
```

**Respuesta:**
```json
{
  "user_id": "user_123",
  "current_stage": "STAGE_PROPERTY_SEARCH",
  "conversation_data": {
    "preferences": {
      "location": "centro",
      "max_price": 200000,
      "min_bedrooms": 2
    },
    "last_interaction": "2024-01-15T10:30:00Z"
  }
}
```

## 🔧 Configuración CORS

La API ya está configurada con CORS para permitir requests desde:
- `http://localhost:3000` (React/Vue desarrollo)
- `http://localhost:8000` (FastAPI)
- `http://localhost:5173` (Vite)

## 📱 Ejemplos de Integración

### React/TypeScript
```typescript
// types.ts
interface ChatMessage {
  user_id: string;
  phone_number: string;
  message: string;
  session_id?: string;
}

interface ChatResponse {
  response: string;
  user_state: any;
  timestamp: string;
}

// chatService.ts
const API_BASE = 'http://localhost:8000';

export const chatService = {
  async sendMessage(message: ChatMessage): Promise<ChatResponse> {
    const response = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(message),
    });
    
    if (!response.ok) {
      throw new Error('Error en el chat');
    }
    
    return response.json();
  },

  async getProperties(filters?: any) {
    const params = new URLSearchParams(filters);
    const response = await fetch(`${API_BASE}/api/properties?${params}`);
    return response.json();
  }
};
```

### Vue.js
```javascript
// composables/useChat.js
import { ref } from 'vue'

export function useChat() {
  const messages = ref([])
  const loading = ref(false)

  const sendMessage = async (message) => {
    loading.value = true
    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(message)
      })
      const data = await response.json()
      messages.value.push(data)
    } catch (error) {
      console.error('Error:', error)
    } finally {
      loading.value = false
    }
  }

  return { messages, loading, sendMessage }
}
```

### Flutter/Dart
```dart
// services/chat_service.dart
import 'package:http/http.dart' as http;
import 'dart:convert';

class ChatService {
  static const String baseUrl = 'http://localhost:8000';

  Future<Map<String, dynamic>> sendMessage({
    required String userId,
    required String phoneNumber,
    required String message,
    String? sessionId,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/chat'),
      headers: {'Content-Type': 'application/json'},
      body: json.encode({
        'user_id': userId,
        'phone_number': phoneNumber,
        'message': message,
        'session_id': sessionId,
      }),
    );

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Error en el chat');
    }
  }
}



```
## 🏗️ Arquitectura

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  WhatsApp   │────▶│   FastAPI    │────▶│ PostgreSQL  │
│  Business   │     │   Backend    │     │ + pgvector  │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  OpenRouter  │
                    │  AI (LLM)    │
                    └──────────────┘
```



## 🚀 Inicio Rápido

### Prerrequisitos

- Python 3.10+
- PostgreSQL 15+ con extensión pgvector
- Cuenta de WhatsApp Business API
- API Key de OpenRouter


## 🧪 Testing

### Probar con curl
```bash
# Probar estado
curl http://localhost:8000/

# Enviar mensaje de chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","phone_number":"+34612345678","message":"Hola"}'

# Obtener propiedades
curl http://localhost:8000/api/properties?location=centro
```

### Probar con Postman
1. Importa la colección desde Swagger UI
2. Configura la variable `baseUrl` como `http://localhost:8000`
3. Ejecuta las requests

## 🚨 Manejo de Errores

### Códigos de Error Comunes
- `400`: Datos inválidos
- `404`: Recurso no encontrado
- `422`: Error de validación
- `500`: Error interno del servidor

### Ejemplo de Error Response
```json
{
  "detail": [
    {
      "loc": ["body", "user_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```


## 🛠️ Stack Tecnológico

### Backend
- **Framework**: FastAPI 0.104.1 (Async/Await)
- **ORM**: SQLAlchemy 2.0.23 (Async)
- **Base de Datos**: PostgreSQL + pgvector
- **Validación**: Pydantic 2.5.0

### Inteligencia Artificial
- **LLM**: OpenRouter AI (Meta Llama 3)
- **Embeddings**: Sentence Transformers
- **Vector Search**: pgvector

### Integraciones
- WhatsApp Business API (Meta Graph API v22.0)
- Calendly API
- Azure (Application Insights, Key Vault)