<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h4>Refine Prompt Context</h4>
        <button @click="$emit('close')" class="close-btn">&times;</button>
      </div>

      <div class="modal-body">
        <p>Select the files to include in the context for your next prompt.</p>

        <div class="controls-container">
          <input
            type="text"
            v-model="filterText"
            placeholder="Filter files..."
            class="filter-input"
          />
          <div class="modal-actions">
            <button @click="selectAllFiltered" title="Select all files currently visible in the list below">Select Visible</button>
            <button @click="selectNone" title="Deselect all files in the entire list">Select None</button>
          </div>
        </div>

        <div class="file-list">
          <template v-if="filteredFiles.length > 0">
            <label
              v-for="file in filteredFiles"
              :key="file.path"
              class="file-item"
              :class="{ 'is-selected': localSelection.includes(file.path) }"
            >
              <input type="checkbox" :value="file.path" v-model="localSelection" />
              <span class="file-name" :title="file.path">{{ file.name }}</span>
              <span class="file-tokens">({{ formatTokens(file.tokens) }})</span>
            </label>
          </template>
          <div v-else class="empty-state">
            No files match your filter.
          </div>
        </div>
      </div>

      <div class="modal-footer">
        <button @click="$emit('close')" class="cancel-btn">Cancel</button>
        <button @click="applySelection" class="apply-btn">Apply ({{ localSelection.length }} files, {{ formatTokens(totalSelectedTokens) }} tokens)</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue';

const props = defineProps({
  availableFilePaths: { type: Array, required: true },
  selectedFilePaths: { type: Array, required: true },
  fileTokenCounts: { type: Object, default: () => ({}) },
});

const emit = defineEmits(['close', 'update-selection']);

const filterText = ref('');
const localSelection = ref([...props.selectedFilePaths]);

const formatTokens = (num) => {
  if (num === -1) return 'err';
  if (num === undefined || num === null) return '...';
  if (num >= 1000) return `${(num / 1000).toFixed(1)}k`;
  return num.toString();
};

const filteredFiles = computed(() => {
  const searchTerm = filterText.value.toLowerCase();
  return props.availableFilePaths
    .map(path => ({
      path: path,
      name: path.split(/[/\\]/).pop(),
      tokens: props.fileTokenCounts[path],
    }))
    .filter(file => !searchTerm || file.path.toLowerCase().includes(searchTerm))
    .sort((a, b) => a.name.localeCompare(b.name));
});

const totalSelectedTokens = computed(() => {
  return localSelection.value.reduce((sum, path) => {
    const tokens = props.fileTokenCounts[path];
    return sum + (typeof tokens === 'number' && tokens > 0 ? tokens : 0);
  }, 0);
});


watch(() => props.selectedFilePaths, (newVal) => {
  localSelection.value = [...newVal];
});

const selectAllFiltered = () => {
  const visiblePaths = filteredFiles.value.map(f => f.path);
  const newSelection = new Set([...localSelection.value, ...visiblePaths]);
  localSelection.value = Array.from(newSelection);
};

const selectNone = () => {
  localSelection.value = [];
};

const applySelection = () => {
  emit('update-selection', localSelection.value);
  emit('close');
};
</script>

<style scoped>
.modal-overlay {
  position: fixed; top: 0; left: 0; width: 100%; height: 100%;
  background-color: rgba(0, 0, 0, 0.75);
  display: flex; justify-content: center; align-items: center; z-index: 2000;
}
.modal-content {
  background-color: #2e3136; padding: 1.5rem; border-radius: 8px;
  border: 1px solid #4a71a3; width: 90%; max-width: 800px;
  max-height: 80vh; display: flex; flex-direction: column;
  box-shadow: 0 5px 15px rgba(0,0,0,0.5);
}
.modal-header {
  display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid #444; padding-bottom: 1rem; margin-bottom: 1rem;
  flex-shrink: 0;
}
.modal-header h4 { margin: 0; }
.close-btn { background: none; border: none; color: #ccc; font-size: 1.8rem; cursor: pointer; line-height: 1; padding: 0 0.25rem; }

.modal-body {
  display: flex; flex-direction: column; gap: 1rem;
  flex-grow: 1; overflow: hidden;
}
.modal-body p { font-size: 0.9em; color: #c5c7c9; margin-top: 0; flex-shrink: 0; }

.controls-container {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-shrink: 0;
}
.filter-input {
  flex-grow: 1;
  padding: 0.6rem 0.8rem;
  background-color: #202124;
  border: 1px solid #555;
  color: #e8eaed;
  border-radius: 4px;
}
.modal-actions { display: flex; gap: 0.5rem; flex-shrink: 0; }
.modal-actions button {
  background-color: #3c4043; border: 1px solid #555;
  color: #eee; padding: 6px 12px; border-radius: 4px; cursor: pointer;
  white-space: nowrap; transition: all 0.2s;
}
.modal-actions button:hover { background-color: #4a71a3; border-color: #6d9ce8; }

.file-list {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
  overflow-y: auto;
  border: 1px solid #444;
  padding: 0.5rem;
  border-radius: 4px;
  background-color: #202124;
}

.file-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s, border-color 0.2s;
  overflow: hidden;
  border: 1px solid transparent;
}
.file-item:hover { background-color: #3c4043; }
.file-item input { flex-shrink: 0; transform: scale(1.2); cursor: pointer; }
.file-item .file-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex-grow: 1;
}
.file-item .file-tokens {
  flex-shrink: 0;
  font-size: 0.8em;
  color: #9aa0a6;
  background-color: #3c4043;
  padding: 2px 5px;
  border-radius: 3px;
}

.file-item.is-selected {
  background-color: #2e4436;
  border-color: #4caf50;
}
.file-item.is-selected .file-tokens {
  background-color: #213324;
}

.empty-state {
  text-align: center;
  padding: 1.5rem;
  color: #888;
  grid-column: 1 / -1;
}

.modal-footer {
  margin-top: 1.5rem; padding-top: 1rem;
  border-top: 1px solid #444;
  display: flex; justify-content: flex-end; gap: 1rem;
  flex-shrink: 0;
}
.modal-footer button { padding: 0.6rem 1.2rem; border-radius: 5px; cursor: pointer; border: none; transition: background-color 0.2s, transform 0.1s; }
.modal-footer button:hover { transform: translateY(-1px); }
.cancel-btn { background-color: #6c757d; color: white; }
.apply-btn { background-color: #4CAF50; color: white; }
</style>