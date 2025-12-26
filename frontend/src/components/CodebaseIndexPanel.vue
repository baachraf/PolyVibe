<template>
  <div class="codebase-index-panel">
    <!-- Top row: status and action buttons inline -->
    <div class="top-row">
      <div class="status-section">
        <span class="status-label">Status:</span>
        <span class="status-value" :class="statusClass">{{ status }}</span>
        <span v-if="isStale" class="status-value status-stale">Stale</span>
      </div>

      <div class="button-group">
        <button v-if="!isIndexing" @click="handleIndexProject" :disabled="isIndexing" class="index-button">
          {{ isStale ? 'Re-index Project' : 'Index Project' }}
        </button>
        <button v-if="isIndexing" @click="handleStopIndexing" class="stop-button">
          Stop
        </button>
        <button v-if="!isIndexing && status !== 'Not Indexed'" @click="handleCleanIndex" class="delete-button">
          Delete
        </button>
      </div>
    </div>

    <div v-if="isIndexing" class="progress-section">
      <div class="progress-info">
        <span class="progress-text" :title="progressMessage">{{ progressMessage }}</span>
        <span class="progress-percent">{{ Math.round(progress) }}%</span>
      </div>
      <div class="progress-bar-container">
        <div class="progress-bar" :style="{ width: progress + '%' }"></div>
      </div>
    </div>

    <div class="settings-section">
      <!-- Incremental Indexing Toggle with Last Indexed Time -->
      <div class="incremental-row">
        <label for="incremental-indexing" class="checkbox-label" title="Only index changed files (faster for large projects). Uncheck to force full re-index.">
          <input type="checkbox" id="incremental-indexing" v-model="incrementalIndexing" />
          <span class="checkmark"></span>
          Incremental
        </label>
        <div v-if="lastIndexed && !isIndexing" class="last-indexed-compact" :title="'Last indexed: ' + new Date(lastIndexed).toLocaleString()">
          🕐 {{ new Date(lastIndexed).toLocaleString() }}
        </div>
      </div>

      <div class="dropdowns-row">
        <div class="dropdown-item">
          <label for="embedding-model" title="Select the embedding model for semantic search">Model</label>
          <select id="embedding-model" v-model="selectedModel">
            <option v-for="model in embeddingModels" :key="model" :value="model">{{ model }}</option>
          </select>
        </div>
        <div class="dropdown-item">
          <label for="chunk-size" title="Chunk size is automatically determined by code structure for programming languages. This setting only applies to non-code files like Markdown.">
            Chunk Size
          </label>
          <input id="chunk-size" type="number" v-model="chunkSize" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import * as api from '../services/api.js';

const props = defineProps({
  projectRoot: {
    type: String,
    required: true
  },
  activeSession: {
    type: Object,
    default: null
  }
});

const isStale = ref(false);
const embeddingModels = ref([]);
const incrementalIndexing = ref(true);
const progressMessage = ref('');

// Timestamp helper function
const normalizeTimestamp = (timestamp) => {
  if (!timestamp || timestamp < 1000000000) {
    return null;
  }
  if (timestamp < 1000000000000) {
    return timestamp * 1000;
  }
  return timestamp;
};

onMounted(async () => {
  if (props.projectRoot && props.activeSession) {
    try {
      const sessionId = String(props.activeSession.id);
      const statusRes = await api.getIndexingStatus(sessionId);
      if (statusRes) {
        status.value = statusRes.status;
        progress.value = statusRes.progress;
        progressMessage.value = statusRes.message || '';
        lastIndexed.value = normalizeTimestamp(statusRes.last_indexed);
        selectedModel.value = statusRes.model || 'all-MiniLM-L6-v2';
        chunkSize.value = statusRes.chunk_size || 512;

        if (statusRes.status === 'Indexed') {
          try {
            const staleCheck = await api.isIndexStale(sessionId, props.projectRoot);
            isStale.value = staleCheck.is_stale;
          } catch (staleError) {
            console.warn('Could not check if index is stale:', staleError);
            isStale.value = false;
          }
        }
      }
    } catch (error) {
      // Backend now returns default status instead of throwing errors
      console.error('Failed to get initial indexing status:', error);
      status.value = 'Not Indexed';
      progressMessage.value = 'Project has not been indexed yet';
    }

    try {
      const modelsRes = await api.getEmbeddingModels();
      embeddingModels.value = modelsRes;
    } catch (error) {
      console.error('Failed to get embedding models:', error);
    }
  }
});

