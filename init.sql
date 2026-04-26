CREATE EXTENSION IF NOT EXISTS vector;

-- Пользователи
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    password BYTEA NOT NULL,
    access_level SMALLINT DEFAULT 0 CHECK (access_level BETWEEN 0 AND 3),
    active BOOLEAN DEFAULT TRUE
);

-- Задачи (протоколы)
CREATE TABLE IF NOT EXISTS tasks (
    task_id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(255),
    description TEXT,
    status VARCHAR(50) DEFAULT 'created',
    access_level SMALLINT DEFAULT 0 CHECK (access_level BETWEEN 0 AND 3),

    -- Флаги прогресса для надежного resume при падении
    is_transcribed BOOLEAN DEFAULT FALSE,
    is_embedded BOOLEAN DEFAULT FALSE,

    -- Медиафайл
    is_save_media BOOLEAN DEFAULT FALSE,
    is_media_saved BOOLEAN DEFAULT FALSE,
    media_path TEXT,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Триггер автообновления updated_at
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS tasks_updated_at ON tasks;
CREATE TRIGGER tasks_updated_at
    BEFORE UPDATE ON tasks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Полный транскрипт (одна строка = одна задача)
CREATE TABLE IF NOT EXISTS transcriptions (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL UNIQUE REFERENCES tasks(task_id) ON DELETE CASCADE,
    segments JSONB NOT NULL,
    full_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Куски для векторного поиска
CREATE TABLE IF NOT EXISTS transcription_chunks (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    access_level SMALLINT DEFAULT 0 CHECK (access_level BETWEEN 0 AND 3),
    start_time VARCHAR(20),
    end_time VARCHAR(20),
    text TEXT NOT NULL,
    embedding vector(768)
);

-- HNSW ЧАСТИЧНЫЕ индексы для косинусного поиска по каждому уровню секретности
CREATE INDEX IF NOT EXISTS idx_chunks_emb_lvl_0
    ON transcription_chunks USING hnsw (embedding vector_cosine_ops)
    WHERE access_level = 0;

CREATE INDEX IF NOT EXISTS idx_chunks_emb_lvl_1
    ON transcription_chunks USING hnsw (embedding vector_cosine_ops)
    WHERE access_level = 1;

CREATE INDEX IF NOT EXISTS idx_chunks_emb_lvl_2
    ON transcription_chunks USING hnsw (embedding vector_cosine_ops)
    WHERE access_level = 2;

CREATE INDEX IF NOT EXISTS idx_chunks_emb_lvl_3
    ON transcription_chunks USING hnsw (embedding vector_cosine_ops)
    WHERE access_level = 3;

-- Индекс для быстрой выборки чанков по task_id
CREATE INDEX IF NOT EXISTS idx_chunks_task_id
    ON transcription_chunks (task_id);