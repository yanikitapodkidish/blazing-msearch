import axios from 'axios'

export default async function searchTaskByID(task_id, store, router) {
    try {
        const response = await axios.get(`${import.meta.env.VITE_APP_API_URL}/tasks/${task_id}`);
        return response.data;
    } catch (error) {
        if (error.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return null;
    }
}