"""API endpoints para recomendaciones de propiedades inmobiliarias."""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_

from app.core.database import get_db_session
from app.models.property_models import Property
from app.models.property import PropertyCreate, PropertyUpdate, PropertyInDB
from app.utils.logger import logger

router = APIRouter(prefix="/api/v1/properties", tags=["properties"])

@router.get("/", response_model=List[PropertyInDB])
async def get_properties(
    property_type: Optional[str] = Query(None, description="Tipo de propiedad (casa, departamento, terreno, local, oficina)"),
    operation_type: Optional[str] = Query(None, description="Tipo de operación (venta, renta, alquiler)"),
    min_price: Optional[float] = Query(None, description="Precio mínimo"),
    max_price: Optional[float] = Query(None, description="Precio máximo"),
    location: Optional[str] = Query(None, description="Ubicación"),
    min_bedrooms: Optional[int] = Query(None, description="Número mínimo de habitaciones"),
    min_bathrooms: Optional[int] = Query(None, description="Número mínimo de baños"),
    min_area: Optional[float] = Query(None, description="Área mínima en m²"),
    limit: int = Query(10, description="Número máximo de resultados"),
    offset: int = Query(0, description="Número de resultados a omitir"),
    db: AsyncSession = Depends(get_db_session)
):
    """Obtiene propiedades con filtros opcionales."""
    try:
        # Construir consulta base
        query = select(Property).where(Property.is_available == True)
        
        # Aplicar filtros
        if property_type:
            query = query.where(Property.property_type == property_type.lower())
        
        if operation_type:
            query = query.where(Property.operation_type == operation_type.lower())
        
        if min_price is not None:
            query = query.where(Property.price >= min_price)
        
        if max_price is not None:
            query = query.where(Property.price <= max_price)
        
        if location:
            query = query.where(or_(
                Property.location.ilike(f"%{location}%"),
                Property.address.ilike(f"%{location}%")
            ))
        
        if min_bedrooms is not None:
            query = query.where(Property.bedrooms >= min_bedrooms)
        
        if min_bathrooms is not None:
            query = query.where(Property.bathrooms >= min_bathrooms)
        
        if min_area is not None:
            query = query.where(Property.area_m2 >= min_area)
        
        # Ordenar por precio y aplicar paginación
        query = query.order_by(Property.price).offset(offset).limit(limit)
        
        result = await db.execute(query)
        properties = result.scalars().all()
        
        logger.info(f"Consulta de propiedades: {len(properties)} resultados encontrados")
        return properties
        
    except Exception as e:
        logger.error(f"Error al consultar propiedades: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@router.get("/recommendations", response_model=List[PropertyInDB])
async def get_property_recommendations(
    user_query: str = Query(..., description="Consulta del usuario para recomendaciones"),
    limit: int = Query(5, description="Número máximo de recomendaciones"),
    db: AsyncSession = Depends(get_db_session)
):
    """Obtiene recomendaciones de propiedades basadas en la consulta del usuario."""
    try:
        # Normalizar la consulta
        query_lower = user_query.lower()
        
        # Extraer información de la consulta
        property_types = []
        operation_types = []
        price_range = None
        location_keywords = []
        
        # Detectar tipo de propiedad
        if any(word in query_lower for word in ["casa", "house", "vivienda"]):
            property_types.append("casa")
        if any(word in query_lower for word in ["departamento", "apartamento", "depto", "apto"]):
            property_types.append("departamento")
        if any(word in query_lower for word in ["terreno", "lote", "parcela"]):
            property_types.append("terreno")
        if any(word in query_lower for word in ["local", "comercial", "tienda"]):
            property_types.append("local")
        if any(word in query_lower for word in ["oficina", "office"]):
            property_types.append("oficina")
        
        # Detectar tipo de operación
        if any(word in query_lower for word in ["venta", "comprar", "buy"]):
            operation_types.append("venta")
        if any(word in query_lower for word in ["renta", "alquiler", "rent", "alquilar"]):
            operation_types.append("renta")
        
        # Detectar palabras clave de ubicación comunes
        location_keywords = [word for word in query_lower.split() if len(word) > 3]
        
        # Construir consulta
        query = select(Property).where(Property.is_available == True)
        
        # Aplicar filtros basados en la consulta
        if property_types:
            query = query.where(Property.property_type.in_(property_types))
        
        if operation_types:
            query = query.where(Property.operation_type.in_(operation_types))
        
        if location_keywords:
            location_conditions = []
            for keyword in location_keywords:
                location_conditions.append(Property.location.ilike(f"%{keyword}%"))
                location_conditions.append(Property.address.ilike(f"%{keyword}%"))
            if location_conditions:
                query = query.where(or_(*location_conditions))
        
        # Ordenar por relevancia (precio, fecha de creación)
        query = query.order_by(Property.created_at.desc()).limit(limit)
        
        result = await db.execute(query)
        properties = result.scalars().all()
        
        logger.info(f"Recomendaciones de propiedades para '{user_query}': {len(properties)} resultados")
        return properties
        
    except Exception as e:
        logger.error(f"Error al obtener recomendaciones de propiedades: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@router.get("/{property_id}", response_model=PropertyInDB)
async def get_property_by_id(
    property_id: int,
    db: AsyncSession = Depends(get_db_session)
):
    """Obtiene una propiedad específica por ID."""
    try:
        result = await db.execute(select(Property).where(Property.id == property_id))
        property_obj = result.scalar_one_or_none()
        
        if not property_obj:
            raise HTTPException(status_code=404, detail="Propiedad no encontrada")
        
        return property_obj
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener propiedad {property_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@router.post("/", response_model=PropertyInDB)
async def create_property(
    property_data: PropertyCreate,
    db: AsyncSession = Depends(get_db_session)
):
    """Crea una nueva propiedad."""
    try:
        property_obj = Property(**property_data.dict())
        db.add(property_obj)
        await db.commit()
        await db.refresh(property_obj)
        
        logger.info(f"Nueva propiedad creada: {property_obj.id}")
        return property_obj
        
    except Exception as e:
        logger.error(f"Error al crear propiedad: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@router.put("/{property_id}", response_model=PropertyInDB)
async def update_property(
    property_id: int,
    property_data: PropertyUpdate,
    db: AsyncSession = Depends(get_db_session)
):
    """Actualiza una propiedad existente."""
    try:
        result = await db.execute(select(Property).where(Property.id == property_id))
        property_obj = result.scalar_one_or_none()
        
        if not property_obj:
            raise HTTPException(status_code=404, detail="Propiedad no encontrada")
        
        # Actualizar solo los campos proporcionados
        update_data = property_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(property_obj, field, value)
        
        await db.commit()
        await db.refresh(property_obj)
        
        logger.info(f"Propiedad actualizada: {property_id}")
        return property_obj
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar propiedad {property_id}: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@router.delete("/{property_id}")
async def delete_property(
    property_id: int,
    db: AsyncSession = Depends(get_db_session)
):
    """Elimina una propiedad (marca como no disponible)."""
    try:
        result = await db.execute(select(Property).where(Property.id == property_id))
        property_obj = result.scalar_one_or_none()
        
        if not property_obj:
            raise HTTPException(status_code=404, detail="Propiedad no encontrada")
        
        property_obj.is_available = False
        await db.commit()
        
        logger.info(f"Propiedad marcada como no disponible: {property_id}")
        return {"message": "Propiedad eliminada exitosamente"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar propiedad {property_id}: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error interno del servidor") 