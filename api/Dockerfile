# Используем свежий образ Python
FROM python:3.14-slim-bookworm

# Аргументы и переменные окружения
ARG MSEARCH_ENV=production
ENV MSEARCH_ENV=${MSEARCH_ENV} \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    # Специфично для Granian и Litestar (ускоряет работу с GIL)
    PYTHONMALLOC=malloc

# Ставим только необходимые системные зависимости 
# (libgomp1 нужен для faster-whisper/CTranslate2)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Сначала копируем только requirements, чтобы закэшировать слой установки
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем остальной код
# COPY . .
COPY ./requirements.txt .

# Делаем скрипт исполняемым
COPY ./entrypoint.sh .
RUN chmod +x entrypoint.sh

# Дефолтные порты
ARG PORT_API=8888
ENV PORT_API=${PORT_API}
EXPOSE ${PORT_API}

# Запускаем через bash скрипт
CMD ["./entrypoint.sh"]