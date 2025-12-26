<template>
  <div class="git-status-panel">
    <div class="panel-header">
      <h4>Staging Area</h4>
      <div class="header-actions">
        <button
          @click="stageAll"
          :disabled="!hasUnstagedFiles"
          class="action-btn"
          title="Stage all changes"
        >
          Stage All
        </button>
        <button
          @click="unstageAll"
          :disabled="!hasStagedFiles"
          class="action-btn"
          title="Unstage all changes"
        >
          Unstage All
        </button>
      </div>
    </div>

    <div v-if="error" class="error-message">{{ error }}</div>
    <div v-if="isLoading" class="loading-indicator">Loading changes...</div>

    <div v-if="!isLoading && !error" class="status-sections">
      <!-- Staged Changes -->
      <div v-if="stagedFiles.length > 0" class="status-section">
        <h5>Staged Changes ({{ stagedFiles.length }})</h5>
        <div class="file-list">
          <div
            v-for="file in stagedFiles"
            :key="file.path"
            class="file-item"
            :class="{ selected: selectedFile === file.path }"
          >
            <label class="file-checkbox">
              <input
                type="checkbox"
                :checked="isFileSelected(file.path)"
                @change="toggleFileSelection(file.path)"
              />
            </label>
            <div class="file-info" @click="selectFile(file.path)">
              <span class="status-badge staged">{{ getStatusSymbol(file.status) }}</span>
              <span class="file-path">{{ file.path }}</span>
            </div>
            <button
              @click="unstageFile(file.path)"
              class="file-action-btn"
              title="Unstage this file"
            >
              ↶
            </button>
          </div>
        </div>
      </div>

      <!-- Unstaged Changes -->
      <div v-if="unstagedFiles.length > 0" class="status-section">
        <h5>Unstaged Changes ({{ unstagedFiles.length }})</h5>
        <div class="file-list">
          <div
            v-for="file in unstagedFiles"
            :key="file.path"
            class="file-item"
            :class="{ selected: selectedFile === file.path }"
          >
            <label class="file-checkbox">
              <input
                type="checkbox"
                :checked="isFileSelected(file.path)"
                @change="toggleFileSelection(file.path)"
              />
            </label>
            <div class="file-info" @click="selectFile(file.path)">
              <span class="status-badge unstaged">{{ getStatusSymbol(file.status) }}</span>
              <span class="file-path">{{ file.path }}</span>
            </div>
            <button
              @click="stageFile(file.path)"
              class="file-action-btn"
              title="Stage this file"
            >
              +
            </button>
          </div>
        </div>
      </div>

      <!-- Untracked Files -->
      <div v-if="untrackedFiles.length > 0" class="status-section">
        <h5>Untracked Files ({{ untrackedFiles.length }})</h5>
        <div class="file-list">
          <div
            v-for="file in untrackedFiles"
            :key="file.path"
            class="file-item"
            :class="{ selected: selectedFile === file.path }"
          >
            <label class="file-checkbox">
              <input
                type="checkbox"
                :checked="isFileSelected(file.path)"
                @change="toggleFileSelection(file.path)"
              />
            </label>
            <div class="file-info" @click="selectFile(file.path)">
              <span class="status-badge untracked">?</span>
              <span class="file-path">{{ file.path }}</span>
            </div>
            <button
              @click="stageFile(file.path)"
              class="file-action-btn"
              title="Stage this file"
            >
              +
            </button>
          </div>
        </div>
      </div>

      <div v-if="totalFiles === 0" class="no-changes">
        No changes detected in the working directory.
      </div>
    </div>

    <!-- Bulk Actions -->
    <div v-if="selectedFiles.length > 0" class="bulk-actions">
      <span class="selected-count">{{ selectedFiles.length }} file(s) selected</span>
      <button
        v-if="hasSelectedUnstagedFiles"
        @click="stageSelected"
        class="action-btn primary"
      >
        Stage Selected
      </button>
      <button
        v-if="hasSelectedStagedFiles"
        @click="unstageSelected"
        class="action-btn secondary"
      >
        Unstage Selected
      </button>
      <button @click="clearSelection" class="action-btn">Clear Selection</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import * as api from '../../services/api.js';

const props = defineProps({
  projectRoot: { type: String, required: true }
});

const emit = defineEmits(['fileSelected', 'statusUpdated']);

