<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content session-settings-modal">
      <div class="modal-header">
        <h4>Session Settings: {{ session?.name }}</h4>
        <button @click="$emit('close')" class="close-btn">&times;</button>
      </div>
      <div class="modal-body">
        <!-- File Tree Ignore Patterns -->
        <div class="settings-section">
          <h5>File Tree Ignore Patterns</h5>
          <p class="settings-description">
            Files/folders matching these patterns will be hidden from the file tree.
            Uses .gitignore syntax (e.g., <code>*.log</code>, <code>node_modules/</code>)
          </p>
          <textarea
            v-model="localIgnorePatterns"
            rows="8"
            placeholder="# Hide from file tree&#10;.git&#10;node_modules&#10;dist&#10;build&#10;*.log"
          ></textarea>
        </div>

        <!-- Embedding Ignore Patterns -->
        <div class="settings-section">
          <h5>Embedding/Indexing Ignore Patterns</h5>
          <p class="settings-description">
            Files/folders matching these patterns will be <strong>excluded from codebase indexing</strong>.
            These are in addition to the file tree ignore patterns above.
            Use this to exclude large scripts, generated files, or folders you don't want to search.
          </p>
          <textarea
            v-model="localEmbeddingIgnorePatterns"
            rows="8"
            placeholder="# Exclude from indexing&#10;scripts/large-data-file.js&#10;generated/**&#10;*.min.js&#10;docs/**"
          ></textarea>
        </div>

        <p v-if="error" class="error-text">{{ error }}</p>
      </div>
      <div class="modal-footer">
        <button @click="$emit('close')" class="cancel-btn">Cancel</button>
        <button @click="handleSave" class="apply-btn">
          Save Settings
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';

const props = defineProps({
  session: {
    type: Object,
    required: true
  }
});

const emit = defineEmits(['close', 'save']);

const localIgnorePatterns = ref('');
const localEmbeddingIgnorePatterns = ref('');
const error = ref('');

onMounted(() => {
  // Load current session patterns
  if (props.session) {
    localIgnorePatterns.value = Array.isArray(props.session.ignorePatterns) 
      ? props.session.ignorePatterns.join('\n')
      : '';
    
    localEmbeddingIgnorePatterns.value = Array.isArray(props.session.embeddingIgnorePatterns)
      ? props.session.embeddingIgnorePatterns.join('\n')
      : '';
  }
});

const handleSave = () => {
  try {
    // Convert newline-separated strings to arrays, filter empty lines
    const ignorePatterns = localIgnorePatterns.value
      .split('\n')
      .map(line => line.trim())
      .filter(line => line && !line.startsWith('#'));
    
    const embeddingIgnorePatterns = localEmbeddingIgnorePatterns.value
      .split('\n')
      .map(line => line.trim())
      .filter(line => line && !line.startsWith('#'));
    
    emit('save', {
      ignorePatterns,
      embeddingIgnorePatterns
    });
  } catch (err) {
    console.error('Failed to save session settings:', err);
    error.value = `Failed to save: ${err.message}`;
  }
};
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10000;
}

.modal-content.session-settings-modal {
  background: var(--vscode-editor-background, #1e1e1e);
  border: 1px solid var(--vscode-panel-border, #444);
  border-radius: 8px;
  padding: 0;
  width: 650px;
  max-width: 90vw;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
}

.modal-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--vscode-panel-border, #444);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.modal-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--vscode-foreground, #cccccc);
}

.close-btn {
  background: none;
  border: none;
  font-size: 24px;
  color: var(--vscode-foreground, #cccccc);
  cursor: pointer;
  padding: 0;
  width: 28px;
  height: 28px;
  line-height: 1;
  border-radius: 4px;
}

.close-btn:hover {
  background: var(--vscode-toolbar-hoverBackground, #333);
}

.modal-body {
  padding: 20px;
  overflow-y: auto;
  flex: 1;
}

.settings-section {
  margin-bottom: 24px;
}

.settings-section:last-child {
  margin-bottom: 0;
}

.settings-section h5 {
  margin: 0 0 8px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--vscode-foreground, #cccccc);
}

.settings-description {
  margin: 0 0 12px 0;
  font-size: 12px;
  color: var(--vscode-descriptionForeground, #999);
  line-height: 1.5;
}

.settings-description code {
  background: var(--vscode-textCodeBlock-background, #2d2d2d);
  padding: 2px 6px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
  font-size: 11px;
}

textarea {
  width: 100%;
  background: var(--vscode-input-background, #2d2d2d);
  color: var(--vscode-input-foreground, #cccccc);
  border: 1px solid var(--vscode-input-border, #444);
  border-radius: 4px;
  padding: 10px;
  font-family: 'Courier New', monospace;
  font-size: 12px;
  resize: vertical;
  line-height: 1.5;
}

textarea::placeholder {
  color: var(--vscode-input-placeholderForeground, #666);
}

textarea:focus {
  outline: none;
  border-color: var(--vscode-focusBorder, #007acc);
}

.error-text {
  color: var(--vscode-errorForeground, #f48771);
  font-size: 12px;
  margin: 12px 0 0 0;
}

.modal-footer {
  padding: 12px 20px;
  border-top: 1px solid var(--vscode-panel-border, #444);
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.cancel-btn,
.apply-btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.2s;
}

.cancel-btn {
  background: var(--vscode-button-secondaryBackground, #3c3c3c);
  color: var(--vscode-button-secondaryForeground, #cccccc);
}

.cancel-btn:hover {
  background: var(--vscode-button-secondaryHoverBackground, #4a4a4a);
}

.apply-btn {
  background: var(--vscode-button-background, #0e639c);
  color: var(--vscode-button-foreground, #ffffff);
  font-weight: 500;
}

.apply-btn:hover {
  background: var(--vscode-button-hoverBackground, #1177bb);
}
</style>
