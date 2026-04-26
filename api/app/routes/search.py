from litestar import Controller, get
from litestar.di import Provide
from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.core.models import User, SearchResult
from app.routes.auth import get_current_user
from app.core.ml import ml_service


class SearchController(Controller):
    path = "/tasks/search"
    dependencies = {"current_user": Provide(get_current_user)}

    @get()
    async def get_search_results(
        self, 
        search_str: str, 
        current_user: User, 
        db_connection: AsyncConnection
    ) -> list[SearchResult]:
        """
        Семантический поиск по транскриптам с учетом уровня доступа.
        Использует эмбеддинги E5 и HNSW-индексы в PostgreSQL.
        """
        # Вектор запроса от E5 (is_query=True добавит префикс "query: ")
        query_vector = await ml_service.get_embedding(search_str, is_query=True)

        # Ищем в PostgreSQL с учетом уровня доступа пользователя.
        # Оператор <=> считает косинусное расстояние.
        sql = """
            SELECT task_id, start_time, end_time, text
            FROM transcription_chunks
            WHERE access_level <= %s
            ORDER BY embedding <=> %s::vector
            LIMIT 10;
        """
        
        # Блейзинг маппинг: psycopg сам соберет list[SearchResult] под капотом
        async with db_connection.cursor(row_factory=class_row(SearchResult)) as cur:
            await cur.execute(sql, (current_user.access_level, query_vector))
            return await cur.fetchall()