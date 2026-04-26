<script setup>
import axios from 'axios'
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/store'
import TaskCard from '@/components/TaskCard.vue'
import getTasks from '@/hooks/getTasks'

const router = useRouter();
const store = useAppStore();
const tasks = ref([]);
const tasksPage = ref(1);
const tasksPerPageAmount = 14;

let sseConnection = null; 
let globalEtaTimer = null; 

const startGlobalEtaTimer = () => {
    if (globalEtaTimer) clearInterval(globalEtaTimer);
    
    globalEtaTimer = setInterval(() => {
        tasks.value.forEach(task => {
            if (task.status === 'processing' && task.eta > 0) {
                task.eta -= 1;
            }
        });
    }, 1000);
};

const setupSSE = () => {
    const url = `${import.meta.env.VITE_APP_API_URL}/status/tasks?token=${store.token}`;
    sseConnection = new EventSource(url);

    sseConnection.onmessage = (event) => {
        try {
            const updates = JSON.parse(event.data); 
            
            updates.forEach(update => {
                const taskIndex = tasks.value.findIndex(t => t.task_id === update.task_id);
                
                if (taskIndex !== -1) {
                    if (update.status) {
                        update.status = String(update.status).toLowerCase();
                    }
                    
                    tasks.value[taskIndex] = {
                        ...tasks.value[taskIndex],
                        ...update
                    };
                }
            });
        } catch (e) {
            console.error("Error parsing SSE data:", e, event.data);
        }
    };

    sseConnection.onerror = (err) => {
        console.error("SSE Error:", err);
        sseConnection.close();
        if (store.token) {
            setTimeout(setupSSE, 5000);
        }
    };
};

const formatETA = (seconds) => {
  if (seconds === undefined || seconds === null) return 'вычисляем...';
  if (seconds < 10) return 'меньше 10 сек';
  if (seconds < 60) return `${seconds} сек`;
  
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  
  if (remainingSeconds === 0) return `${minutes} мин`;
  return `${minutes} мин ${remainingSeconds} сек`;
};

const fetchTasks = async () => {
    try {
        tasks.value = await getTasks(tasksPage.value, tasksPerPageAmount, store, router);
    } catch (err) {
        if (err.response?.status === 401) {
            store.logout();
            router.push('/login');
        }
    }
}

const openTaskCard = (task_id) => {
    store.setDialogComponentsProps({ 'task_id': task_id }); 
    store.setShowDialogWindowType('task_card');
}

const handleTaskDeleted = (taskId) => {
    const taskIndex = tasks.value.findIndex(t => t.task_id === taskId);
    if (taskIndex !== -1) {
        tasks.value.splice(taskIndex, 1);
    }
}

const nextPage = async () => {
    tasksPage.value++;
    tasks.value = await getTasks(tasksPage.value, tasksPerPageAmount, store, router);
}

const prevPage = async () => {
    tasksPage.value--;
    tasks.value = await getTasks(tasksPage.value, tasksPerPageAmount, store, router);
}

onMounted(() => {
    axios.defaults.headers.common['Authorization'] = `Bearer ${store.token}`;
    fetchTasks();
    setupSSE();
    startGlobalEtaTimer(); 
})

onUnmounted(() => {
    if (sseConnection) {
        sseConnection.close();
    }
    if (globalEtaTimer) {
        clearInterval(globalEtaTimer); 
    }
})
</script>

