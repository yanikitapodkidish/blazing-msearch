<script setup>
import axios from 'axios'
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/store' // Pinia

import getTranscription from '@/hooks/getTranscription'
import getFile from '@/hooks/getFile'
import searchTasks from '@/hooks/searchTasks'
import searchTasksByID from '@/hooks/searchTaskByID'
import downloadTranscription from '@/hooks/downloadTranscription'
import TaskCard from '@/components/TaskCard.vue'

const router = useRouter();
const store = useAppStore(); // Pinia store

const hasSearched = ref(false);
const searchQuery = ref('');
const searchResults = ref([]);

const tasks = ref([]);
const tasksPage = ref(1);
const tasksPerPageAmount = 5;

// Прокидываем переменные из стора в шаблон
const showDialogWindowType = computed(() => store.showDialogWindowType);
const dialogComponentsProps = computed(() => store.dialogComponentsProps);

const startSearch = async (value) => {
    if (!value) return;
    hasSearched.value = true;

    // В хуки теперь передаем Pinia store
    searchResults.value = await searchTasks(value, store, router);

    const uniqueTaskIds = [...new Set(searchResults.value.map(result => result.task_id))];
    tasks.value = [];

    for (const task_id of uniqueTaskIds) {
        const task = await searchTasksByID(task_id, store, router);
        tasks.value.push(task);
    }
};

const handleEnter = (event) => {
    startSearch(searchQuery.value);
};

const openTaskCard = (task_id) => {
    store.setDialogComponentsProps({ 'task_id': task_id });
    store.setShowDialogWindowType('task_card');
}

const groupedSearchResults = computed(() => {
    return searchResults.value.reduce((acc, result) => {
        if (!acc[result.task_id]) {
            acc[result.task_id] = [];
        }
        acc[result.task_id].push(result);
        return acc;
    }, {});
});

// ФУНКЦИЯ ФОРМАТИРОВАНИЯ ВРЕМЕНИ ИЗ СЕКУНД В ММ:СС / ЧЧ:ММ:СС
const formatTime = (secondsString) => {
    if (!secondsString) return '00:00';
    const seconds = parseFloat(secondsString);
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);

    const pad = (num) => String(num).padStart(2, '0');

    if (h > 0) {
        return `${pad(h)}:${pad(m)}:${pad(s)}`;
    }
    return `${pad(m)}:${pad(s)}`;
};

onMounted(async () => {
    axios.defaults.headers.common['Authorization'] = `Bearer ${store.token}`;
})
</script>

<template>
    <div class="page-container">
        <!-- Заголовок страницы -->
        <div class="page-header">
            <h1>Поиск по транскриптам</h1>
            <div class="subhead-description">
                Найдите ключевые слова и фразы внутри всех ваших протоколов.
            </div>
        </div>

        <!-- Поисковая строка -->
        <div class="search-section">
            <my-search-input 
                v-model="searchQuery" 
                class="search-input-full" 
                :inputPlaceholder="'Найти...'"
                @search_click="startSearch" 
            ></my-search-input>
        </div>
        
        <!-- Результаты -->
        <div v-if="tasks.length > 0" class="results-container">
            <div class="results-meta">
                Найдено совпадений в {{ tasks.length }} файлах
            </div>

            <!-- Блок для каждого файла (как в GitHub Code Search) -->
            <div class="boxed-group" v-for="task in tasks" :key="task.task_id">
                
                <!-- Хедер карточки: Название файла и кнопка -->
                <div class="boxed-group-header">
                    <div class="header-title">
                        <svg class="octicon-file" viewBox="0 0 16 16" width="16" height="16"><path d="M2 1.75C2 .784 2.784 0 3.75 0h6.586c.464 0 .909.184 1.237.513l2.914 2.914c.329.328.513.773.513 1.237v9.586A1.75 1.75 0 0 1 13.25 16h-9.5A1.75 1.75 0 0 1 2 14.25V1.75Zm1.75-.25a.25.25 0 0 0-.25.25v12.5c0 .138.112.25.25.25h9.5a.25.25 0 0 0 .25-.25V4.664a.25.25 0 0 0-.073-.177l-2.914-2.914a.25.25 0 0 0-.177-.073H3.75Z"></path></svg>
                        
                        <!-- Добавляем бейдж перед ссылкой -->
                        <span :class="['access-badge', `lvl-${task.access_level}`]">
                            Ур. {{ task.access_level }}
                        </span>

                        <a class="task-link" @click.prevent="openTaskCard(task.task_id)">{{ task.name }}</a>
                    </div>
                    <my-button class="btn-sm" @click="openTaskCard(task.task_id)">Открыть</my-button>
                </div>

                <!-- Список совпадений (Chunks) -->
                <div class="code-results">
                    <div class="code-row" v-for="searchResult in groupedSearchResults[task.task_id]" :key="searchResult.id">
                        
                        <!-- Красивый бейдж с отформатированным временем -->
                        <div class="blob-num timestamp-badge">
                            {{ formatTime(searchResult.start_time) }} → {{ formatTime(searchResult.end_time) }}
                        </div>
                        
                        <!-- Чистый текст без мусорных цифр -->
                        <div class="blob-code">
                            {{ searchResult.text }} 
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Empty State -->
        <div v-else-if="hasSearched && tasks.length === 0" class="empty-state">
            <h3>Ничего не найдено</h3>
            <p>Попробуйте изменить поисковый запрос.</p>
        </div>
        <div v-else-if="!hasSearched" class="empty-state">
            <p>Введите запрос для начала поиска</p>
        </div>
    </div>

    <!-- Диалоговое окно (Обновлено) -->
    <my-dialog :showFlag="showDialogWindowType">
        <TaskCard 
            v-if="showDialogWindowType === 'task_card' && tasks.find(t => t.task_id === dialogComponentsProps.task_id)"
            :task="tasks.find(t => t.task_id === dialogComponentsProps.task_id)"
            @task-deleted="startSearch(searchQuery)" 
        />
    </my-dialog>
