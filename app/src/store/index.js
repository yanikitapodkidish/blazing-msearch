import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
    state: () => ({
        // Токен — достаем из localStorage при инициализации стора
        token: localStorage.getItem('token') || null,
        
        // Диалоговые окна
        showDialogWindowType: '',
        dialogComponentsProps: {}
    }),
    
    getters: {
        // Удобный геттер: залогинен ли пользователь
        isAuthenticated: (state) => !!state.token
    },

    actions: {
        setToken(value) {
            this.token = value
            // Если value null (логаут) — чистим localStorage
            if (value) {
                localStorage.setItem('token', value)
            } else {
                localStorage.removeItem('token')
            }
        },
        setShowDialogWindowType(value) {
            this.showDialogWindowType = value
        },
        setDialogComponentsProps(value) {
            this.dialogComponentsProps = value
        },
        // Экшн для логаута: сбрасываем все за раз через $reset
        logout() {
            this.setToken(null)
            this.$reset()
        }
    }
})