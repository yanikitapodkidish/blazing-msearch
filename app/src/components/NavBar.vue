<script setup>
import { useAppStore } from '@/store'
import { useRouter } from 'vue-router'
import { computed } from 'vue'

const store = useAppStore();
const router = useRouter();

// Извлекаем username из JWT токена
const currentUser = computed(() => {
    if (!store.token) return null;
    try {
        // Токен имеет формат: header.payload.signature
        const payloadBase64 = store.token.split('.')[1];
        // Декодируем base64url -> base64 -> string
        const decodedJson = atob(payloadBase64.replace(/-/g, '+').replace(/_/g, '/'));
        const payload = JSON.parse(decodedJson);
        return payload.sub; // "sub" содержит username
    } catch (e) {
        console.error("Ошибка декодирования токена", e);
        return null;
    }
});

const logOut = () => {
    store.logout();
    router.push({ path: '/login' })
}
</script>

<template>
    <nav class="navbar">
        <div class="navbar-container">
            
            <!-- Левая часть: Лого + Меню -->
            <div class="navbar-left">
                <a class="navbar-brand" @click.prevent="$router.push('/')">
                    <svg class="nav-logo" width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path fill-rule="evenodd" clip-rule="evenodd" d="M14 5C9.02944 5 5 9.02944 5 14C5 18.9706 9.02944 23 14 23C16.125 23 18.078 22.2635 19.6177 21.0319L24.2929 25.7071C24.6834 26.0976 25.3166 26.0976 25.7071 25.7071C26.0976 25.3166 26.0976 24.6834 25.7071 24.2929L21.0319 19.6177C22.2635 18.078 23 16.125 23 14C23 9.02944 18.9706 5 14 5ZM7 14C7 10.134 10.134 7 14 7C17.866 7 21 10.134 21 14C21 17.866 17.866 21 14 21C10.134 21 7 17.866 7 14Z" fill="white"/>
                        <path d="M11 14L11 14" stroke="white" stroke-width="2" stroke-linecap="round"/>
                        <path d="M14 11V17" stroke="white" stroke-width="2" stroke-linecap="round"/>
                        <path d="M17 13V15" stroke="white" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                </a>

                <div v-if="store.isAuthenticated" class="nav-items">
                    <a class="nav-link" @click.prevent="$router.push(`/search`)">Поиск</a>
                    <a class="nav-link" @click.prevent="$router.push(`/protocols`)">Файлы</a>
                    <a class="nav-link" @click.prevent="$router.push(`/upload`)">Загрузить</a>
                </div>
            </div>

            <!-- Правая часть: Логин/Выход + Имя пользователя -->
            <div class="navbar-right">
                <a v-if="!store.isAuthenticated" class="nav-link" @click.prevent="$router.push(`/login`)">Войти</a>
                
                <!-- НОВЫЙ БЛОК ДЛЯ АВТОРИЗОВАННЫХ -->
                <div v-if="store.isAuthenticated" class="user-menu">
                    <!-- Иконка профиля и имя пользователя -->
                    <div class="user-badge">
                        <svg class="octicon-person" viewBox="0 0 16 16" width="16" height="16"><path fill="currentColor" fill-rule="evenodd" d="M10.561 8.073a6.005 6.005 0 013.432 5.142.75.75 0 11-1.498.07 4.5 4.5 0 00-8.99 0 .75.75 0 01-1.498-.07 6.004 6.004 0 013.431-5.142 3.999 3.999 0 115.123 0zM10.5 5a2.5 2.5 0 10-5 0 2.5 2.5 0 005 0z"></path></svg>
                        <span class="username">{{ currentUser }}</span>
                    </div>
                    <a class="nav-link sign-out" @click.prevent="logOut">Выйти</a>
                </div>
            </div>
        </div>
    </nav>
</template>

<style scoped>
.navbar {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 62px; /* Стандартная высота хедера GitHub */
    background-color: #24292f;
    color: rgba(255, 255, 255, 0.7);
    z-index: 1000;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
}

.navbar-container {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    max-width: 1280px; /* Ограничитель ширины контента (чтобы не было 65%) */
    margin: 0 auto;
    padding: 0 16px; /* Внутренние отступы */
    height: 100%;
    box-sizing: border-box;
}

.navbar-left {
    display: flex;
    align-items: center;
    gap: 16px; /* Отступ между лого и меню */
}

.navbar-brand {
    display: flex;
    align-items: center;
    color: #ffffff;
    cursor: pointer;
    margin-right: 8px;
}
.navbar-brand:hover {
    opacity: 0.8;
}

.octicon-mark {
    fill: currentColor;
}

.nav-items {
    display: flex;
    gap: 8px;
}

/* Ссылки меню */
.nav-link {
    font-weight: 600;
    font-size: 14px;
    line-height: 1.5;
    color: #ffffff;
    cursor: pointer;
    padding: 8px; /* Область клика */
    transition: color 0.2s;
    text-decoration: none;
    white-space: nowrap;
}

.nav-link:hover {
    color: rgba(255, 255, 255, 0.7); /* Чуть тусклее при наведении */
}

/* Добавляем стили для правой части меню */
.navbar-right {
    display: flex;
    align-items: center;
}

.user-menu {
    display: flex;
    align-items: center;
    gap: 16px;
}

.user-badge {
    display: flex;
    align-items: center;
    gap: 6px;
    color: rgba(255, 255, 255, 0.7);
    font-size: 14px;
    font-weight: 500;
    padding: 4px 8px;
    background-color: rgba(255, 255, 255, 0.1);
    border-radius: 6px;
    user-select: none;
}

.octicon-person {
    opacity: 0.8;
}

.username {
    max-width: 120px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.sign-out {
    /* Можно выделить кнопку выхода, если хочется */
}

@media (max-width: 768px) {
    /* На мобилках можно уменьшить отступы или скрыть лишнее */
    .nav-link {
        font-size: 13px;
    }
}
</style>
