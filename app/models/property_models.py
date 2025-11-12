"""Modelos SQLAlchemy para la gestión de propiedades inmobiliarias."""
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

# Importar la base de datos desde el core
try:
    from app.core.database import Base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base
    Base = declarative_base()

class Property(Base):
    """Modelo SQLAlchemy para la tabla de propiedades inmobiliarias."""
    __tablename__ = "properties"
    __allow_unmapped__ = True  # Para compatibilidad con código heredado

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    property_type: Mapped[str] = mapped_column(String(50), nullable=False)  # casa, departamento, terreno, local, oficina
    operation_type: Mapped[str] = mapped_column(String(50), nullable=False)  # venta, renta, alquiler
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="MXN", nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    bedrooms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bathrooms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    area_m2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    parking_spaces: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    features: Mapped[List] = mapped_column(JSON, default=list, nullable=False)  # características especiales
    images: Mapped[List] = mapped_column(JSON, default=list, nullable=False)  # URLs de imágenes
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow, 
        nullable=False
    )
    
    def __repr__(self) -> str:
        return f"<Property(id={self.id}, title='{self.title}', type='{self.property_type}', price={self.price} {self.currency})>" 