<template>
    <div class="page-container">
        <!-- Заголовок -->
        <div class="page-header">
            <h1>Мои файлы</h1>
        </div>

        <!-- Boxed List Container -->
        <div class="boxed-group">
            <div class="boxed-group-header">
                <div class="header-left">
                    <span class="text-bold">{{ tasks.length }} задач</span>
                </div>
            </div>

            <div v-if="tasks.length > 0">
                <div class="boxed-list-item" v-for="task in tasks" :key="task.task_id">
                    <!-- Иконка статуса слева -->
                    <div class="item-status">
                        <svg v-if="task.status === 'completed'" class="octicon color-success" viewBox="0 0 16 16" width="16" height="16"><path d="M13.78 4.22a.75.75 0 0 1 0 1.06l-7.25 7.25a.75.75 0 0 1-1.06 0L2.22 9.28a.751.751 0 0 1 .018-1.042.751.751 0 0 1 1.042-.018L6 10.94l6.72-6.72a.75.75 0 0 1 1.06 0Z"></path></svg>
                        <svg v-else-if="['failed', 'canceled'].includes(task.status)" class="octicon color-danger" viewBox="0 0 16 16" width="16" height="16"><path d="M2.343 13.657A8 8 0 1 1 13.657 2.343 8 8 0 0 1 2.343 13.657ZM6.03 4.97a.75.75 0 0 0-1.06 1.06L6.94 8 4.97 10.03a.75.75 0 1 0 1.06 1.06L8 9.06l1.97 1.97a.75.75 0 1 0 1.06-1.06L9.06 8l1.97-1.97a.75.75 0 1 0-1.06-1.06L8 6.94 6.03 4.97Z"></path></svg>
                        <svg v-else-if="['processing', 'transcribed', 'embedding'].includes(task.status)" class="octicon color-attention spin" viewBox="0 0 16 16" width="16" height="16"><path d="M8 12a4 4 0 1 1 0-8 4 4 0 0 1 0 8Zm0-1.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Zm5.657-8.157a8 8 0 1 1-11.314 0 .75.75 0 1 0 1.06 1.06 6.5 6.5 0 1 0 9.192 0 .75.75 0 1 0 1.062-1.06Z"></path></svg>
                        <svg v-else class="octicon color-neutral" viewBox="0 0 16 16" width="16" height="16"><path d="M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Zm7-3.25v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5a.75.75 0 0 1 1.5 0Z"></path></svg>
                    </div>

                    <!-- Основной контент -->
                    <div class="item-content">
                        <!-- Ссылка теперь сама является флекс-контейнером для идеального выравнивания -->
                        <a href="#" @click.prevent="openTaskCard(task.task_id)" class="item-title">
                            <div v-if="task.access_level > 0" :class="['access-icon', `icon-lvl-${task.access_level}`]">
                                <!-- Единый замочек без скважины/точки -->
                                <svg class="octicon" viewBox="0 0 16 16" width="12" height="12">
                                    <path d="M4 4a4 4 0 0 1 8 0v2h.25c.966 0 1.75.784 1.75 1.75v5.5A1.75 1.75 0 0 1 12.25 15h-8.5A1.75 1.75 0 0 1 2 13.25v-5.5C2 6.784 2.784 6 3.75 6H4V4Zm8.25 3.5h-8.5a.25.25 0 0 0-.25.25v5.5c0 .138.112.25.25.25h8.5a.25.25 0 0 0 .25-.25v-5.5a.25.25 0 0 0-.25-.25ZM5.5 6h5V4a2.5 2.5 0 1 0-5 0v2Z"></path>
                                </svg>
                            </div>
                            <span>{{ task.name || 'Без названия' }}</span>
                        </a>

                        <div class="item-meta">
                            <span v-if="task.status === 'failed'">Ошибка обработки</span>
                            <span v-else-if="task.status === 'canceled'">Отменена</span>
                            <span v-else-if="task.status === 'processing'">
                                Транскрибация аудио...
                                <span v-if="task.progress && task.progress > 0">
                                {{ task.progress }}% 
                                <span class="text-gray-500 text-sm">
                                    (осталось ~{{ formatETA(task.eta) }})
                                </span>
                                </span>
                            </span>
                            <span v-else-if="task.status === 'transcribed'">Обработка текста...</span>
                            <span v-else-if="task.status === 'embedding'">Векторизация...</span>
                            <span v-else-if="task.status === 'queued'">В очереди</span>
                            <span v-else-if="task.status === 'created'">Загрузка...</span>
                            <span v-else>Добавлено недавно</span>
                        </div>
                    </div>

                    <!-- Кнопка действия -->
                    <div class="item-actions">
                        <my-button class="btn-sm" @click="openTaskCard(task.task_id)">Открыть</my-button>
                    </div>
                </div>
            </div>
            
            <div v-else class="empty-state">
                <p>Список задач пуст.</p>
            </div>
        </div>

        <!-- Pagination -->
        <div class="pagination-container">
            <my-button :disabled="tasksPage <= 1" @click="prevPage" class="btn-sm">Назад</my-button>
            <span class="pagination-info">Страница {{ tasksPage }}</span>
            <my-button :disabled="tasks.length < tasksPerPageAmount" @click="nextPage" class="btn-sm">Вперед</my-button>
        </div>
    </div>

    <my-dialog :showFlag="store.showDialogWindowType">
        <TaskCard
            v-if="store.showDialogWindowType === 'task_card' && tasks.find(t => t.task_id === store.dialogComponentsProps.task_id)"
            :task="tasks.find(t => t.task_id === store.dialogComponentsProps.task_id)"
            @task-deleted="handleTaskDeleted"
        />
    </my-dialog>
