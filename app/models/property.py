from datetime import datetime
from typing import Optional
from pydantic import Field
from .base import BaseDBModel, BaseCreateModel, BaseUpdateModel

class PropertyBase(BaseDBModel):
    """Modelo base para propiedades inmobiliarias"""
    title: str
    description: Optional[str] = None
    property_type: str  # casa, departamento, terreno, local, oficina
    operation_type: str  # venta, renta, alquiler
    price: float
    currency: str = "MXN"
    location: str
    address: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    area_m2: Optional[float] = None
    parking_spaces: Optional[int] = None
    features: list = Field(default_factory=list)  # características especiales
    images: list = Field(default_factory=list)  # URLs de imágenes
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    is_available: bool = True

class PropertyCreate(BaseCreateModel):
    """Datos para crear una nueva propiedad"""
    title: str
    description: Optional[str] = None
    property_type: str
    operation_type: str
    price: float
    currency: str = "MXN"
    location: str
    address: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    area_m2: Optional[float] = None
    parking_spaces: Optional[int] = None
    features: Optional[list] = Field(default_factory=list)
    images: Optional[list] = Field(default_factory=list)
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    is_available: bool = True

class PropertyUpdate(BaseUpdateModel):
    """Datos para actualizar una propiedad existente"""
    title: Optional[str] = None
    description: Optional[str] = None
    property_type: Optional[str] = None
    operation_type: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    location: Optional[str] = None
    address: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    area_m2: Optional[float] = None
    parking_spaces: Optional[int] = None
    features: Optional[list] = None
    images: Optional[list] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    is_available: Optional[bool] = None

class PropertyInDB(PropertyBase):
    class Config:
        table_name = "properties"

Property = PropertyInDB 