// Reactive state
const status = ref({ staged: [], unstaged: [], untracked: [] });
const isLoading = ref(false);
const error = ref('');
const selectedFiles = ref(new Set());
const selectedFile = ref(null);

// Computed properties
const stagedFiles = computed(() => status.value.staged || []);
const unstagedFiles = computed(() => status.value.unstaged || []);
const untrackedFiles = computed(() => status.value.untracked || []);
const totalFiles = computed(() => stagedFiles.value.length + unstagedFiles.value.length + untrackedFiles.value.length);
const hasStagedFiles = computed(() => stagedFiles.value.length > 0);
const hasUnstagedFiles = computed(() => unstagedFiles.value.length > 0 || untrackedFiles.value.length > 0);

const hasSelectedStagedFiles = computed(() =>
  stagedFiles.value.some(file => selectedFiles.value.has(file.path))
);
const hasSelectedUnstagedFiles = computed(() =>
  [...unstagedFiles.value, ...untrackedFiles.value].some(file => selectedFiles.value.has(file.path))
);

// Status symbol mapping
const statusSymbols = {
  'A': 'A', // Added
  'M': 'M', // Modified
  'D': 'D', // Deleted
  'R': 'R', // Renamed
  'C': 'C', // Copied
  'U': 'U', // Updated but unmerged
  '??': '?' // Untracked
};

// Methods
const getStatusSymbol = (status) => {
  return statusSymbols[status] || status.charAt(0);
};

const loadStatus = async () => {
  isLoading.value = true;
  error.value = '';
  try {
    const result = await api.gitStatus(props.projectRoot);
    status.value = result;
    emit('statusUpdated', result);
  } catch (err) {
    error.value = `Failed to load Git status: ${err.message}`;
    console.error('Error loading Git status:', err);
  } finally {
    isLoading.value = false;
  }
};

const selectFile = (filePath) => {
  selectedFile.value = filePath;
  emit('fileSelected', filePath);
};

const isFileSelected = (filePath) => {
  return selectedFiles.value.has(filePath);
};

const toggleFileSelection = (filePath) => {
  if (selectedFiles.value.has(filePath)) {
    selectedFiles.value.delete(filePath);
  } else {
    selectedFiles.value.add(filePath);
  }
};

const clearSelection = () => {
  selectedFiles.value.clear();
};

// File operations
// Add reactive state for loading operations
const isStaging = ref(false);
const isUnstaging = ref(false);

// Enhanced file operations with loading states
const stageFile = async (filePath) => {
    isStaging.value = true;
    try {
        await api.gitStageFiles(props.projectRoot, [filePath]);
        await loadStatus();
        clearSelection();
    } catch (err) {
        error.value = `Failed to stage file: ${err.message}`;
    } finally {
        isStaging.value = false;
    }
};

const unstageFile = async (filePath) => {
    isUnstaging.value = true;
    try {
        await api.gitUnstageFiles(props.projectRoot, [filePath]);
        await loadStatus();
        clearSelection();
    } catch (err) {
        error.value = `Failed to unstage file: ${err.message}`;
    } finally {
        isUnstaging.value = false;
    }
};

const stageSelected = async () => {
    const filesToStage = Array.from(selectedFiles.value);
    if (filesToStage.length === 0) return;

    isStaging.value = true;
    try {
        await api.gitStageFiles(props.projectRoot, filesToStage);
        await loadStatus();
        clearSelection();
    } catch (err) {
        error.value = `Failed to stage selected files: ${err.message}`;
    } finally {
        isStaging.value = false;
    }
};

const unstageSelected = async () => {
    const filesToUnstage = Array.from(selectedFiles.value);
    if (filesToUnstage.length === 0) return;

    isUnstaging.value = true;
    try {
        await api.gitUnstageFiles(props.projectRoot, filesToUnstage);
        await loadStatus();
        clearSelection();
    } catch (err) {
        error.value = `Failed to unstage selected files: ${err.message}`;
    } finally {
        isUnstaging.value = false;
    }
};

const stageAll = async () => {
    const allUnstaged = [...unstagedFiles.value, ...untrackedFiles.value].map(f => f.path);
    if (allUnstaged.length === 0) return;

    isStaging.value = true;
    try {
        await api.gitStageFiles(props.projectRoot, allUnstaged);
        await loadStatus();
    } catch (err) {
        error.value = `Failed to stage all files: ${err.message}`;
    } finally {
        isStaging.value = false;
    }
};

