<template>
  <div class="modal-overlay" @click.self="status !== 'loading' && close()">
    <div class="modal-content">
      <div class="modal-header">
        <h3>{{ title }}</h3>
        <button v-if="status !== 'loading'" @click="close" class="close-btn">&times;</button>
      </div>

      <div class="modal-body" :class="{ 'centered-body': status === 'loading' }">
        <template v-if="status === 'loading'">
          <div class="spinner"></div>
          <span>Processing...</span>
        </template>
        <p v-else-if="status === 'confirm'" v-html="message"></p>
        <!-- START: Enhanced Result State -->
        <div v-else-if="status === 'result'" class="result-container">
          <span v-if="!isError" class="result-icon success">✅</span>
          <span v-else class="result-icon error">❌</span>
          <p :class="{ 'error-message': isError, 'success-message': !isError }" v-html="resultMessage"></p>
        </div>
        <!-- END: Enhanced Result State -->
      </div>

      <div class="modal-footer" v-if="status !== 'loading'">
        <template v-if="status === 'confirm'">
          <button @click="close" class="btn cancel-btn">Cancel</button>
          <button @click="$emit('confirm')" class="btn confirm-btn">Confirm</button>
        </template>
        <button v-else-if="status === 'result'" @click="close" class="btn confirm-btn">OK</button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  message: { type: String, required: true },
  status: { type: String, default: 'confirm' }, // 'confirm', 'loading', 'result'
  resultMessage: { type: String, default: '' },
  isError: { type: Boolean, default: false },
});

const emit = defineEmits(['confirm', 'close']);
const close = () => emit('close');
</script>

<style scoped>
.modal-overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0, 0, 0, 0.75); display: flex; justify-content: center; align-items: center; z-index: 4000; }
.modal-content { background-color: #2e3136; padding: 1.5rem; border-radius: 8px; border: 1px solid #4a71a3; width: 90%; max-width: 500px; display: flex; flex-direction: column; box-shadow: 0 5px 15px rgba(0,0,0,0.5); }
.modal-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #444; padding-bottom: 1rem; margin-bottom: 1rem; }
.modal-header h3 { margin: 0; color: #e8eaed; }
.close-btn { background: none; border: none; color: #ccc; font-size: 1.8rem; cursor: pointer; line-height: 1; padding: 0 0.25rem; }
.modal-body { font-size: 0.9em; color: #c5c7c9; line-height: 1.5; max-height: 60vh; overflow-y: auto; }
.centered-body { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1rem; min-height: 120px; }
.modal-footer { margin-top: 1.5rem; display: flex; justify-content: flex-end; gap: 0.75rem; }

.btn { border: none; padding: 0.6rem 1.2rem; border-radius: 5px; cursor: pointer; font-weight: 500; transition: background-color 0.2s, transform 0.1s; }
.btn:hover { transform: translateY(-1px); }
.cancel-btn { background-color: #6c757d; color: white; }
.cancel-btn:hover { background-color: #5a6268; }
.confirm-btn { background-color: #007bff; color: white; }
.confirm-btn:hover { background-color: #0069d9; }

/* Styles for result message with icon */
.result-container { display: flex; align-items: center; gap: 1rem; }
.result-icon { font-size: 1.5rem; }
.result-container p { margin: 0; }
.error-message { color: #e57373; font-weight: 500; }
.success-message { color: #a5d6a7; font-weight: 500; }

@keyframes spin { to { transform: rotate(360deg); } }
.spinner { width: 32px; height: 32px; border: 4px solid #5c6370; border-top-color: #9da5b4; border-radius: 50%; animation: spin 0.8s linear infinite; }
</style>