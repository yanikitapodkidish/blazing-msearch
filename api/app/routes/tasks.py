import asyncio
from typing import Annotated

from litestar import Controller, post, get, delete
from litestar.di import Provide
from litestar.exceptions import ClientException
from litestar.params import Body
from litestar.enums import RequestEncodingType
from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.core.models import User, Task, TaskStatus, UploadTaskForm
from app.routes.auth import get_current_user
from app.core.task import task_service


class TaskController(Controller):
    path = "/tasks"
    dependencies = {"current_user": Provide(get_current_user)}

    # --- Получение списка задач ---
    @get()
    async def get_all_tasks(self, current_user: User, db_connection: AsyncConnection) -> list[Task]:
        """Отдаем только те задачи, к которым есть доступ (по убыванию даты обновления)."""
        sql = "SELECT * FROM tasks WHERE access_level <= %s ORDER BY updated_at DESC"
        async with db_connection.cursor(row_factory=class_row(Task)) as cur:
            await cur.execute(sql, (current_user.access_level,))
            return await cur.fetchall()

    # --- Получение одной задачи ---
    @get("/{task_id:str}")
    async def get_task(self, task_id: str, current_user: User, db_connection: AsyncConnection) -> Task:
        return await task_service.get_task(db_connection, task_id, current_user.access_level)

    # --- БЛЕЙЗИНГ ТРАНСКРИПТ (Сплошной текст + Сегменты) ---
    @get("/{task_id:str}/transcript")
    async def get_transcription(self, task_id: str, current_user: User, db_connection: AsyncConnection) -> dict:
        task = await task_service.get_task(db_connection, task_id, current_user.access_level)

        if not task.is_transcribed:
            raise ClientException("Transcription is not ready yet")

        full_text, segments = await task_service.get_transcription(db_connection, task_id)
        return {"task_id": task_id, "full_text": full_text, "segments": segments}

    # --- Загрузка файла (multipart/form-data) ---
    @post("/file", request_max_body_size=500 * 1024 * 1024)  # Лимит 500 МБ
    async def upload_file(
        self, 
        current_user: User, 
        db_connection: AsyncConnection,
        data: Annotated[UploadTaskForm, Body(media_type=RequestEncodingType.MULTI_PART)]
    ) -> dict:
        # Безопасно ограничиваем уровень секретности уровнем текущего юзера
        actual_access_level = min(data.access_level, current_user.access_level)

        # Генерируем путь и сохраняем файл
        file_path = await task_service.save_upload(data.data)
        
        # Создаем задачу в базе
        task = await task_service.create(
            db_conn=db_connection, 
            name=data.name, 
            description=data.description, 
            media_path=file_path, 
            access_level=actual_access_level,
            is_save_media=data.is_save_media
        )
        
        # Кидаем в фоне в пул обработки
        asyncio.create_task(task_service.process_task(task.task_id))
        return {"message": "Task queued", "task_id": task.task_id}

    # --- Отмена задачи ---
    @post("/{task_id:str}/cancel")
    async def cancel_task_route(self, task_id: str, current_user: User, db_connection: AsyncConnection) -> dict:
        task = await task_service.get_task(db_connection, task_id, current_user.access_level)
        await task_service.cancel_task(db_connection, task.task_id)
        return {"message": "Task cancellation requested"}

    # --- Перезапуск задачи ---
    @post("/{task_id:str}/restart")
    async def restart_task_route(self, task_id: str, current_user: User, db_connection: AsyncConnection) -> dict:
        task = await task_service.get_task(db_connection, task_id, current_user.access_level)
        
        # Нельзя перезапустить задачу, если нет медиафайла
        if not task.is_media_saved or not task.media_path:
            raise ClientException("Cannot restart task: media file was not saved.")
            
        # Нельзя перезапустить активно летящую или завершенную задачу
        if task.status not in (TaskStatus.FAILED, TaskStatus.CANCELED):
            raise ClientException("Only failed or canceled tasks can be restarted.")

        # Ставим статус "В очереди" и кидаем в пул
        await task_service.update_status(db_connection, task.task_id, task.access_level, TaskStatus.QUEUED)
        asyncio.create_task(task_service.process_task(task.task_id))
        
        return {"message": "Task restart requested"}

    # --- Удаление задачи ---
    @delete("/{task_id:str}")
    async def delete_task_route(self, task_id: str, current_user: User, db_connection: AsyncConnection) -> None:
        await task_service.delete_task(db_connection, task_id, current_user.access_level)