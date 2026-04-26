import os
import logging
from contextlib import asynccontextmanager

from litestar import Litestar
from litestar.config.cors import CORSConfig

from app.routes.status import StatusController
from app.routes.tasks import TaskController
from app.routes.search import SearchController
from app.routes.auth import login, protected_route

from app.core.config import settings
from app.core.db import db_plugin
from app.core.ml import ml_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

HOST = settings.api.host_ip
PORT = settings.api.port_api

@asynccontextmanager
async def lifespan(app: Litestar):
    """
    Управление жизненным циклом приложения.
    Создание таблиц БД Litestar берет на себя через db_plugin.
    Здесь мы только загружаем ML-модели в память.
    """
    logging.info(f"Рабочая директория: {os.getcwd()}")
    try:
        ml_service.load_models()
        logging.info("ML модели успешно загружены в пулы потоков.")
        yield
    except Exception as e:
        logging.error(f"Ошибка инициализации: {e}", exc_info=True)
        raise
    finally:
        ml_service.shutdown()
        logging.info("Очистка ресурсов ML завершена.")

# Настройка CORS
cors_config = CORSConfig(
    allow_origins=[
        f"http://{HOST}",
        f"http://{HOST}:{PORT}",
        "http://127.0.0.1",
        "http://localhost",
        "http://localhost:8080"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Сборка приложения Litestar
app = Litestar(
    route_handlers=[
        StatusController,
        TaskController,
        SearchController,
        login,
        protected_route
    ],
    lifespan=[lifespan],
    cors_config=cors_config,
    plugins=[db_plugin],
    debug=True
)
