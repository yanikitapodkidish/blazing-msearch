import axios from 'axios'

export default async function deleteTask(task_id, store, router) {
    try {
        await axios.delete(`${import.meta.env.VITE_APP_API_URL}/tasks/${task_id}`);
        return true; // ← Явно возвращаем true при успехе
    } catch (err) {
        console.log(err);
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return false;
    }
}