const unstageAll = async () => {
    const allStaged = stagedFiles.value.map(f => f.path);
    if (allStaged.length === 0) return;

    isUnstaging.value = true;
    try {
        await api.gitUnstageFiles(props.projectRoot, allStaged);
        await loadStatus();
    } catch (err) {
        error.value = `Failed to unstage all files: ${err.message}`;
    } finally {
        isUnstaging.value = false;
    }
};

// Computed properties for button states
const isOperationInProgress = computed(() => isStaging.value || isUnstaging.value);

// Lifecycle
onMounted(() => {
  loadStatus();
});

// Watch for project root changes
watch(() => props.projectRoot, () => {
  if (props.projectRoot) {
    loadStatus();
  }
});


</script>

<style scoped>
.git-status-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid #444;
}

.panel-header h4 {
  margin: 0;
  color: #e8eaed;
}

.header-actions {
  display: flex;
  gap: 0.5rem;
}

.status-sections {
  flex: 1;
  overflow-y: auto;
}

.status-section {
  margin-bottom: 1.5rem;
}

.status-section h5 {
  margin: 0 0 0.5rem 0;
  color: #b0bec5;
  font-size: 0.9em;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.file-list {
  border: 1px solid #444;
  border-radius: 4px;
  overflow: hidden;
}

.file-item {
  display: flex;
  align-items: center;
  padding: 0.5rem;
  border-bottom: 1px solid #333;
  transition: background-color 0.2s ease;
}

.file-item:last-child {
  border-bottom: none;
}

.file-item:hover {
  background-color: #3c4043;
}

.file-item.selected {
  background-color: #4a71a3;
}

.file-checkbox {
  margin-right: 0.5rem;
  display: flex;
  align-items: center;
}

.file-checkbox input[type="checkbox"] {
  margin: 0;
  cursor: pointer;
}

.file-info {
  flex: 1;
  display: flex;
  align-items: center;
  cursor: pointer;
  min-height: 24px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 3px;
  font-size: 0.8em;
  font-weight: bold;
  margin-right: 0.5rem;
  color: white;
}

.status-badge.staged {
  background-color: #28a745;
}

.status-badge.unstaged {
  background-color: #dc3545;
}

.status-badge.untracked {
  background-color: #6c757d;
}

.file-path {
  font-family: 'Fira Code', monospace;
  font-size: 0.9em;
  word-break: break-all;
}

.file-action-btn {
  background: none;
  border: 1px solid #555;
  color: #ccc;
  padding: 0.25rem 0.5rem;
  border-radius: 3px;
  cursor: pointer;
  font-size: 0.9em;
  transition: all 0.2s ease;
}

.file-action-btn:hover {
  background-color: #555;
  color: white;
}

.bulk-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem;
  background-color: #2a2d32;
  border-top: 1px solid #444;
  margin-top: auto;
}

.selected-count {
  color: #9e9e9e;
  font-size: 0.9em;
}

.action-btn {
  background-color: #5c6370;
  border: none;
  color: white;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
  transition: background-color 0.2s ease;
}

.action-btn:hover:not(:disabled) {
  background-color: #6d737f;
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-btn.primary {
  background-color: #28a745;
}

.action-btn.primary:hover:not(:disabled) {
  background-color: #34ce57;
}

.action-btn.secondary {
  background-color: #dc3545;
}

.action-btn.secondary:hover:not(:disabled) {
  background-color: #e74c3c;
}

.error-message {
  background-color: #dc3545;
  color: white;
  padding: 0.75rem;
  border-radius: 4px;
  margin-bottom: 1rem;
}

.loading-indicator {
  text-align: center;
  padding: 2rem;
  color: #9e9e9e;
}

.no-changes {
  text-align: center;
  padding: 2rem;
  color: #9e9e9e;
  font-style: italic;
}

/* Responsive design */
@media (max-width: 768px) {
  .panel-header {
    flex-direction: column;
    gap: 0.5rem;
    align-items: stretch;
  }

  .header-actions {
    justify-content: center;
  }

  .bulk-actions {
    flex-direction: column;
    gap: 0.5rem;
  }
}
</style>