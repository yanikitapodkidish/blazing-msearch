<script setup>
import { ref, onMounted, computed, watch } from 'vue' 
import { useAppStore } from '@/store'
import { useRouter } from 'vue-router'

import getTranscription from '@/hooks/getTranscription'
import downloadTranscription from '@/hooks/downloadTranscription'
import deleteTask from '@/hooks/deleteTask'
import restartTask from '@/hooks/restartTask'
import cancelTask from '@/hooks/cancelTask'

const store = useAppStore();
const router = useRouter();

const props = defineProps({
    task: { type: Object, required: true },
});

const transcriptionText = ref('');
const transcriptionSegments = ref([]);
const showTimestamps = ref(false);

const dateConverter = (date_string) => {
    if (!date_string) return '—';
    const convertedDate = new Date(Date.parse(date_string));
    const pad = (n) => (n < 10 ? '0' + n : n);
    return `${pad(convertedDate.getDate())}.${pad(convertedDate.getMonth() + 1)}.${convertedDate.getFullYear()} ` +
           `${pad(convertedDate.getHours())}:${pad(convertedDate.getMinutes())}`;
}

// Загружаем транскрипцию (отдельный тяжелый запрос, оставляем как есть)
const loadTranscription = async () => {
    if (props.task.status === 'completed' && !transcriptionText.value) {
        try {
            const result = await getTranscription(props.task.task_id, store, router);
            transcriptionText.value = result.full_text;
            transcriptionSegments.value = result.segments;
        } catch (e) {
            console.error("Ошибка загрузки транскрипции", e);
        }
    }
}

// Функция для превращения секунд (5.34) в "00:05" или "01:05:34"
const formatTime = (seconds) => {
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);

    const pad = (num) => String(num).padStart(2, '0');

    if (h > 0) {
        return `${pad(h)}:${pad(m)}:${pad(s)}`;
    }
    return `${pad(m)}:${pad(s)}`;
};

const transcriptionDisplay = computed(() => {
    if (!showTimestamps.value) {
        return transcriptionText.value;
    }
    return transcriptionSegments.value
        .map(s => `[${formatTime(s.start)} → ${formatTime(s.end)}]\n${s.text}`)
        .join('\n\n');
});

const statusConfig = computed(() => {
    switch (props.task.status) {
        case 'completed': return { text: 'Выполнена', class: 'status-success' };
        case 'processing': return { text: 'Транскрибация', class: 'status-processing' };
        case 'transcribed': return { text: 'Сохранение', class: 'status-processing' };
        case 'embedding': return { text: 'Векторизация', class: 'status-processing' };
        case 'failed': return { text: 'Ошибка', class: 'status-failed' };
        case 'canceled': return { text: 'Отменена', class: 'status-failed' };
        case 'queued': return { text: 'В очереди', class: 'status-created' };
        case 'created': return { text: 'Создана', class: 'status-created' };
        default: return { text: 'Неизвестно', class: 'status-default' };
    }
});

const handleCancelTask = async () => {
    const isConfirmed = window.confirm("Вы уверены, что хотите отменить эту задачу?");
    if (!isConfirmed) return;
    try {
        await cancelTask(props.task.task_id, store, router);
        // Мы больше не меняем статус локально руками, 
        // потому что он мгновенно прилетит через SSE в ProtocolsView 
        // и спустится сюда через props!
    } catch (e) {
        console.error("Ошибка при отмене:", e);
        alert("Не удалось отменить задачу.");
    }
}

const handleRestartTask = async () => {
    try {
        await restartTask(props.task.task_id, store, router);
        // То же самое, SSE всё сделает за нас
    } catch (e) {
        // Ошибка обработается в хуке
    }
}

const emit = defineEmits(['task-deleted']);

const handleDeleteTask = async () => {
    const isConfirmed = window.confirm("Вы действительно хотите удалить этот транскрипт? Это действие необратимо.");
    if (!isConfirmed) return;
    try {
        const result = await deleteTask(props.task.task_id, store, router);
        if (result) {
            store.showDialogWindowType = ''; 
            emit('task-deleted', props.task.task_id);
        }
    } catch (e) {
        console.error("Ошибка при удалении:", e);
        alert("Не удалось удалить задачу.");
    }
}

const closeDialog = () => {
    store.showDialogWindowType = '';
}

// Если статус сменился на completed прямо пока открыта карточка — подгружаем текст!
watch(() => props.task.status, (newStatus) => {
    if (newStatus === 'completed') {
        loadTranscription();
    }
});