</template>

<style scoped>
/* Основной контейнер */
.page-container {
    max-width: 960px;
    width: 100%;
    margin: 0 auto;
    padding-top: 80px; 
    padding-bottom: 40px;
    padding-left: 24px;
    padding-right: 24px;
    box-sizing: border-box;
}

.page-header {
    margin-bottom: 24px;
    border-bottom: 1px solid #d0d7de;
    padding-bottom: 16px;
}

.page-header h1 {
    font-size: 24px;
    font-weight: 400; 
    margin: 0 0 8px 0;
    color: #24292f;
}

.subhead-description {
    font-size: 14px;
    color: #57606a;
}

.search-section {
    margin-bottom: 24px;
}

.search-input-full {
    width: 100%;
    max-width: 600px; 
}

.results-meta {
    font-size: 14px;
    font-weight: 600;
    color: #24292f;
    margin-bottom: 16px;
}

.boxed-group {
    border: 1px solid #d0d7de;
    border-radius: 6px;
    margin-bottom: 24px; 
    background-color: #fff;
    overflow: hidden; 
}

.boxed-group-header {
    background-color: #f6f8fa;
    padding: 10px 16px;
    border-bottom: 1px solid #d0d7de;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.header-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    font-weight: 600;
    color: #0969da; 
}

.octicon-file {
    fill: #57606a;
}

.task-link {
    cursor: pointer;
    text-decoration: none;
    color: #0969da;
}
.task-link:hover {
    text-decoration: underline;
}

/* Бейджи уровней доступа */
.access-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
    vertical-align: middle;
    /* Убрали margin-left: 10px; */
}

.lvl-0 { background-color: #f6f8fa; color: #57606a; border: 1px solid rgba(87, 96, 106, 0.3); }
.lvl-1 { background-color: #dafbe1; color: #1a7f37; border: 1px solid rgba(26, 127, 55, 0.3); }
.lvl-2 { background-color: #fff8c5; color: #9a6700; border: 1px solid rgba(154, 103, 0, 0.3); }
.lvl-3 { background-color: #ffebe9; color: #cf222e; border: 1px solid rgba(207, 34, 46, 0.3); }

.code-results {
    padding: 0;
}

.code-row {
    display: flex;
    padding: 12px 16px;
    border-bottom: 1px solid #f0f3f6; 
    font-size: 13px;
    line-height: 1.5;
    color: #24292f;
    font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, Liberation Mono, monospace; 
}

.code-row:last-child {
    border-bottom: none;
}

.code-row:hover {
    background-color: #fff8c5; 
}

/* НОВЫЙ КЛАСС ДЛЯ БЕЙДЖА ВРЕМЕНИ */
.timestamp-badge {
    background-color: #f6f8fa;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 11px;
    height: fit-content;
    white-space: nowrap;
    margin-right: 12px;
    margin-top: 2px;
}

.blob-code {
    word-wrap: break-word;
    white-space: normal;
    flex: 1;
}

.empty-state {
    text-align: center;
    padding: 40px;
    color: #57606a;
}

.btn-sm {
    font-size: 12px;
    padding: 4px 12px;
}
</style>