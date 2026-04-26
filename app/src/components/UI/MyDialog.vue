<template>
  <div class="dialog-overlay" v-if="showFlag.trim() !== ''" @click="closeDialog">
    <div class="dialog-container" @click.stop>
      <slot></slot>
    </div>
  </div>
</template>

<script setup>
import { useAppStore } from '@/store/index.js';

const props = defineProps({
  showFlag: {
    type: String,
    default: '',
  },
});

const store = useAppStore();

const closeDialog = () => {
  store.setShowDialogWindowType('');
};
</script>

<script>
export default {
  name: "my-dialog",
}
</script>

<style scoped>
.dialog-overlay {
  position: fixed;
  top: 0;
  bottom: 0;
  right: 0;
  left: 0;
  background: rgba(27, 31, 36, 0.5);
  backdrop-filter: blur(2px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 9999;
  padding: 16px;
}

.dialog-container {
  max-height: 90vh;
  overflow-y: auto;
  border-radius: 6px;
  box-shadow: 0 8px 24px rgba(140, 149, 159, 0.2);
}
</style>