import axios from 'axios'

// Вместо ссылки передаем task_id
export default async function getTranscription(task_id, store, router) {
    try {
        const response = await axios.get(`${import.meta.env.VITE_APP_API_URL}/tasks/${task_id}/transcript`);
        // response.data вернет объект { task_id, full_text, segments: [...] }
        return response.data; 
    } catch (err) {
        console.log(err);
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return null;
    }
}