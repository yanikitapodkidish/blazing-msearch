import axios from 'axios'

export default async function uploadTaskByFile(fileName, fileDescription, fileObj, isSaveMedia, accessLevel, store, router) {
    try {
        const formData = new FormData();
        
        formData.append("data", fileObj); 
        if (fileName) formData.append("name", fileName);
        if (fileDescription && fileDescription !== 'empty') formData.append("description", fileDescription);
        formData.append("access_level", accessLevel);
        
        // Флаг сохранения медиа (отправляем строку 'true' или 'false')
        formData.append("is_save_media", isSaveMedia ? 'true' : 'false');

        const response = await axios.post(`${import.meta.env.VITE_APP_API_URL}/tasks/file`, formData, {
            headers: {
                'Content-Type': 'multipart/form-data'
            }
        });
        return response;
    } catch (err) {
        if (err.response?.status === 401) {
            store.logout();
            router.push({ path: '/login' });
        }
        throw err;
    }
}