const status = ref('Not Indexed');
const isIndexing = ref(false);
const progress = ref(0);
const lastIndexed = ref(null);
const selectedModel = ref('all-MiniLM-L6-v2');
const chunkSize = ref(512);

const statusClass = computed(() => {
  switch (status.value) {
    case 'Indexed':
      return 'status-indexed';
    case 'Indexing':
      return 'status-indexing';
    case 'Error':
      return 'status-error';
    default:
      return 'status-not-indexed';
  }
});

const handleIndexProject = async () => {
  console.log("[INDEXING] Clicked Index Project button.");

  if (!props.projectRoot) {
    alert('A project root must be set before indexing.');
    console.error("[INDEXING] Project root not set.");
    return;
  }
  isIndexing.value = true;
  status.value = 'Indexing';
  progress.value = 0;
  progressMessage.value = 'Starting indexing process...';


  try {
    console.log("[INDEXING] Calling api.startIndexing...");
    const embeddingIgnorePatterns = props.activeSession?.embeddingIgnorePatterns || [];
    const sessionId = String(props.activeSession?.id);
    await api.startIndexing(
      sessionId,
      props.projectRoot, 
      selectedModel.value, 
      chunkSize.value,
      incrementalIndexing.value,
      embeddingIgnorePatterns
    );
    console.log("[INDEXING] api.startIndexing call succeeded. Setting up polling interval.");

    const interval = setInterval(async () => {
      console.log("[INDEXING] Polling for status...");
      try {
        const sessionId = String(props.activeSession.id);
        const res = await api.getIndexingStatus(sessionId);
        console.log("[INDEXING] Received status:", res);
        progress.value = res.progress;
        progressMessage.value = res.message || '';
        
        if (res.status === 'Indexed') {
          console.log("[INDEXING] Indexing complete. Clearing interval.");
          clearInterval(interval);
          isIndexing.value = false;
          status.value = 'Indexed';
          lastIndexed.value = normalizeTimestamp(res.last_indexed) || Date.now();
          const staleCheck = await api.isIndexStale(sessionId, props.projectRoot);
          isStale.value = staleCheck.is_stale;
        } else if (res.status === 'Error' || res.status === 'Stopped') {
          console.error(`[INDEXING] Indexing failed or stopped with status '${res.status}'. Clearing interval.`, res.message);
          clearInterval(interval);
          isIndexing.value = false;
          status.value = res.status;
          alert(`Indexing ${res.status.toLowerCase()}: ` + res.message);
        }
      } catch (err) {
        console.error("[INDEXING] Error during status polling. Clearing interval.", err);
        clearInterval(interval);
        isIndexing.value = false;
        status.value = 'Error';
        progressMessage.value = 'Failed to get indexing status';
        alert('Failed to get indexing status.');
      }
    }, 2000);

  } catch (error) {
    console.error("[INDEXING] Failed to start indexing call.", error);
    isIndexing.value = false;
    status.value = 'Error';
    progressMessage.value = 'Failed to start indexing';
    alert('Failed to start indexing project.');
  }
};

const handleStopIndexing = async () => {
  if (!props.projectRoot || !props.activeSession) return;
  console.log("[INDEXING] Clicked Stop Indexing button.");
  try {
    const sessionId = String(props.activeSession.id);
    await api.stopIndexing(sessionId);
    alert('Stop request sent. The indexing process will halt shortly.');
  } catch (error) {
    console.error('Failed to send stop indexing request:', error);
    alert('Error sending stop request: ' + error.message);
  }
};

const handleCleanIndex = async () => {
  if (!props.projectRoot || !props.activeSession) return;
  
  if (confirm('Are you sure you want to delete all indexing data for this session? This action cannot be undone.')) {
    console.log("[INDEXING] Confirmed delete index.");
    try {
      const sessionId = String(props.activeSession.id);
      await api.cleanIndex(sessionId, props.projectRoot);
      // Reset state after deletion
      status.value = 'Not Indexed';
      progress.value = 0;
      progressMessage.value = 'Project has not been indexed yet.';
      lastIndexed.value = null;
      isStale.value = false;
      alert('Indexing data has been successfully deleted.');
    } catch (error) {
      console.error('Failed to delete index:', error);
      alert('Error deleting index: ' + error.message);
    }
  }
};
</script>

<style scoped>
.codebase-index-panel {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  font-size: 0.85em;
  padding: 0.5rem;
  background: #2d2d2d;
  border-radius: 8px;
  border: 1px solid #444;
}

.top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
  flex-wrap: nowrap;
}

.status-section {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: nowrap;
}

.status-label {
  font-weight: 500;
  color: #c5c7c9;
}

