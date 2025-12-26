<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h4>Select Target File</h4>
        <button @click="$emit('close')" class="close-button">&times;</button>
      </div>

      <!-- NEW FILE CREATION SECTION -->
      <div class="creation-section">
        <div class="creation-header">
          <h5>
            <span class="creation-icon">📄</span>
            Create New File
          </h5>
          <p class="creation-hint">The file doesn't exist yet. Create it or choose an existing location.</p>
        </div>
        
        <div class="path-input-container">
          <input
            type="text"
            v-model="newFilePath"
            placeholder="Enter file path (e.g., src/components/NewComponent.vue)"
            class="path-input"
            @keyup.enter="handleCreateFile"
          />
          <button 
            @click="handleCreateFile" 
            class="create-btn"
            :disabled="!newFilePath.trim()"
          >
            <span class="btn-icon">✨</span>
            Create File
          </button>
        </div>

        <div class="quick-actions">
          <button @click="toggleFolderCreator" class="folder-btn">
            <span class="btn-icon">📁</span>
            Create Folder
          </button>
          <button @click="showFileDialog" class="browse-btn">
            <span class="btn-icon">📂</span>
            Browse Files
          </button>
        </div>

        <!-- FOLDER CREATION UI -->
        <div v-if="showFolderCreator" class="folder-creator">
          <div class="folder-input-container">
            <input
              type="text"
              v-model="newFolderPath"
              placeholder="Enter folder path (e.g., src/utils)"
              class="folder-input"
              @keyup.enter="handleCreateFolder"
            />
            <button 
              @click="handleCreateFolder"
              class="create-folder-btn"
              :disabled="!newFolderPath.trim()"
            >
              Create Folder
            </button>
          </div>
        </div>

        <div class="divider">
          <span>or select existing file</span>
        </div>
      </div>

      <div class="filter-container">
        <input
          type="text"
          v-model="filterText"
          placeholder="Filter files by path..."
          class="filter-input"
        />
      </div>

      <div class="file-list-wrapper">
        <ul v-if="filteredFiles.length > 0" class="file-list">
          <li
            v-for="file in filteredFiles"
            :key="file.fullPath"
            @click="handleFileSelect(file.fullPath)"
            class="file-item"
            :title="file.fullPath"
            :class="{ 
              'selected': selectedTempFile === file.fullPath,
              'newly-created': newlyCreatedFile === file.fullPath 
            }"
          >
            <span class="file-icon">📄</span>
            <div class="file-details">
              <strong class="file-name">{{ file.fileName }}</strong>
              <span class="relative-path">{{ file.relativeDir }}</span>
            </div>
            <span v-if="newlyCreatedFile === file.fullPath" class="new-badge">NEW</span>
          </li>
        </ul>
        <div v-else class="empty-state">
          <div class="empty-icon">📁</div>
          <p>No files match your filter.</p>
          <button @click="toggleFolderCreator" class="empty-action-btn">
            Create a new folder
          </button>
        </div>
      </div>

      <!-- Action buttons -->
      <div class="modal-footer">
        <button 
          v-if="selectedTempFile || newlyCreatedFile"
          @click="confirmSelection"
          class="confirm-btn"
        >
          <span class="btn-icon">✅</span>
          Apply to {{ getFileName(selectedTempFile || newlyCreatedFile) }}
        </button>
        <button @click="$emit('close')" class="cancel-btn">Cancel</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import * as api from '../services/api.js';

const props = defineProps({
  files: { type: Object, required: true },
  projectRoot: { type: String, required: true },
  code: { type: String, required: true },
});

const emit = defineEmits(['select', 'close', 'file-created', 'update-selection']);

const filterText = ref('');
const newFilePath = ref('');
const newFolderPath = ref('');
const showFolderCreator = ref(false);
const selectedTempFile = ref('');
const newlyCreatedFile = ref('');
const isCreatingNewFile = ref(false);

// Check if we're dealing with a new file scenario
const checkIfNewFile = async () => {
  if (!props.files || Object.keys(props.files).length === 0) {
    isCreatingNewFile.value = false;
    return;
  }

  const filePaths = Object.keys(props.files);
  let existingFileFound = false;

  for (const filePath of filePaths) {
    try {
      await api.readFile(filePath, props.projectRoot);
      existingFileFound = true;
      break;
    } catch (error) {
      continue;
    }
  }

  isCreatingNewFile.value = !existingFileFound;
  
  if (isCreatingNewFile.value && filePaths.length > 0) {
    let relativePath = filePaths[0];
    if (relativePath.startsWith(props.projectRoot)) {
      relativePath = relativePath.replace(props.projectRoot, '').replace(/^[\/\\]/, '');
    }
    newFilePath.value = relativePath;
  }
};

