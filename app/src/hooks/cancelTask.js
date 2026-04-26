import axios from 'axios'

export default async function cancelTask(task_id, store, router) {
    try {
        const response = await axios.post(
            `${import.meta.env.VITE_APP_API_URL}/tasks/${task_id}/cancel`
        );
        return true;
    } catch (err) {
        console.log(err);
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        return false;
    }
}