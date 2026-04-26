import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import UIcomponents from '@/components/UI'

const app = createApp(App)
const pinia = createPinia()

// Авторегистрация UI-компонентов (твой паттерн, сохраняем!)
UIcomponents.forEach((component) => {
    app.component(component.name, component)
})

app.use(pinia)
app.use(router)
app.mount('#app')