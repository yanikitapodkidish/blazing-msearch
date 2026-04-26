from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from pgvector.psycopg import register_vector_async
from litestar_psycopg import PsycopgConfig, PsycopgPlugin, AsyncConnectionPoolConfig

from app.core.config import settings

async def configure_connection(conn: AsyncConnection):
    """
    Этот хук вызывается каждый раз, когда пул создает новое соединение с Postgres.
    Учит сырой psycopg бинарно парсить тип vector без лишнего оверхеда.
    """
    await register_vector_async(conn)

# TODO: Убрать дублирование dsn
# dsn = f"postgresql://{settings.db.user}:{settings.db.password}@{settings.db.host}:{settings.db.port}/{settings.db.db}"

psycopg_config = PsycopgConfig(
    pool_config=AsyncConnectionPoolConfig(
        conninfo=settings.db.dsn,
        min_size=2,
        max_size=10,
        timeout=30.0,
        configure=configure_connection,
        kwargs={"autocommit": False}
    )
)

db_plugin = PsycopgPlugin(config=psycopg_config)

def get_pool() -> AsyncConnectionPool:
    """Возвращает живой пул после старта приложения."""
    pool = psycopg_config.pool_instance
    if pool is None:
        raise RuntimeError("DB pool is not initialized yet")
    return pool