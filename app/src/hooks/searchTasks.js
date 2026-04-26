import axios from 'axios'

export default async function searchTasks(value, store, router) {
    try {
        // Мы написали @get() для search в Litestar
        const response = await axios.get(`${import.meta.env.VITE_APP_API_URL}/tasks/search?search_str=${encodeURIComponent(value)}`);
        return response.data;
    } catch (error) {
        if (error.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return [];
    }
}