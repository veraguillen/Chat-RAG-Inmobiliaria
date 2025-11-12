-- Script para crear la tabla de propiedades inmobiliarias
-- Ejecutar después de 01_setup_database.sql

CREATE TABLE IF NOT EXISTS properties (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    property_type VARCHAR(50) NOT NULL, -- casa, departamento, terreno, local, oficina
    operation_type VARCHAR(50) NOT NULL, -- venta, renta, alquiler
    price DECIMAL(15,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'MXN' NOT NULL,
    location VARCHAR(255) NOT NULL,
    address VARCHAR(500),
    bedrooms INTEGER,
    bathrooms INTEGER,
    area_m2 DECIMAL(10,2),
    parking_spaces INTEGER,
    features JSONB DEFAULT '[]'::jsonb NOT NULL, -- características especiales
    images JSONB DEFAULT '[]'::jsonb NOT NULL, -- URLs de imágenes
    contact_phone VARCHAR(50),
    contact_email VARCHAR(255),
    is_available BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Crear índices para mejorar el rendimiento de las consultas
CREATE INDEX IF NOT EXISTS idx_properties_property_type ON properties(property_type);
CREATE INDEX IF NOT EXISTS idx_properties_operation_type ON properties(operation_type);
CREATE INDEX IF NOT EXISTS idx_properties_price ON properties(price);
CREATE INDEX IF NOT EXISTS idx_properties_location ON properties(location);
CREATE INDEX IF NOT EXISTS idx_properties_is_available ON properties(is_available);
CREATE INDEX IF NOT EXISTS idx_properties_created_at ON properties(created_at);

-- Crear índice compuesto para búsquedas comunes
CREATE INDEX IF NOT EXISTS idx_properties_search ON properties(property_type, operation_type, price, location, is_available);

-- Insertar algunos datos de ejemplo
INSERT INTO properties (title, description, property_type, operation_type, price, location, address, bedrooms, bathrooms, area_m2, features) VALUES
('Casa moderna en zona residencial', 'Hermosa casa de 3 habitaciones con acabados de lujo, cocina equipada y jardín privado.', 'casa', 'venta', 2500000.00, 'Polanco, CDMX', 'Av. Presidente Masaryk 123, Polanco', 3, 2, 180.0, '["Jardín", "Cocina equipada", "Estacionamiento", "Seguridad 24/7"]'),
('Departamento en condominio de lujo', 'Departamento de 2 habitaciones con vista panorámica, amenidades completas y seguridad.', 'departamento', 'renta', 25000.00, 'Condesa, CDMX', 'Tamaulipas 45, Condesa', 2, 2, 120.0, '["Vista panorámica", "Gimnasio", "Alberca", "Seguridad"]'),
('Local comercial en plaza', 'Local comercial de 80m² en plaza con alto tráfico, ideal para restaurante o tienda.', 'local', 'venta', 3500000.00, 'Centro Histórico, CDMX', 'Av. Juárez 100, Centro', NULL, 1, 80.0, '["Alto tráfico", "Plaza comercial", "Estacionamiento"]'),
('Oficina ejecutiva', 'Oficina ejecutiva de 150m² con recepción, sala de juntas y estacionamiento privado.', 'oficina', 'renta', 45000.00, 'Santa Fe, CDMX', 'Av. Vasco de Quiroga 3000, Santa Fe', NULL, 2, 150.0, '["Recepción", "Sala de juntas", "Estacionamiento", "Seguridad"]'),
('Terreno residencial', 'Terreno de 500m² en zona residencial, listo para construir, con todos los servicios.', 'terreno', 'venta', 1800000.00, 'Lomas de Chapultepec, CDMX', 'Paseo de la Reforma 2000, Lomas', NULL, NULL, 500.0, '["Servicios completos", "Zona residencial", "Vista panorámica"]');

-- Crear trigger para actualizar updated_at automáticamente
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_properties_updated_at 
    BEFORE UPDATE ON properties 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Comentarios sobre la tabla
COMMENT ON TABLE properties IS 'Tabla para almacenar información de propiedades inmobiliarias';
COMMENT ON COLUMN properties.property_type IS 'Tipo de propiedad: casa, departamento, terreno, local, oficina';
COMMENT ON COLUMN properties.operation_type IS 'Tipo de operación: venta, renta, alquiler';
COMMENT ON COLUMN properties.features IS 'Array JSON con características especiales de la propiedad';
COMMENT ON COLUMN properties.images IS 'Array JSON con URLs de imágenes de la propiedad'; 