const allFilesWithDetails = computed(() => {
  if (!props.files || !props.projectRoot || typeof props.files !== 'object') {
    return [];
  }

  return Object.keys(props.files).map(fullPath => {
    const normalFullPath = fullPath.replace(/\\/g, '/');
    const normalRoot = props.projectRoot.replace(/\\/g, '/');
    
    let relativePath = normalFullPath.replace(normalRoot, '');
    if (relativePath.startsWith('/')) {
      relativePath = relativePath.substring(1);
    }
    
    const parts = relativePath.split('/');
    const fileName = parts.pop();
    const relativeDir = parts.length > 0 ? parts.join('/') + '/' : './';
    
    return {
      fullPath,
      fileName,
      relativeDir,
      searchablePath: relativePath.toLowerCase(),
    };
  });
});

const filteredFiles = computed(() => {
  if (!filterText.value) {
    return allFilesWithDetails.value;
  }
  const searchTerm = filterText.value.toLowerCase();
  return allFilesWithDetails.value.filter(file => file.searchablePath.includes(searchTerm));
});

const getFileName = (filePath) => {
  if (!filePath) return '';
  return filePath.split(/[/\\]/).pop();
};

const toggleFolderCreator = () => {
  showFolderCreator.value = !showFolderCreator.value;
};

const showFileDialog = () => {
  // In a real implementation, you could open a file dialog here
  // For now, we'll just focus on the filter input
  const filterInput = document.querySelector('.filter-input');
  if (filterInput) {
    filterInput.focus();
  }
};

const handleCreateFile = async () => {
  if (!newFilePath.value.trim()) return;

  const filePath = newFilePath.value.trim();
  const fullPath = filePath.startsWith('/') 
    ? filePath 
    : `${props.projectRoot}/${filePath}`;

  try {
    await api.writeFile(fullPath, props.code, props.projectRoot);
    
    newlyCreatedFile.value = fullPath;
    selectedTempFile.value = '';
    
    emit('file-created', { path: fullPath, content: props.code });
    emit('update-selection', [fullPath]);
    
    showFolderCreator.value = false;
    
  } catch (error) {
    alert(`Failed to create file: ${error.message}`);
  }
};

const handleCreateFolder = async () => {
  if (!newFolderPath.value.trim()) return;

  const folderPath = newFolderPath.value.trim();
  const fullPath = folderPath.startsWith('/') 
    ? folderPath 
    : `${props.projectRoot}/${folderPath}`;

  try {
    await api.writeFile(`${fullPath}/.gitkeep`, '', props.projectRoot);
    await api.safeWriteFile(`${fullPath}/.gitkeep`, '', props.projectRoot, false);
    
    newFolderPath.value = '';
    showFolderCreator.value = false;
    
    emit('file-created', { path: fullPath, isFolder: true });
    
  } catch (error) {
    alert(`Failed to create folder: ${error.message}`);
  }
};

const handleFileSelect = (filePath) => {
  selectedTempFile.value = filePath;
  newlyCreatedFile.value = '';
};

const confirmSelection = () => {
  const selectedPath = selectedTempFile.value || newlyCreatedFile.value;
  if (selectedPath) {
    emit('select', selectedPath);
  }
};

watch(() => props.files, () => {
  checkIfNewFile();
}, { immediate: true });

onMounted(() => {
  checkIfNewFile();
});
</script>

<style scoped>
.modal-overlay {
  position: fixed; 
  top: 0; 
  left: 0; 
  width: 100%; 
  height: 100%;
  background-color: rgba(0, 0, 0, 0.75);
  display: flex; 
  justify-content: center; 
  align-items: center; 
  z-index: 3000;
}

.modal-content {
  background-color: #2e3136; 
  border: 1px solid #4a71a3;
  padding: 1.5rem; 
  border-radius: 8px;
  width: 90%; 
  max-width: 700px;
  max-height: 85vh;
  display: flex; 
  flex-direction: column;
  box-shadow: 0 5px 15px rgba(0,0,0,0.5);
}

.modal-header {
  display: flex; 
  justify-content: space-between; 
  align-items: center;
  border-bottom: 1px solid #444; 
  padding-bottom: 1rem;
  flex-shrink: 0;
}

.modal-header h4 { 
  margin: 0; 
  color: #e8eaed;
}

.close-button {
  background: none; 
  border: none; 
  color: #ccc;
  font-size: 1.8rem; 
  cursor: pointer; 
  line-height: 1; 
  padding: 0 0.25rem;
}

.close-button:hover {
  color: #fff;
}

/* Creation Section Styles */
.creation-section {
  background-color: #1e293b;
  border: 1px solid #334155;
  border-radius: 6px;
  padding: 1rem;
  margin-bottom: 1rem;
}

.creation-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.creation-icon {
  font-size: 1.2rem;
}

.creation-header h5 {
  margin: 0;
  color: #94a3b8;
  font-size: 0.95rem;
}

.creation-hint {
  margin: 0;
  color: #64748b;
  font-size: 0.85rem;
  font-style: italic;
}

.path-input-container {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.path-input {
  flex: 1;
  padding: 0.6rem 0.8rem;
  background-color: #0f172a;
  border: 1px solid #475569;
  color: #e2e8f0;
  border-radius: 4px;
  font-family: 'Fira Code', monospace;
  font-size: 0.9rem;
}

.path-input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.2);
}

