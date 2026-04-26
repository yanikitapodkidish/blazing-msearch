<script setup>
import axios from 'axios'
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/store' // Pinia
import uploadTaskByFile from '@/hooks/uploadTaskByFile' // Хук для загрузки файла

const store = useAppStore();
const router = useRouter();

const fileName = ref('');
const fileDescription = ref('');
const selectedFile = ref(null); // Здесь будем хранить объект File
const isSaveMedia = ref(false);
const accessLevel = ref(0);

const msgFlag = ref('');
const errorMessage = ref('');

// Обработчик выбора файла
const handleFileChange = (event) => {
    const files = event.target.files;
    if (files && files.length > 0) {
        selectedFile.value = files[0];
        
        // Автоматически подставляем имя файла в поле "Название", если оно пустое
        if (!fileName.value) {
            // Убираем расширение (например, .mp3) из названия
            fileName.value = files[0].name.replace(/\.[^/.]+$/, "");
        }
    } else {
        selectedFile.value = null;
    }
}

const sendTask = async () => {
    if (!selectedFile.value) {
        msgFlag.value = 'error';
        errorMessage.value = 'Пожалуйста, выберите файл для загрузки.';
        setTimeout(() => { msgFlag.value = '' }, 3000);
        return;
    }

    try {
        if (fileDescription.value === '') fileDescription.value = 'empty';
        msgFlag.value = 'await';
        
        // Передаем объект File напрямую в хук
        await uploadTaskByFile(
            fileName.value, 
            fileDescription.value, 
            selectedFile.value,
            isSaveMedia.value,
            accessLevel.value,
            store, 
            router
        );
        
        msgFlag.value = 'success';
    } catch (err) {
        msgFlag.value = 'error';
        errorMessage.value = err.response?.data?.detail || err.message || 'Произошла неизвестная ошибка';
        
        if (err.response?.status === 401) {
            store.logout();
            router.push('/login');
        }
    } finally {
        if (msgFlag.value === 'success') {
            // Очищаем форму
            fileName.value = '';
            fileDescription.value = '';
            selectedFile.value = null;
            // Сбрасываем input file
            const fileInput = document.getElementById('file');
            if (fileInput) fileInput.value = '';
            
            setTimeout(() => { msgFlag.value = '' }, 3000);
        }
    }
}

onMounted(() => {
    axios.defaults.headers.common['Authorization'] = `Bearer ${store.token}`;
})
</script>

<template>
    <div class="page-container">
        <!-- Заголовок -->
        <div class="page-header">
            <h1>Новая задача</h1>
            <p class="subhead-description">Загрузите медиафайл для начала транскрибации.</p>
        </div>

        <div class="form-layout">
            <!-- Название -->
            <div class="form-group">
                <label class="label">Название</label>
                <my-input 
                    v-model="fileName" 
                    type="text" 
                    placeholder="Название задачи"
                ></my-input>
                <span class="note">Необязательно. Если пусто, используем имя файла.</span>
            </div>

            <!-- Описание -->
            <div class="form-group">
                <label class="label">Описание</label>
                <my-text-area 
                    v-model="fileDescription" 
                    placeholder="Добавьте описание..."
                ></my-text-area>
            </div>

            <!-- Загрузка файла (Без табов) -->
            <div class="form-group file-upload-group">
                <label class="label">Файл протокола</label>
                <!-- Обрати внимание: убрали v-model, добавили @change -->
                <input 
                    id="file" 
                    type="file" 
                    class="file-input"
                    accept=".mp3,.wav,.mp4"
                    @change="handleFileChange"
                />
            </div>

            <!-- Уровень доступа -->
            <div class="form-group">
                <label class="label">Уровень конфиденциальности</label>
                <select v-model="accessLevel" class="file-input" style="appearance: auto;">
                    <option :value="0">Общедоступно (Уровень 0)</option>
                    <option :value="1">Для внутреннего пользования (Уровень 1)</option>
                    <option :value="2">Конфиденциально (Уровень 2)</option>
                    <option :value="3">Строго секретно (Уровень 3)</option>
                </select>
                <span class="note">Выберите минимальный требуемый уровень доступа для просмотра и поиска по этому файлу.</span>
            </div>

            <div class="form-group">
                <label class="checkbox-label">
                    <input type="checkbox" v-model="isSaveMedia" />
                    Сохранить медиафайл после обработки
                </label>
                <span class="note">Если отключено, файл будет удалён после транскрибации.</span>
            </div>

            <!-- Блок помощи (INFO ALERT) -->
            <div class="info-block">
                <svg class="info-icon" viewBox="0 0 16 16" width="16" height="16"><path fill="#0969da" d="M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8zm6.5-.25A.75.75 0 017.25 7h1a.75.75 0 01.75.75v2.75h.25a.75.75 0 010 1.5h-2a.75.75 0 010-1.5h.25v-2h-.25a.75.75 0 01-.75-.75zM8 6a1 1 0 100-2 1 1 0 000 2z"></path></svg>
                <div class="info-text">
                    Поддерживаются форматы <strong>MP3, WAV, MP4</strong>. 
                    Максимальный размер файла — <strong>500 МБ</strong>.
                </div>
            </div>

            <div class="form-actions">
                <my-button 
                    variant="primary" 
                    @click="sendTask"
                    :disabled="msgFlag === 'await' || !selectedFile"
                >
                    {{ msgFlag === 'await' ? 'Загрузка...' : 'Создать задачу' }}
                </my-button>
            </div>

            <!-- Алерты ошибок/успеха -->
            <div v-if="msgFlag === 'error'" class="flash flash-error mt-3">
                {{ errorMessage }}
            </div>
            <div v-if="msgFlag === 'success'" class="flash flash-success mt-3">
                Задача успешно создана!
            </div>
        </div>
    </div>