onMounted(() => {
    loadTranscription();
})
</script>

<template>
    <div class="card-container">
        <!-- Header: Заголовок и Статус -->
        <header class="card-header">
            <div class="header-main">
                <!-- Бейдж перед H2 -->
                <span :class="['access-badge', `lvl-${task.access_level}`]" style="font-size: 13px; padding: 4px 10px;">
                    Ур. {{ task.access_level }}
                </span>
                <h2 class="task-title">{{ task.name || 'Без названия' }}</h2>
                <span :class="['status-badge', statusConfig.class]">
                    {{ statusConfig.text }}
                </span>
            </div>
            <div class="header-actions">
                <!-- Кнопка "Перезапустить" -->
                <my-button 
                    v-if="['failed', 'canceled'].includes(task.status) && task.is_media_saved" 
                    class="btn-sm btn-outline" 
                    @click="handleRestartTask"
                >
                    Перезапустить
                </my-button>

                <!-- Кнопка Отмены -->
                <my-button
                    v-if="['created', 'queued', 'processing', 'transcribed', 'embedding'].includes(task.status)"
                    class="btn-sm btn-outline"
                    style="color: #9a6700; border-color: rgba(154, 103, 0, 0.5);"
                    @click="handleCancelTask"
                >
                    Отменить
                </my-button>

                <!-- Кнопка "Удалить задачу" -->
                <button 
                    class="link-danger" 
                    @click="handleDeleteTask"
                >
                    Удалить задачу
                </button>
            </div>
        </header>

        <!-- Body: Мета-данные -->
        <div class="card-body">
            <div class="meta-grid">
                <div class="meta-item">
                    <span class="meta-label">Описание</span>
                    <span class="meta-value description">
                        {{ task.description && task.description !== 'empty' ? task.description : 'Описание отсутствует' }}
                    </span>
                </div>
                
                <div class="meta-item">
                    <span class="meta-label">Медиафайл</span>
                    <span class="meta-value">
                        <span v-if="task.is_save_media" style="color: #1a7f37;">Сохранен на диске</span>
                        <span v-else style="color: #6e7781;">Удаляется после обработки</span>
                    </span>
                </div>

                <div class="meta-item">
                    <span class="meta-label">Прогресс БД</span>
                    <span class="meta-value" style="font-size: 13px;">
                        Текст: <span :style="{ color: task.is_transcribed ? '#1a7f37' : '#6e7781' }">
                            {{ task.is_transcribed ? 'Готово' : 'Ожидание' }}
                        </span> <br/>
                        Вектора: <span :style="{ color: task.is_embedded ? '#1a7f37' : '#6e7781' }">
                            {{ task.is_embedded ? 'Готово' : 'Ожидание' }}
                        </span>
                    </span>
                </div>

                <div class="meta-item">
                    <span class="meta-label">Даты</span>
                    <span class="meta-value" style="font-size: 13px; color: #57606a;">
                        Создано: {{ dateConverter(task.created_at) }}<br/>
                        Изменено: {{ dateConverter(task.updated_at) }}
                    </span>
                </div>
            </div>

            <!-- Transcription Area -->
            <div v-if="transcriptionText" class="transcription-section">
                <div class="transcription-header">
                    <h3>Результат транскрибации</h3>
                    <div class="transcription-controls">
                        <label class="timestamp-toggle">
                            <input type="checkbox" v-model="showTimestamps" />
                            С метками времени
                        </label>
                        <my-button 
                            class="btn-sm"
                            variant="primary"
                            @click="downloadTranscription(transcriptionDisplay)"
                        >
                            Скачать .txt
                        </my-button>
                    </div>
                </div>
                
                <div class="transcription-viewer">
                    <card-text-area 
                        disabled 
                        v-model="transcriptionDisplay"
                        class="transcription-input"
                    />
                </div>
            </div>
        </div>

        <!-- Footer: Закрытие -->
        <footer class="card-footer">
            <my-button 
                variant="default"
                @click="closeDialog"
            >
                Закрыть
            </my-button>
        </footer>
    </div>
</template>

<style scoped>
/* Reset & Base */
* {
    box-sizing: border-box;
}

