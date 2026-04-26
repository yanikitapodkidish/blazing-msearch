import os
import json
import uuid
import logging
import asyncio
import threading

from litestar.datastructures import UploadFile
from litestar.exceptions import NotFoundException
from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.core.models import Task, TaskStatus
from app.core.db import get_pool
from app.core.ml import ml_service
from app.core.chunker import create_optimal_chunks
from app.core.broadcaster import broadcaster
from app.core.exceptions import InvalidFileFormat


class TaskService:
    def __init__(self):
        # Глобальный словарь для хранения флагов отмены (task_id -> Event)
        self.active_tasks: dict[str, threading.Event] = {}

    async def save_upload(self, upload_file: UploadFile) -> str:
        """
        Блейзинг и RAM-безопасное сохранение файла.
        Копирует файл чанками по 64 КБ с помощью I/O, вынесенного в отдельный тред.
        """
        uploads_dir = os.environ.get("UPLOADS_DIR", "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        
        if not upload_file.filename:
            raise InvalidFileFormat("Отсутствует имя файла.")
            
        ext = os.path.splitext(upload_file.filename)[1].lower()
        if not ext:
            raise InvalidFileFormat(f"У файла '{upload_file.filename}' отсутствует расширение.")
            
        file_path = os.path.join(uploads_dir, f"{uuid.uuid4().hex}{ext}")

        def _write_to_disk():
            upload_file.file.seek(0)
            with open(file_path, "wb") as f:
                while True:
                    chunk = upload_file.file.read(65536) 
                    if not chunk:
                        break
                    f.write(chunk)

        await asyncio.to_thread(_write_to_disk)        
        return file_path

    async def create(
        self, 
        db_conn: AsyncConnection, 
        name: str | None, 
        description: str | None, 
        media_path: str, 
        access_level: int,
        is_save_media: bool = False
    ) -> Task:
        """Создает запись о задаче в БД со статусом 'queued'."""
        task_id = str(uuid.uuid4())
        name = name or f"Задача {task_id[:8]}"
        description = description or ""
        
        sql = """
            INSERT INTO tasks (
                task_id, name, description, media_path, 
                access_level, is_save_media, is_media_saved, status
            ) VALUES (%s, %s, %s, %s, %s, %s, TRUE, 'queued')
            RETURNING *;
        """
        
        async with db_conn.cursor(row_factory=class_row(Task)) as cur:
            await cur.execute(sql, (
                task_id, name, description, media_path, 
                access_level, is_save_media
            ))
            task = await cur.fetchone()
            
        await db_conn.commit()
        return task

    async def update_status(self, db_conn: AsyncConnection, task_id: str, task_access_level: int, status: TaskStatus):
        """Вспомогательный метод для обновления статуса и рассылки SSE."""
        sql = "UPDATE tasks SET status = %s WHERE task_id = %s;"
        await db_conn.execute(sql, (status.value, task_id))
        await db_conn.commit()
        broadcaster.publish(task_id, task_access_level=task_access_level, status=status.value)

    async def get_task(self, db_conn: AsyncConnection, task_id: str, access_level: int) -> Task:
        """Достает задачу с проверкой уровня доступа."""
        sql = "SELECT * FROM tasks WHERE task_id = %s AND access_level <= %s"
        async with db_conn.cursor(row_factory=class_row(Task)) as cur:
            await cur.execute(sql, (task_id, access_level))
            task = await cur.fetchone()

        if not task:
            raise NotFoundException("Task not found or access denied")
        return task

    async def get_transcription(self, db_conn: AsyncConnection, task_id: str) -> tuple[str, list]:
        """Достает полный текст и сегменты транскрипции."""
        sql = "SELECT full_text, segments FROM transcriptions WHERE task_id = %s"
        async with db_conn.cursor() as cur:
            await cur.execute(sql, (task_id,))
            res = await cur.fetchone()

        if not res:
            raise NotFoundException("Transcription data not found")
        return res[0], res[1]

    async def process_task(self, task_id: str):
        """Блейзинг-быстрый конечный автомат транскрибации и векторизации."""
        pool = get_pool()
        async with pool.connection() as db_conn:
            sql = "SELECT * FROM tasks WHERE task_id = %s"
            async with db_conn.cursor(row_factory=class_row(Task)) as cur:
                await cur.execute(sql, (task_id,))
                task = await cur.fetchone()

            if not task or not task.is_media_saved or not task.media_path:
                raise ValueError(f"Задача {task_id} не готова к запуску (нет медиа)")

            cancel_event = threading.Event()
            self.active_tasks[task_id] = cancel_event

            try:
                raw_segments = None
                
                # --- ЭТАП 1: ТРАНСКРИБАЦИЯ ---
                if not task.is_transcribed:
                    async def on_start_transcribing():
                        if cancel_event.is_set():
                            return
                            
                        pool = get_pool()
                        async with pool.connection() as conn:
                            await self.update_status(conn, task_id, task.access_level, TaskStatus.PROCESSING)

                    def on_progress_transcribing(percent: int, eta_seconds: int):
                        broadcaster.publish(
                            task_id, 
                            task_access_level=task.access_level, 
                            progress=percent,
                            eta=eta_seconds
                        )

                    raw_segments = await ml_service.transcribe(
                        task.media_path,
                        cancel_event,
                        on_start_transcribing,
                        on_progress_transcribing
                    )
                    
                    segments_json = json.dumps(raw_segments, ensure_ascii=False)
                    full_text = " ".join([s["text"] for s in raw_segments])
                    
                    await db_conn.execute(
                        "INSERT INTO transcriptions (task_id, segments, full_text) VALUES (%s, %s, %s)",
                        (task_id, segments_json, full_text)
                    )
                    
                    await db_conn.execute(
                        "UPDATE tasks SET is_transcribed = TRUE, status = %s WHERE task_id = %s",
                        (TaskStatus.TRANSCRIBED.value, task_id)
                    )
                    await db_conn.commit()

                    broadcaster.publish(
                        task_id,
                        task_access_level=task.access_level,
                        status=TaskStatus.TRANSCRIBED.value, 
                        is_transcribed=True
                    )
                
                # --- ЭТАП 2: ЭМБЕДДИНГИ И ЧАНКИ ---
                if not task.is_embedded:
                    await self.update_status(db_conn, task_id, task.access_level, TaskStatus.EMBEDDING)
                    
                    if raw_segments is None:
                        async with db_conn.cursor() as cur:
                            await cur.execute("SELECT segments FROM transcriptions WHERE task_id = %s", (task_id,))
                            res = await cur.fetchone()
                            if not res:
                                raise RuntimeError(f"Транскрипция для {task_id} не найдена в базе!")
                            raw_segments = res[0] 
                    
                    if cancel_event.is_set():
                        raise asyncio.CancelledError()

                    optimal_chunks = create_optimal_chunks(raw_segments)
                    texts = [chunk["text"] for chunk in optimal_chunks]
                    vectors = await ml_service.get_embedding(texts, is_query=False)
                    
                    batch_data = [
                        (task_id, task.access_level, str(chunk["start"]), str(chunk["end"]), chunk["text"], vec)
                        for chunk, vec in zip(optimal_chunks, vectors)
                    ]
                    
                    await db_conn.execute("DELETE FROM transcription_chunks WHERE task_id = %s", (task_id,))
                    
                    insert_sql = """
                        INSERT INTO transcription_chunks (task_id, access_level, start_time, end_time, text, embedding)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """
                    async with db_conn.cursor() as cur:
                        await cur.executemany(insert_sql, batch_data)
                    
                    await db_conn.execute(
                        "UPDATE tasks SET is_embedded = TRUE, status = %s WHERE task_id = %s",
                        (TaskStatus.COMPLETED.value, task_id)
                    )
                    await db_conn.commit()

                    broadcaster.publish(
                        task_id,
                        task_access_level=task.access_level,
                        status=TaskStatus.COMPLETED.value, 
                        is_embedded=True
                    )

                # --- ЭТАП 3: ОЧИСТКА МЕДИАФАЙЛА ---
                if not task.is_save_media:
                    if os.path.exists(task.media_path):
                        os.remove(task.media_path)
                    
                    await db_conn.execute(
                        "UPDATE tasks SET is_media_saved = FALSE, media_path = NULL WHERE task_id = %s",
                        (task_id,)
                    )
                    await db_conn.commit()

                    broadcaster.publish(
                        task_id,
                        task_access_level=task.access_level,
                        is_media_saved=False, 
                        media_path=None
                    )

            except (asyncio.CancelledError, InterruptedError):
                logging.info(f"Task {task_id} canceled.")
                await db_conn.rollback()

            except Exception as e:
                logging.error(f"Task {task_id} failed: {e}", exc_info=True)
                await db_conn.rollback()
                await self.update_status(db_conn, task_id, task.access_level, TaskStatus.FAILED)
                raise
                
            finally:
                self.active_tasks.pop(task_id, None)

    async def delete_task(self, db_conn: AsyncConnection, task_id: str, access_level: int):
        """Надёжное удаление в обратном порядке с коммитом на каждом этапе."""
        task = await self.get_task(db_conn, task_id, access_level)

        if task_id in self.active_tasks:
            self.active_tasks[task_id].set()

        await db_conn.execute("DELETE FROM transcription_chunks WHERE task_id = %s", (task_id,))
        await db_conn.commit()

        await db_conn.execute("DELETE FROM transcriptions WHERE task_id = %s", (task_id,))
        await db_conn.commit()

        if task.media_path and os.path.exists(task.media_path):
            os.remove(task.media_path)

        await db_conn.execute("DELETE FROM tasks WHERE task_id = %s", (task_id,))
        await db_conn.commit()

    async def cancel_task(self, db_conn: AsyncConnection, task_id: str):
        """Отмена задачи (меняет статус и сигнализирует воркерам)."""
        cursor = await db_conn.execute(
            "SELECT access_level FROM tasks WHERE task_id = %s;", 
            (task_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            raise ValueError(f"Task {task_id} not found")
            
        task_access_level = row[0]
        if task_id in self.active_tasks:
            self.active_tasks[task_id].set()
            
        await self.update_status(db_conn, task_id, task_access_level, TaskStatus.CANCELED)


task_service = TaskService()