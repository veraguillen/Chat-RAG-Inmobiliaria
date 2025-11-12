-- Habilita la extensión pgvector. Si ya está habilitada, no hará nada.
CREATE EXTENSION IF NOT EXISTS vector;

-- Crea la tabla para almacenar los documentos y sus embeddings.
-- NOTA: Ajusta el número en VECTOR(1536) a la dimensión exacta de tu modelo de embedding.
-- Ejemplo: 'text-embedding-ada-002' de OpenAI es 1536. Modelos de Hugging Face pueden ser 384, 768, etc.
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    source VARCHAR(255), -- Origen del documento, ej: 'nombre_archivo.txt'
    embedding VECTOR(1536) -- ¡¡¡AJUSTAR ESTA DIMENSIÓN!!!
);

-- (Opcional, pero recomendado) Crea un índice para acelerar las búsquedas de similitud.
-- Esto es más efectivo para tablas grandes.
CREATE INDEX ON documents USING HNSW (embedding vector_l2_ops);

-- Agregar metadatos adicionales para mejorar las capacidades de búsqueda
ALTER TABLE documents ADD COLUMN metadata JSONB;
ALTER TABLE documents ADD COLUMN created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE documents ADD COLUMN updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

-- Crear índice de texto para búsquedas por palabras clave
CREATE INDEX idx_documents_content_gin ON documents USING GIN (to_tsvector('spanish', content));

-- Agregar función para actualizar timestamp de última modificación
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
   NEW.updated_at = CURRENT_TIMESTAMP;
   RETURN NEW;
END;
$$ language 'plpgsql';

-- Crear trigger para actualizar automáticamente el timestamp
CREATE TRIGGER update_documents_timestamp
BEFORE UPDATE ON documents
FOR EACH ROW EXECUTE PROCEDURE update_timestamp();
