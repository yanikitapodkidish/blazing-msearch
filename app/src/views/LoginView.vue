<script setup>
import axios from 'axios'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/store'

const username = ref('');
const password = ref('');
const isLoading = ref(false);
const errorMessage = ref(''); // Для вывода ошибок на экран

const store = useAppStore();
const router = useRouter();

const getToken = async () => {
    if (!username.value || !password.value) {
        errorMessage.value = "Заполните все поля";
        return;
    }

    isLoading.value = true;
    errorMessage.value = '';

    try {
        const response = await axios.post(`${import.meta.env.VITE_APP_API_URL}/auth/login`, {
            username: username.value,
            password: password.value
        });
        
        store.setToken(response.data.access_token);
        axios.defaults.headers.common['Authorization'] = `Bearer ${store.token}`;
        
        username.value = '';
        password.value = '';
        router.push({ path: '/protocols' });
    } catch (err) {
        console.error("Ошибка авторизации:", err);
        // Обработка разных типов ошибок
        if (err.response?.status === 401) {
            errorMessage.value = "Неверное имя пользователя или пароль";
        } else {
            errorMessage.value = "Ошибка подключения к серверу";
        }
    } finally {
        isLoading.value = false;
    }
}

onMounted(async () => {
    if (store.token) {
        isLoading.value = true;
        try {
            axios.defaults.headers.common['Authorization'] = `Bearer ${store.token}`;
            await axios.get(`${import.meta.env.VITE_APP_API_URL}/auth/protected`);
            router.push({ path: '/protocols' });
        } catch (err) {
            store.logout();
        } finally {
            isLoading.value = false;
        }
    }
})
</script>

<template>
    <div class="login-wrapper">
        <div class="login-container">
            
            <!-- Хедер с брендингом -->
            <div class="login-header">
                <div class="brand-title">МедиаПоиск</div>
                <h1>Вход в систему</h1>
                <p>Защищенная платформа для транскрибации аудио и векторного поиска по протоколам.</p>
            </div>

            <!-- Карточка с формой -->
            <div class="login-card">
                <form @submit.prevent="getToken" class="login-form">
                    
                    <div class="form-group">
                        <label for="username">Имя пользователя</label>
                        <my-input 
                            id="username"
                            v-model="username" 
                            type="text" 
                            :disabled="isLoading"
                            autocomplete="username"
                            autofocus
                        />
                    </div>

                    <div class="form-group">
                        <label for="password">Пароль</label>
                        <my-input 
                            id="password"
                            v-model="password" 
                            type="password" 
                            :disabled="isLoading"
                            autocomplete="current-password"
                        />
                    </div>

                    <!-- Вывод ошибки -->
                    <div v-if="errorMessage" class="error-alert">
                        <svg class="octicon" viewBox="0 0 16 16" width="16" height="16" fill="currentColor"><path d="M2.343 13.657A8 8 0 1 1 13.657 2.343 8 8 0 0 1 2.343 13.657ZM6.03 4.97a.75.75 0 0 0-1.06 1.06L6.94 8 4.97 10.03a.75.75 0 1 0 1.06 1.06L8 9.06l1.97 1.97a.75.75 0 1 0 1.06-1.06L9.06 8l1.97-1.97a.75.75 0 1 0-1.06-1.06L8 6.94 6.03 4.97Z"></path></svg>
                        {{ errorMessage }}
                    </div>

                    <!-- Кнопка сабмита -->
                    <my-button 
                        type="submit" 
                        class="submit-btn" 
                        variant="primary"
                        :disabled="isLoading"
                    >
                        {{ isLoading ? 'Вход...' : 'Войти' }}
                    </my-button>

                </form>
            </div>
            
            <div class="login-footer">
                Доступ только для авторизованных сотрудников
            </div>

        </div>
    </div>
</template>

<style scoped>
.login-wrapper {
    min-height: calc(100vh - 60px); /* Учитываем высоту верхнего навбара, если он есть */
    display: flex;
    align-items: center;
    justify-content: center;
    background-color: #f6f8fa; 
    padding: 20px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
}

.login-container {
    width: 100%;
    max-width: 360px; /* Немного сузим карточку для большей элегантности */
    display: flex;
    flex-direction: column;
    align-items: center;
    margin-top: -10vh; /* Чуть-чуть приподнимем от визуального центра */
}

/* Брендинг и Заголовки */
.login-header {
    text-align: center;
    margin-bottom: 24px;
    width: 100%;
}

.brand-title {
    font-size: 36px;
    font-weight: 300; /* Очень тонкий, элегантный шрифт */
    color: #24292f;
    letter-spacing: -1px; /* Сжимаем межбуквенное расстояние для строгости */
    margin-bottom: 16px;
}

.login-header h1 {
    font-size: 20px; /* Заголовок "Вход в систему" делаем меньше бренда */
    font-weight: 400;
    color: #24292f;
    margin: 0 0 12px 0;
}

.login-header p {
    font-size: 14px;
    color: #57606a;
    line-height: 1.5;
    margin: 0;
}

/* Карточка */
.login-card {
    background-color: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    padding: 24px;
    width: 100%;
    box-shadow: 0 3px 6px rgba(140, 149, 159, 0.15); 
}

.login-form {
    display: flex;
    flex-direction: column;
    gap: 20px; /* Чуть больше воздуха между инпутами */
}

/* Инпуты */
.form-group {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.form-group label {
    font-size: 14px;
    font-weight: 600;
    color: #24292f;
}

.form-group :deep(input),
.form-group input {
    width: 100%;
    font-family: inherit; /* Убеждаемся, что в инпутах системный шрифт */
}

/* Блок ошибки */
.error-alert {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 12px 16px;
    background-color: #ffebe9;
    border: 1px solid rgba(207, 34, 46, 0.15);
    border-radius: 6px;
    color: #cf222e;
    font-size: 13px;
    font-weight: 500;
    line-height: 1.4;
}

.error-alert svg {
    margin-top: 2px; /* Выравниваем иконку по первой строке текста */
    flex-shrink: 0;
}

/* Кнопка */
.submit-btn {
    width: 100%;
    margin-top: 8px;
    padding: 10px 16px; /* Делаем кнопку чуть толще (кликабельнее) */
    font-size: 14px;
    font-weight: 600;
    background-color: #1f883d; 
    color: white;
    border: 1px solid rgba(27, 31, 36, 0.15);
    border-radius: 6px;
    cursor: pointer;
    transition: background-color 0.2s;
}

.submit-btn:hover:not(:disabled) {
    background-color: #1a7f37;
}

.submit-btn:disabled {
    opacity: 0.7;
    cursor: not-allowed;
}

/* Подвал */
.login-footer {
    margin-top: 32px;
    font-size: 12px;
    color: #6e7781;
    text-align: center;
    border-top: 1px solid #d0d7de;
    padding-top: 16px;
    width: 100%;
}
</style>