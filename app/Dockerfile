# syntax=docker/dockerfile:1
ARG NODE_VERSION=22.14.0
FROM node:${NODE_VERSION}-slim

# Задаем рабочую директорию
WORKDIR /usr/src/app

# Копируем package.json и package-lock.json (для кэширования слоев)
COPY package*.json ./

# Устанавливаем зависимости. 
# Используем ci (Clean Install) для надежности, если есть package-lock.json
RUN npm install

# Копируем остальной код проекта
COPY . .

# Передаем аргументы из docker-compose (теперь с префиксом VITE_)
ARG VITE_APP_SERVER_PORT=80
ENV VITE_APP_SERVER_PORT=${VITE_APP_SERVER_PORT}

# Открываем порт
EXPOSE ${VITE_APP_SERVER_PORT}

# В Vite нужно обязательно передавать флаг --host, чтобы сервер слушал 0.0.0.0
# Порт передается через флаг --port
# Убираем npm install из CMD, так как мы уже сделали его на этапе RUN (это сильно ускорит старт контейнера)
CMD ["sh", "-c", "npm run dev -- --host 0.0.0.0 --port ${VITE_APP_SERVER_PORT}"]