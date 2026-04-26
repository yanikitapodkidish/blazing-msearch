import axios from 'axios'

export default async function restartTask(task_id, store, router) {
    try {
        const response = await axios.post(`${import.meta.env.VITE_APP_API_URL}/tasks/${task_id}/restart`);
        return true;
    } catch (err) {
        console.error("Ошибка перезапуска:", err);
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        } else if (err.response?.status === 400) {
            alert(err.response.data.detail || "Невозможно перезапустить: медиафайл удален");
        }
        return false;
    }
}