from .base import BaseDBModel, BaseCreateModel, BaseUpdateModel, StatusEnum
from .user_state import UserState, UserStateCreate, UserStateUpdate, UserStateInDB
from .conversation import Conversation, ConversationCreate, ConversationUpdate, ConversationInDB
from .message import Message, MessageCreate, MessageUpdate, MessageInDB
from .appointment import AppointmentCreate, AppointmentUpdate, AppointmentInDB  # Modelos Pydantic
from .appointment_models import Appointment  # Modelo SQLAlchemy
from .document import Document, DocumentCreate, DocumentUpdate, DocumentInDB
from .interaction import InteractionCreate, InteractionUpdate, InteractionInDB  # Modelos Pydantic
from .interaction_models import Interaction  # Modelo SQLAlchemy
from .property import PropertyCreate, PropertyUpdate, PropertyInDB  # Modelos Pydantic
from .property_models import Property  # Modelo SQLAlchemy

__all__ = [
    # Base models
    'BaseDBModel', 'BaseCreateModel', 'BaseUpdateModel', 'StatusEnum',
    
    # User State
    'UserState', 'UserStateCreate', 'UserStateUpdate', 'UserStateInDB',
    
    # Conversation
    'Conversation', 'ConversationCreate', 'ConversationUpdate', 'ConversationInDB',
    
    # Message
    'Message', 'MessageCreate', 'MessageUpdate', 'MessageInDB',
    
    # Appointment
    'Appointment', 'AppointmentCreate', 'AppointmentUpdate', 'AppointmentInDB',
    
    # Document
    'Document', 'DocumentCreate', 'DocumentUpdate', 'DocumentInDB',
    
    # Interaction
    'Interaction', 'InteractionCreate', 'InteractionUpdate', 'InteractionInDB',
    
    # Property
    'Property', 'PropertyCreate', 'PropertyUpdate', 'PropertyInDB'
]
