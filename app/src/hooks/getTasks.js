import axios from 'axios'

export default async function getTasks(page, amount, store, router) {
    try {
        // Пока просто GET всех задач. Пагинацию реализуем на клиенте (срезаем массив).
        const response = await axios.get(`${import.meta.env.VITE_APP_API_URL}/tasks`);
        return response.data;
    } catch (err) {
        console.log(err);
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return [];
    }
}