<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-container">
      <div class="modal-header">
        <h3>Suggested Context Files</h3>
        <button class="close-button" @click="$emit('close')">&times;</button>
      </div>
      <div class="modal-body">
        <p class="explanation">Based on your prompt, here are relevant files grouped by category. Select the ones you want to add to the context.</p>
        
        <div v-if="hasSuggestions" class="suggestions-container">
          <div v-for="(files, category) in processedSuggestions" :key="category" class="category-group">
            <h4 class="category-title">{{ category }}</h4>
            <div class="file-list">
              <div v-for="file in files" :key="file.path" class="file-item">
                <input type="checkbox" :id="file.path" :value="file.path" v-model="selectedFiles">
                <label :for="file.path" class="file-label">
                  <span class="file-path">{{ file.relativePath }}</span>
                  <span class="file-score">{{ file.normalizedScore }}%</span>
                </label>
              </div>
            </div>
          </div>
        </div>

        <div v-else class="no-suggestions">
          <p>No suggestions found. Try indexing the project or refining your prompt.</p>
        </div>
      </div>
      <div class="modal-footer">
        <button class="cancel-btn" @click="$emit('close')">Cancel</button>
        <button class="add-btn" @click="handleAdd" :disabled="selectedFiles.length === 0">Add to Context</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, computed } from 'vue';

const props = defineProps({
  suggestions: {
    type: Object,
    default: () => ({})
  },
  projectRoot: {
    type: String,
    required: true
  }
});

const emit = defineEmits(['close', 'select-files']);

const selectedFiles = ref([]);

const hasSuggestions = computed(() => {
  return props.suggestions && Object.keys(props.suggestions).length > 0;
});

const getRelativePath = (path, root) => {
  if (!path || !root) return path;
  // Normalize both paths to use forward slashes and remove trailing slashes from the root
  const normalizedPath = path.replace(/\\/g, '/');
  const normalizedRoot = root.replace(/\\/g, '/').replace(/\/$/, '');
  
  if (normalizedPath.startsWith(normalizedRoot)) {
    return normalizedPath.substring(normalizedRoot.length).replace(/^[\/]/, '');
  }
  return path;
};

const processedSuggestions = computed(() => {
  if (!hasSuggestions.value) return {};

  const allFiles = Object.values(props.suggestions).flat();
  if (allFiles.length === 0) return {};

  const scores = allFiles.map(f => f.score);
  const minScore = Math.min(...scores);
  const maxScore = Math.max(...scores);

  const processed = {};
  for (const category in props.suggestions) {
    processed[category] = props.suggestions[category].map(file => {
      const normalizedScore = maxScore === minScore ? 100 : Math.round(((file.score - minScore) / (maxScore - minScore)) * 100);
      return {
        ...file,
        relativePath: getRelativePath(file.path, props.projectRoot),
        normalizedScore
      };
    }).sort((a, b) => b.score - a.score);
  }
  return processed;
});

watch(() => props.suggestions, () => {
  selectedFiles.value = [];
}, { immediate: true, deep: true });

const handleAdd = () => {
  emit('select-files', selectedFiles.value);
  emit('close');
};
</script>

<style scoped>
.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex; justify-content: center; align-items: center; z-index: 1000;
}
.modal-container { 
  background-color: #282a2d; border: 1px solid #444; border-radius: 8px;
  width: 90%; max-width: 750px; display: flex; flex-direction: column; max-height: 85vh;
}
.modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 1rem; border-bottom: 1px solid #444;
}
.modal-header h3 { margin: 0; color: #e8eaed; }
.close-button { background: none; border: none; color: #999; font-size: 1.5rem; cursor: pointer; }
.modal-body { padding: 0; overflow-y: auto; }
.explanation {
  font-size: 0.9em; color: #b0b3b8; margin: 0;
  padding: 1rem; 
  border-bottom: 1px solid #444;
}
.suggestions-container { padding: 1rem; }
.category-group { margin-bottom: 1.5rem; }
.category-title {
  color: #a1c9f7; font-size: 1rem; margin-bottom: 0.75rem; 
  padding-bottom: 0.5rem; border-bottom: 1px solid #444;
}
.file-list { display: flex; flex-direction: column; gap: 0.5rem; }
.file-item {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.5rem; border-radius: 4px; transition: background-color 0.2s;
}
.file-item:hover { background-color: #333942; }
.file-item input[type="checkbox"] { cursor: pointer; transform: scale(1.1); }
.file-label {
  display: flex; justify-content: space-between; align-items: center;
  width: 100%; cursor: pointer;
}
.file-path { font-family: monospace; color: #e0e0e0; font-size: 0.9em; }
.file-score {
  font-size: 0.8em; color: #999; background-color: #202124;
  padding: 2px 6px; border-radius: 4px; font-weight: bold;
}
.no-suggestions { text-align: center; color: #999; padding: 2rem; font-style: italic; }
.modal-footer {
  display: flex; justify-content: flex-end; gap: 1rem;
  padding: 1rem; border-top: 1px solid #444;
}
.cancel-btn, .add-btn {
  padding: 8px 16px; border-radius: 5px; cursor: pointer; font-weight: 500; border: 1px solid transparent;
}
.cancel-btn { background-color: #555; color: #eee; }
.cancel-btn:hover { background-color: #666; }
.add-btn { background-color: #4a71a3; color: white; }
.add-btn:hover:not(:disabled) { background-color: #5a81b3; }
.add-btn:disabled { opacity: 0.5; cursor: not-allowed; }
</style>