.status-value {
  padding: 8px 12px;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.85em;
  border: 1px solid transparent;
}

.status-not-indexed {
  background-color: #555;
  color: #ddd;
  border-color: #777;
}

.status-indexing {
  background-color: #2a3b52;
  color: #8ab4f8;
  border-color: #4a71a3;
  animation: pulse 2s infinite;
}

.status-indexed {
  background-color: #38703a;
  color: #c8e6c9;
  border-color: #4caf50;
}

.status-error {
  background-color: #b71c1c;
  color: #ffcdd2;
  border-color: #f44336;
}

.status-stale {
  background-color: #a16207;
  color: #fef08a;
  border-color: #eab308;
}

@keyframes pulse {
  0% { opacity: 1; }
  50% { opacity: 0.7; }
  100% { opacity: 1; }
}

.index-button {
  padding: 8px 12px;
  font-size: 0.85em;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid #a16207;
  color: #fef08a;
  background: linear-gradient(135deg, #422006, #5f2f0a);
  border-radius: 6px;
  transition: all 0.2s ease;
}

.index-button:hover:not(:disabled) {
  background: linear-gradient(135deg, #5f2f0a, #7a3d0e);
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.3);
}

.index-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

.progress-section {
  background: #363636;
  border-radius: 6px;
  padding: 0.5rem;
  border: 1px solid #555;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.25rem;
}

.progress-text {
  font-size: 0.85em;
  color: #c5c7c9;
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.progress-percent {
  font-size: 0.85em;
  font-weight: 600;
  color: #8ab4f8;
  background: #2a3b52;
  padding: 2px 6px;
  border-radius: 4px;
}

.progress-bar-container {
  width: 100%;
  height: 8px;
  background-color: #2d2d2d;
  border-radius: 4px;
  overflow: hidden;
  box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.3);
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, #a16207, #eab308);
  border-radius: 4px;
  transition: width 0.3s ease;
  box-shadow: 0 0 8px rgba(234, 179, 8, 0.3);
}

.last-indexed-compact {
  font-size: 0.8em;
  color: #999;
  margin-left: auto;
  white-space: nowrap;
}



.settings-section {
  margin-top: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid #555;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.incremental-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.dropdowns-row {
  display: flex;
  gap: 0.5rem;
  align-items: flex-end;
}

.dropdown-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.dropdown-item label {
  font-size: 0.85em;
  color: #c5c7c9;
  font-weight: 500;
  cursor: help;
}

.dropdown-item select,
.dropdown-item input {
  width: 100%;
  box-sizing: border-box;
  background: #363636;
  color: #eee;
  border: 1px solid #555;
  border-radius: 4px;
  padding: 5px 8px;
  font-size: 0.85em;
  transition: border-color 0.2s ease;
}

.dropdown-item select:focus,
.dropdown-item input:focus {
  outline: none;
  border-color: #8ab4f8;
  box-shadow: 0 0 0 2px rgba(138, 180, 248, 0.2);
}


.checkbox-label {
  display: flex;
  align-items: center;
  cursor: help;
  gap: 0.4rem;
  padding: 0;
  font-size: 0.85em;
  color: #c5c7c9;
  font-weight: 500;
}

.checkbox-label input[type="checkbox"] {
  display: none;
}

.checkmark {
  width: 14px;
  height: 14px;
  background: #363636;
  border: 1.5px solid #555;
  border-radius: 3px;
  position: relative;
  transition: all 0.2s ease;
  flex-shrink: 0;
}

.checkbox-label:hover .checkmark {
  border-color: #8ab4f8;
}

.checkbox-label input[type="checkbox"]:checked + .checkmark {
  background: #4a71a3;
  border-color: #4a71a3;
}

.checkbox-label input[type="checkbox"]:checked + .checkmark::after {
  content: "✓";
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: white;
  font-size: 9px;
  font-weight: bold;
}

.button-group {
  display: flex;
  gap: 0.5rem;
  flex-wrap: nowrap;
}
.button-group button {
  white-space: nowrap;
}

.stop-button, .delete-button {
  padding: 8px 12px;
  font-size: 0.85em;
  font-weight: 600;
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.2s ease;
  border: 1px solid transparent;
}

.stop-button {
  background-color: #b71c1c;
  color: #ffcdd2;
  border-color: #f44336;
}

.stop-button:hover {
  background-color: #c62828;
}

.delete-button {
  background-color: #555;
  color: #ddd;
  border-color: #777;
}

.delete-button:hover {
  background-color: #666;
}
</style>