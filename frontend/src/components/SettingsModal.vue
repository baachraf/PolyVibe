<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h4>File Explorer Settings</h4>
        <button @click="$emit('close')" class="close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <label for="ignore-patterns-textarea">Ignore Patterns (.gitignore syntax)</label>
        <p>
          Define patterns for files and directories to exclude from the file tree.
          Changes will be applied after saving and refreshing the tree.
        </p>
        <textarea
          id="ignore-patterns-textarea"
          v-model="ignorePatterns"
          :disabled="isLoading"
          rows="15"
          placeholder="e.g., node_modules, .git, *.log, build/"
        ></textarea>
        <p v-if="error" class="error-text">{{ error }}</p>
      </div>
      <div class="modal-footer">
        <button @click="$emit('close')" class="cancel-btn">Cancel</button>
        <button @click="handleSave" class="apply-btn" :disabled="isLoading">
          {{ isLoading ? 'Saving...' : 'Save and Apply' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import * as api from '../services/api.js';

const props = defineProps({
  projectRoot: { type: String, required: true },
});

const emit = defineEmits(['close', 'save']);

const ignorePatterns = ref('');
const isLoading = ref(false);
const error = ref('');

onMounted(async () => {
  if (!props.projectRoot) return;
  isLoading.value = true;
  error.value = '';
  try {
    // Assuming an API endpoint exists to get the ignore file content
    const data = await api.getIgnoreFile(props.projectRoot);
    ignorePatterns.value = data.content;
  } catch (err) {
    console.error("Failed to load ignore patterns:", err);
    error.value = `Failed to load ignore patterns: ${err.message}. A default file might be created on save.`;
  } finally {
    isLoading.value = false;
  }
});

const handleSave = async () => {
  if (!props.projectRoot) return;
  isLoading.value = true;
  error.value = '';
  try {
    // Assuming an API endpoint exists to save the ignore file content
    await api.saveIgnoreFile(props.projectRoot, ignorePatterns.value);
    emit('save');
  } catch (err) {
    console.error("Failed to save ignore patterns:", err);
    error.value = `Failed to save ignore patterns: ${err.message}`;
  } finally {
    isLoading.value = false;
  }
};
</script>

<style scoped>
.modal-overlay {
  position: fixed; top: 0; left: 0; width: 100%; height: 100%;
  background-color: rgba(0, 0, 0, 0.7);
  display: flex; justify-content: center; align-items: center;
  z-index: 2000;
}
.modal-content {
  background-color: #2e3136;
  padding: 1.5rem;
  border-radius: 8px;
  border: 1px solid #4a71a3;
  width: 90%;
  max-width: 600px;
  display: flex;
  flex-direction: column;
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #444;
  padding-bottom: 1rem; margin-bottom: 1rem;
}
.modal-header h4 {
  margin: 0;
}
.close-btn { background: none; border: none; color: #ccc; font-size: 1.5rem; cursor: pointer; }

.modal-body {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
}

.modal-body p { font-size: 0.9em; color: #c5c7c9; margin-top: 0; }
.modal-body label { font-size: 0.9em; font-weight: bold; }
.modal-body textarea {
    background-color: #202124;
    border: 1px solid #555;
    color: #eee;
    border-radius: 4px;
    padding: 0.75rem;
    font-size: 0.9em;
    font-family: monospace;
    resize: vertical;
}
.modal-body textarea:focus {
    outline: none;
    border-color: #6d9ce8;
}

.error-text {
    color: #ff8e8e;
    font-size: 0.8em !important;
    margin: 0.5rem 0 0 0;
}

.modal-footer {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid #444;
  display: flex; justify-content: flex-end; gap: 1rem;
}
.modal-footer button { padding: 0.6rem 1.2rem; border-radius: 4px; cursor: pointer; border: none; font-weight: bold; }
.cancel-btn { background-color: #616161; color: white; }
.apply-btn { background-color: #4CAF50; color: white; }
.apply-btn:disabled { background-color: #555; cursor: not-allowed; opacity: 0.6; }
</style>