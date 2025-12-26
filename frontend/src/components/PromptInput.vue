<template>
  <div class="prompt-input-container">
    <!-- Text Input Area -->
    <div class="input-wrapper">
      <textarea
        ref="textareaRef"
        v-model="prompt"
        placeholder="Type your prompt here... (Ctrl+Enter to send)"
        @keydown.enter="handleEnter"
        :disabled="isLoading"
      ></textarea>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, defineProps, defineEmits, defineExpose } from 'vue';

const props = defineProps({
  isLoading: Boolean,
  promptText: { type: String, default: '' },
  contextFilePaths: { type: Array, default: () => [] },
});

const emit = defineEmits(['send-prompt', 'update:promptText']);

const prompt = ref(props.promptText);
const textareaRef = ref(null);

// Sync promptText prop to internal prompt
watch(() => props.promptText, (newVal) => {
  prompt.value = newVal;
});

// Emit update when prompt changes
watch(prompt, (newVal) => {
  emit('update:promptText', newVal);
});

const handleEnter = (e) => {
  if (e.ctrlKey && !e.shiftKey) {
    e.preventDefault();
    emit('send-prompt', prompt.value, props.contextFilePaths);
    prompt.value = '';
  }
};

// Expose methods to parent
const setPrompt = (text) => {
  prompt.value = text;
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.focus();
      textareaRef.value.setSelectionRange(text.length, text.length);
    }
  });
};

const focusTextarea = () => {
  if (textareaRef.value) {
    textareaRef.value.focus();
  }
};

defineExpose({
  setPrompt,
  focusTextarea,
});
</script>

<style scoped>
.prompt-input-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  box-sizing: border-box;
}

.input-wrapper {
  display: flex;
  position: relative;
  border: 1px solid #3c3f41;
  border-radius: 8px;
  background-color: #3c3f41;
  flex-grow: 1;
  min-height: 40px;
}

textarea {
  flex-grow: 1;
  background-color: #3c3f41;
  border: none;
  border-radius: 8px;
  padding: 12px 15px;
  font-size: 1em;
  color: #e0e0e0;
  resize: none;
  min-height: 40px;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  line-height: 1.5;
  outline: none;
  transition: border-color 0.2s;
}

textarea:focus {
  border-color: #4a71a3;
  box-shadow: 0 0 0 2px rgba(74, 113, 163, 0.5);
}

textarea::placeholder {
  color: #a0a0a0;
}

textarea:disabled {
  background-color: #333;
  color: #888;
  cursor: not-allowed;
}
</style>