.card-container {
    background: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    box-shadow: 0 3px 6px rgba(140, 149, 159, 0.15);
    
    /* ИЗМЕНЕНИЯ ТУТ */
    width: 100%;           /* Пытаемся занять все место */
    max-width: 900px;      /* Но не шире 900px */
    min-width: 600px;      /* И не уже 600px (это предотвратит сплющивание) */
    
    margin: 0 auto;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    color: #24292f;
    
    /* На всякий случай, если он внутри flex */
    flex-shrink: 0; 
}

/* Header */
.card-header {
    background-color: #f6f8fa;
    border-bottom: 1px solid #d0d7de;
    padding: 16px;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

.header-main {
    display: flex;
    align-items: center;
    gap: 12px;
}

.task-title {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
}

.header-actions {
    display: flex;
    align-items: center;
    gap: 16px;
}

/* Status Badges (GitHub style) */
.status-badge {
    display: inline-block;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 500;
    line-height: 18px;
    border-radius: 2em;
    border: 1px solid transparent;
}

.status-success {
    color: #1a7f37;
    background-color: #dafbe1;
    border-color: rgba(26, 127, 55, 0.15);
}

.status-processing {
    color: #9a6700;
    background-color: #fff8c5;
    border-color: rgba(154, 103, 0, 0.15);
}

.status-failed {
    color: #cf222e;
    background-color: #ffebe9;
    border-color: rgba(207, 34, 46, 0.15);
}

.status-created {
    color: #0969da;
    background-color: #ddf4ff;
    border-color: rgba(9, 105, 218, 0.15);
}

/* Body & Meta Grid */
.card-body {
    padding: 16px;
}

/* Бейджи уровней доступа */
.access-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
}

.lvl-0 { background-color: #f6f8fa; color: #57606a; border: 1px solid rgba(87, 96, 106, 0.3); }
.lvl-1 { background-color: #dafbe1; color: #1a7f37; border: 1px solid rgba(26, 127, 55, 0.3); }
.lvl-2 { background-color: #fff8c5; color: #9a6700; border: 1px solid rgba(154, 103, 0, 0.3); }
.lvl-3 { background-color: #ffebe9; color: #cf222e; border: 1px solid rgba(207, 34, 46, 0.3); }

.meta-grid {
    display: grid;
    grid-template-columns: 1fr 1fr; /* Две колонки */
    gap: 16px;
    margin-bottom: 24px;
}

.meta-item {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.meta-item.full-width {
    grid-column: 1 / -1;
}

.meta-label {
    font-size: 12px;
    font-weight: 600;
    color: #57606a;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.meta-value {
    font-size: 14px;
    line-height: 1.5;
}

.description {
    color: #24292f;
}

.file-link {
    color: #0969da;
    text-decoration: none;
    word-break: break-all;
}

.file-link:hover {
    text-decoration: underline;
}

/* Transcription Section */
.transcription-section {
    margin-top: 24px;
    border-top: 1px solid #d0d7de;
    padding-top: 16px;
}

.transcription-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}

.transcription-header h3 {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
}

.transcription-viewer {
    /* Стилизация контейнера вокруг text-area */
    border: 1px solid #d0d7de;
    border-radius: 6px;
    overflow: hidden;
}

.transcription-controls {
    display: flex;
    align-items: center;
    gap: 16px;
}

.timestamp-toggle {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    color: #57606a;
    cursor: pointer;
    user-select: none;
}

.timestamp-toggle input[type="checkbox"] {
    cursor: pointer;
    accent-color: #24292f;
}

/* Глубокий селектор, если my-text-area рендерит внутри себя textarea */
.transcription-input :deep(textarea), 
.transcription-input {
    width: 100%;
    min-height: 300px;
    border: none !important; /* Убираем бордер у самого инпута, т.к. он есть у контейнера */
    background-color: #f6f8fa;
    padding: 12px;
    font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, Liberation Mono, monospace;
    font-size: 13px;
    line-height: 1.45;
    resize: vertical;
    outline: none;
    color: #24292f;
}

/* Footer */
.card-footer {
    padding: 16px;
    background-color: #f6f8fa;
    border-top: 1px solid #d0d7de;
    display: flex;
    justify-content: flex-end;
    border-bottom-left-radius: 6px;
    border-bottom-right-radius: 6px;
}

/* Utilities for Buttons */
.link-danger {
    background: none;
    border: none;
    color: #cf222e;
    cursor: pointer;
    font-size: 14px;
    padding: 0;
}
.link-danger:hover {
    text-decoration: underline;
}

/* Если нужно немного подправить стили твоих компонентов через классы */
.btn-sm {
    font-size: 12px;
    padding: 4px 12px;
}
</style>