.create-btn {
  padding: 0.6rem 1.2rem;
  background-color: #3b82f6;
  border: 1px solid #2563eb;
  color: white;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.create-btn:hover:not(:disabled) {
  background-color: #2563eb;
  transform: translateY(-1px);
}

.create-btn:disabled {
  background-color: #475569;
  border-color: #64748b;
  cursor: not-allowed;
  opacity: 0.5;
}

.btn-icon {
  font-size: 0.9rem;
}

.quick-actions {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.folder-btn, .browse-btn {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  background-color: #374151;
  border: 1px solid #4b5563;
  color: #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.folder-btn:hover, .browse-btn:hover {
  background-color: #4b5563;
  border-color: #6b7280;
  color: #fff;
  transform: translateY(-1px);
}

.folder-creator {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #374151;
}

.folder-input-container {
  display: flex;
  gap: 0.5rem;
}

.folder-input {
  flex: 1;
  padding: 0.5rem 0.8rem;
  background-color: #0f172a;
  border: 1px solid #475569;
  color: #e2e8f0;
  border-radius: 4px;
  font-family: 'Fira Code', monospace;
  font-size: 0.9rem;
}

.folder-input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.2);
}

.create-folder-btn {
  padding: 0.5rem 1rem;
  background-color: #10b981;
  border: 1px solid #059669;
  color: white;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 500;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.create-folder-btn:hover:not(:disabled) {
  background-color: #059669;
  transform: translateY(-1px);
}

.create-folder-btn:disabled {
  background-color: #475569;
  border-color: #64748b;
  cursor: not-allowed;
  opacity: 0.5;
}

.divider {
  display: flex;
  align-items: center;
  margin: 1rem 0;
  color: #64748b;
  font-size: 0.85rem;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background-color: #374151;
}

.divider span {
  padding: 0 1rem;
}

/* Original styles */
.filter-container {
  padding: 1rem 0;
  flex-shrink: 0;
}

.filter-input {
  width: 100%;
  padding: 0.6rem 0.8rem;
  background-color: #202124;
  border: 1px solid #555;
  color: #e8eaed;
  border-radius: 4px;
  box-sizing: border-box;
}

.filter-input:focus {
  outline: none;
  border-color: #6d9ce8;
}

.file-list-wrapper {
  flex-grow: 1;
  overflow-y: auto;
  border: 1px solid #444;
  border-radius: 4px;
  background-color: #202124;
  padding: 0.5rem;
  margin-bottom: 1rem;
}

.file-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem;
  list-style-type: none;
  padding: 0;
  margin: 0;
}

.file-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  cursor: pointer;
  border: 1px solid #3c4043;
  border-radius: 4px;
  transition: all 0.2s;
  overflow: hidden;
  position: relative;
}

.file-item:hover {
  background-color: #4a71a3;
  border-color: #6d9ce8;
  color: white;
  transform: translateY(-1px);
}

.file-item.selected {
  background-color: #4a71a3;
  border-color: #6d9ce8;
  color: white;
  box-shadow: 0 0 0 2px rgba(109, 156, 232, 0.5);
}

.file-item.newly-created {
  background-color: #10b981;
  border-color: #059669;
  animation: pulse-green 2s ease-in-out;
}

@keyframes pulse-green {
  0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
  70% { box-shadow: 0 0 0 10px rgba(16, 185, 129, 0); }
  100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}

.file-icon {
  font-size: 1.2rem;
  color: #9aa0a6;
}

.file-item:hover .file-icon,
.file-item.selected .file-icon {
  color: #e0e0e0;
}

.file-details {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex: 1;
}

.file-name {
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.relative-path {
  font-size: 0.8em;
  color: #9aa0a6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-item:hover .relative-path,
.file-item.selected .relative-path {
  color: #e0e0e0;
}

.new-badge {
  position: absolute;
  top: 0.25rem;
  right: 0.25rem;
  background-color: #10b981;
  color: white;
  font-size: 0.7rem;
  font-weight: bold;
  padding: 0.125rem 0.375rem;
  border-radius: 9999px;
  text-transform: uppercase;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #9aa0a6;
}

.empty-icon {
  font-size: 3rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-state p {
  margin: 0 0 1rem 0;
}

.empty-action-btn {
  padding: 0.5rem 1rem;
  background-color: #4a71a3;
  border: 1px solid #6d9ce8;
  color: white;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.empty-action-btn:hover {
  background-color: #6d9ce8;
  transform: translateY(-1px);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid #444;
  flex-shrink: 0;
}

.confirm-btn {
  padding: 0.6rem 1.2rem;
  background-color: #10b981;
  border: 1px solid #059669;
  color: white;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.confirm-btn:hover {
  background-color: #059669;
  transform: translateY(-1px);
}

.cancel-btn {
  padding: 0.6rem 1.2rem;
  background-color: #374151;
  border: 1px solid #4b5563;
  color: #d1d5db;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.cancel-btn:hover {
  background-color: #4b5563;
  color: #fff;
}
</style>