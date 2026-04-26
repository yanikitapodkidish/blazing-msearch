#!/bin/bash
set -e

echo "Starting MediaSearch Blazing API on port ${PORT_API}..."

# Если в dev режиме - включаем автоперезагрузку
if [ "$MSEARCH_ENV" = "development" ]; then
    echo "Running in development mode with auto-reload..."
    RELOAD_FLAG="--reload"
else
    RELOAD_FLAG=""
fi

# Запускаем Granian CLI:
# - interface: asgi (так как Litestar)
# - loop: uvloop (для максимальной скорости)
# - threads/workers: 1 воркер, чтобы не дублировать Whisper-пул в памяти
exec granian --interface asgi --loop uvloop --host 0.0.0.0 --port ${PORT_API} $RELOAD_FLAG app.server:app