</template>

<style scoped>
.page-container {
    max-width: 960px;
    min-width: 500px;
    width: 100%;
    margin: 0 auto;
    padding-top: 100px;
    padding-bottom: 40px;
    padding-left: 24px;
    padding-right: 24px;
}

.page-header {
    margin-bottom: 16px;
}
.page-header h1 {
    font-size: 24px;
    font-weight: 400;
}

.boxed-group {
    border: 1px solid #d0d7de;
    border-radius: 6px;
    background-color: #fff;
}

.boxed-group-header {
    background-color: #f6f8fa;
    padding: 16px;
    border-bottom: 1px solid #d0d7de;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-size: 14px;
    font-weight: 600;
}

/* Изменено на align-items: center для центрирования всей строки */
.boxed-list-item {
    display: flex;
    padding: 16px;
    border-bottom: 1px solid #d0d7de;
    align-items: center; 
}

.boxed-list-item:last-child {
    border-bottom: none;
    border-bottom-left-radius: 6px;
    border-bottom-right-radius: 6px;
}

.boxed-list-item:hover {
    background-color: #f6f8fa;
}

/* Убран padding-top */
.item-status {
    margin-right: 16px;
    display: flex;
    align-items: center;
}

.octicon {
    fill: currentColor;
}
.color-success { color: #1a7f37; }
.color-danger { color: #cf222e; }
.color-attention { color: #9a6700; }
.color-neutral { color: #6e7781; }

.spin {
    animation: spin 2s linear infinite;
}
@keyframes spin { 100% { transform: rotate(360deg); } }

.item-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.item-title {
    display: inline-flex;
    align-items: center; 
    gap: 8px;
    font-size: 16px;
    font-weight: 600;
    color: #24292f;
    text-decoration: none;
    margin-bottom: 4px;
    line-height: 1.2;
}
.item-title:hover {
    color: #0969da;
    text-decoration: none;
}

/* Стили замочка */
.access-icon {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 40%;
    flex-shrink: 0;
}

.access-icon .octicon {
    fill: currentColor;
}

.icon-lvl-0 { background-color: #f6f8fa; color: #57606a; } /* Серый (Общий доступ) */
.icon-lvl-1 { background-color: #dafbe1; color: #1a7f37; } /* Зеленый (ДСП) */
.icon-lvl-2 { background-color: #fff8c5; color: #9a6700; } /* Оранжевый (Секретно) */
.icon-lvl-3 { background-color: #ffebe9; color: #cf222e; } /* Красный (Сов. секретно) */

.item-meta {
    font-size: 12px;
    color: #57606a;
    line-height: 1.2;
}

.item-actions {
    margin-left: 16px;
}

.empty-state {
    padding: 32px;
    text-align: center;
    color: #57606a;
}

.pagination-container {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 16px;
    margin-top: 20px;
}

.pagination-info {
    font-size: 14px;
    color: #57606a;
}
</style>