</template>

<style scoped>
.page-container {
    /* Логика центрирования */
    width: 100%;             /* Занимаем доступную ширину */
    max-width: 960px;        /* Но не шире стандарта GitHub */
    min-width: 500px;        /* Как ты просил: минимум 800px */
    
    margin: 0 auto;          /* Центрирование по горизонтали */
    
    /* Отступы */
    padding-top: 100px;      /* Место под навбар */
    padding-bottom: 40px;
    padding-left: 24px;
    padding-right: 24px;
    
    box-sizing: border-box;  /* Чтобы паддинги не ломали ширину */
    
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    color: #24292f;
}

.page-header {
    border-bottom: 1px solid #d0d7de;
    margin-bottom: 24px;
    padding-bottom: 8px;
}

.page-header h1 {
    font-size: 24px;
    font-weight: 400;
    margin: 0 0 8px;
}

.subhead-description {
    font-size: 14px;
    color: #57606a;
    margin: 0;
}

.form-layout {
    display: flex;
    flex-direction: column;
}

.form-group {
    margin-bottom: 16px;
}

.label {
    display: block;
    font-weight: 600;
    font-size: 14px;
    margin-bottom: 6px;
}

.note {
    display: block;
    margin-top: 4px;
    font-size: 12px;
    color: #57606a;
}

.file-input {
    display: block;
    width: 100%;
    padding: 8px;
    font-size: 14px;
    color: #24292f;
    background-color: #f6f8fa;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    cursor: pointer;
}
.file-input::file-selector-button {
    padding: 4px 12px;
    margin-right: 12px;
    background-color: #fff;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: 0.2s;
}
.file-input::file-selector-button:hover {
    background-color: #f3f4f6;
}

.checkbox-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
}

.checkbox-label input[type="checkbox"] {
    cursor: pointer;
    accent-color: #24292f;
    width: 16px;
    height: 16px;
}

/* Tabs */
/*.tabnav {
    margin-bottom: 16px;
    border-bottom: 1px solid #d0d7de;
}

.tabnav-tabs {
    display: flex;
    margin-bottom: -1px;
}

.tabnav-tab {
    display: block;
    padding: 8px 16px;
    font-size: 14px;
    line-height: 20px;
    color: #24292f;
    text-decoration: none;
    background-color: transparent;
    border: 1px solid transparent;
    border-bottom: none;
    cursor: pointer;
}

.tabnav-tab.selected {
    background-color: #fff;
    border-color: #d0d7de;
    border-radius: 6px 6px 0 0;
    font-weight: 600;
}*/

/* Info Block Style */
.info-block {
    display: flex;
    align-items: flex-start;
    padding: 12px;
    background-color: #ddf4ff; /* Light Blue BG */
    border: 1px solid rgba(9, 105, 218, 0.2);
    border-radius: 6px;
    margin-bottom: 24px;
    margin-top: 8px;
}

.info-icon {
    flex-shrink: 0;
    margin-right: 8px;
    margin-top: 2px;
}

.info-text {
    font-size: 13px;
    color: #24292f;
    line-height: 1.5;
}

.form-actions {
    border-top: 1px solid #d0d7de;
    padding-top: 24px;
}

.mt-3 { margin-top: 16px; }

.flash {
    padding: 16px;
    border: 1px solid;
    border-radius: 6px;
    font-size: 14px;
}
.flash-error { background: #ffebe9; border-color: rgba(207,34,46,0.15); color: #cf222e; }
.flash-success { background: #dafbe1; border-color: rgba(26,127,55,0.15); color: #1a7f37; }
</style>
