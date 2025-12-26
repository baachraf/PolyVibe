<template>
  <div v-if="isVisible" class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h4>Save Chat for '{{ sessionName }}'</h4>
        <button @click="$emit('close')" class="close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <p>This will save the entire session (messages, context, settings) as a JSON file in the <strong>Saved_Session_Chat</strong> subfolder of your project root. This file can be loaded back into the application later.</p>

        <label for="filename-input">Filename:</label>
        <input
          id="filename-input"
          v-model="editedFileName"
          ref="inputRef"
          @keyup.enter="handleSave"
          placeholder="Enter a filename"
        />
        <p v-if="!isValidFileName" class="error-text">Filename cannot be empty and must end with .json</p>
      </div>
      <div class="modal-footer">
        <button @click="$emit('close')" class="cancel-btn">Cancel</button>
        <button @click="handleSave" class="apply-btn" :disabled="!isValidFileName">Save Session</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, computed } from 'vue';

const props = defineProps({
  isVisible: { type: Boolean, default: false },
  defaultFileName: { type: String, required: true },
  sessionName: { type: String, default: 'Session' },
});

const emit = defineEmits(['close', 'save']);

const editedFileName = ref(props.defaultFileName);
const inputRef = ref(null);

watch(() => props.isVisible, (newValue) => {
  if (newValue) {
    editedFileName.value = props.defaultFileName;
    nextTick(() => {
      inputRef.value?.focus();
      inputRef.value?.select();
    });
  }
});

const isValidFileName = computed(() => {
    const name = editedFileName.value.trim();
    return name.length > 0 && name.toLowerCase().endsWith('.json');
});

const handleSave = () => {
    if (isValidFileName.value) {
        emit('save', {
            fileName: editedFileName.value.trim(),
        });
    }
}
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
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.close-btn { background: none; border: none; color: #ccc; font-size: 1.5rem; cursor: pointer; }

.modal-body {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
}

.modal-body p { font-size: 0.9em; color: #c5c7c9; margin-top: 0; margin-bottom: 0; }
.modal-body label { font-size: 0.9em; font-weight: bold; }
.modal-body input {
    background-color: #202124;
    border: 1px solid #555;
    color: #eee;
    border-radius: 4px;
    padding: 0.75rem;
    font-size: 1em;
}
.modal-body input:focus {
    outline: none;
    border-color: #6d9ce8;
}

.error-text {
    color: #ff8e8e;
    font-size: 0.8em !important;
    margin: 0;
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