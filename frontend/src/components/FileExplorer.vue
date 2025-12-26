<template>
  <div class="file-explorer-container">
    <div v-if="!projectRoot" class="no-project-content">
      <p>No project loaded. Start a new session to work with project files.</p>
      <button @click="openChangeRootModal" class="start-session-btn">Start New Session</button>
    </div>
    <div v-else class="explorer-content">
      <div class="panel-group project-files-group">
        <div class="section-title-bar">
          <div class="collapsible-title" @click="isProjectFilesCollapsed = !isProjectFilesCollapsed">
            <span class="collapse-toggle">{{ isProjectFilesCollapsed ? '▶' : '▼' }}</span>
            <h4 class="section-title">Project Files</h4>
          </div>
          <div class="title-bar-actions">
            <button @click="isGitModalVisible = true" class="git-btn" :disabled="!isGitRepo" title="Version Control">Git</button>
            <button @click="toggleSelectAll" class="text-btn" :disabled="visibleFilePaths.length === 0">
              {{ areAllVisibleSelected ? 'Deselect All' : 'Select All' }}
            </button>
            <button @click="fetchTree" class="icon-btn" title="Refresh File Tree">🔄</button>
          </div>
        </div>
        <div v-if="!isProjectFilesCollapsed" class="collapsible-content">
          <div class="project-root-display">
            <div class="root-path-container">
              <span class="root-path-text" :title="projectRoot">{{ projectRoot }}</span>
            </div>
          </div>
          <div class="tree-controls">
            <div class="filter-bar">
              <input
                v-model="searchTerm"
                class="search-input-name"
                placeholder="Filter by name..."
              />
              <input
                v-model="extensionFilterTerm"
                class="search-input-ext"
                placeholder="ext"
              />
            </div>
          </div>
          <div v-if="isLoadingTree" class="loading-text">Loading file tree...</div>
          <div v-else-if="treeData.length === 0" class="empty-text">No files or directories found.</div>
          <template v-else>
            <!-- Show tree view when not filtering -->
            <div v-if="!isFiltering" class="tree-container">
              <FileTreeItem
                v-for="item in treeData" :key="item.path" :item="item"
                :selected-paths="stagedPaths" :expanded-paths="expandedPaths"
                @toggle-file="toggleFileSelection" @toggle-expand="toggleDirectoryExpand"
                @select-directory="handleSelectDirectory"
              />
            </div>
            <!-- Show flat list of files when filtering -->
            <div v-else-if="flatFilteredFiles.length > 0" class="search-results-container">
              <div v-for="item in flatFilteredFiles" :key="item.path" class="search-result-item" @click="toggleFileSelection(item.path)">
                <input type="checkbox" :checked="stagedPaths.includes(item.path)" @click.stop @change.stop="toggleFileSelection(item.path)" class="checkbox"/>
                <span class="icon">📄</span>
                <div class="search-result-info">
                  <span class="name" :title="item.name">{{ item.name }}</span>
                  <span class="path" :title="item.relativePath">{{ item.relativePath }}</span>
                </div>
              </div>
            </div>
            <div v-else class="empty-text">No matching files found.</div>
          </template>
          <div class="explorer-actions-footer">
            <button class="file-explorer-action-btn view-btn" @click="viewStagedFile" :disabled="!isSingleFileSelected" title="View File">👁️</button>
            <button class="file-explorer-action-btn add-btn" @click="addToWorkspace" :disabled="stagedPaths.length === 0">To Workspace</button>
            <button class="file-explorer-action-btn hide-btn" @click="hideStaged" :disabled="stagedPaths.length === 0">Hide</button>
            <button class="file-explorer-action-btn delete-btn" @click="deleteStaged" :disabled="stagedPaths.length === 0">Delete</button>
          </div>
        </div>
      </div>

      <div class="panel-group selected-files-group">
        <div class="section-title-bar">
          <div class="collapsible-title" @click="isWorkspaceSelectionCollapsed = !isWorkspaceSelectionCollapsed">
            <span class="collapse-toggle">{{ isWorkspaceSelectionCollapsed ? '▶' : '▼' }}</span>
            <h4 class="section-title">Workspace Selection ({{ selectedPaths.length }})</h4>
          </div>
          <div class="title-bar-actions">
            <button
              v-if="selectedPaths.length > 0"
              @click="clearWorkspaceSelection"
              class="text-btn remove-all-btn"
            >
              Remove All
            </button>
          </div>
        </div>
        <div v-if="!isWorkspaceSelectionCollapsed" class="collapsible-content">
          <div v-if="selectedPaths.length > 0" class="tags-container selected-files-tags">
            <div v-for="file in selectedFilesWithInfo" :key="file.path" class="item-tag selected-file-tag"
              :title="file.path" @click="$emit('view-file', file.path)" :style="file.style">
              <span class="tag-name">{{ file.displayName }}</span>
              <button @click.stop="toggleFileSelection(file.path)" class="tag-delete" title="Deselect File">X</button>
            </div>
          </div>
          <div v-else class="empty-text">Select files from the tree above to build your workspace.</div>
        </div>
      </div>

      <div class="panel-group saved-filesets-group">
        <div class="collapsible-header" @click="isSavedFilesetsCollapsed = !isSavedFilesetsCollapsed">
           <h4 class="section-title">Saved File Sets</h4>
           <span class="collapse-toggle">{{ isSavedFilesetsCollapsed ? '▶' : '▼' }}</span>
        </div>
        <div v-if="!isSavedFilesetsCollapsed" class="collapsible-content">
          <div class="save-set-form">
            <input v-model="newSetName" placeholder="Save New Selection" />
            <button @click="saveFileSet" :disabled="selectedPaths.length === 0 || !newSetName.trim()">Save</button>
          </div>
          <div v-if="sessionFileSets.length > 0" class="tags-container">
            <div v-for="fileSet in sessionFileSets" :key="fileSet.name" class="item-tag fileset-tag"
              :class="{
                'newly-added': fileSet.name === lastSavedFileSetName,
                'newly-updated': fileSet.name === lastUpdatedFileSetName
              }"
              :title="`Load: ${fileSet.paths.length} files`"
              @click="loadFileSet(fileSet)">
              <span class="tag-name">{{ fileSet.name }}</span>
              <button
                  v-if="fileSet.name === lastLoadedFileSetName && isSelectionSetModified"
                  class="tag-update"
                  @click.stop="updateFileSet(fileSet.name)"
                  title="Update this set with the current selection"
                >
                  🔄
              </button>
              <button class="tag-delete" @click.stop="deleteFileSet(fileSet.name)" title="Delete Set">X</button>
            </div>
          </div>
          <div v-else class="empty-text">No sets saved yet.</div>
        </div>
      </div>
    </div>

    <!-- Modal for setting project root -->
    <div v-if="isRootModalOpen" class="root-modal-overlay">
      <div class="root-modal-content">
        <h3>{{ projectRoot ? 'Change Project Root' : 'Set Project Root for New Session' }}</h3>
        
        <!-- Saved Locations -->
        <div v-if="savedLocations.length > 0" class="saved-locations-in-modal">
            <span class="modal-label">Saved Paths:</span>
            <div class="tags-container">
                <div v-for="location in savedLocations" :key="location.name" class="item-tag location-tag"
                  :class="{ 'newly-added': location.name === lastSavedLocationName }" 
                  :title="`Load: ${location.path}`" 
                  @click="rootPathInput = location.path">
                  <span class="tag-name">{{ location.name }}</span>
                  <button class="tag-delete" @click.stop="deleteLocation(location.name)" title="Delete Path">X</button>
                </div>
            </div>
        </div>

        <!-- Path Input -->
        <p v-if="projectRoot">Current: {{ projectRoot }}</p>
        <input v-model="rootPathInput" @keyup.enter="handleSetRoot" placeholder="Type or paste a path, or click a saved path above" class="path-input" />
        
        <!-- Save Path Section -->
        <div class="save-path-section">
          <input v-model="newLocationName" placeholder="Enter tag name to save this path" @keyup.enter="savePathFromModal" class="tag-input" />
          <button @click="savePathFromModal" :disabled="!rootPathInput.trim() || !newLocationName.trim()" class="save-path-btn">Save Path</button>
        </div>

        <div class="modal-actions">
            <button @click="handleSetRoot" :disabled="isProcessing" class="primary-btn">{{ isProcessing ? 'Setting...' : projectRoot ? 'Change Root Path' : 'Create New Session' }}</button>
            <button @click="isRootModalOpen = false" class="cancel-btn">Cancel</button>
        </div>
        <p v-if="rootError" class="error-text">{{ rootError }}</p>
      </div>
    </div>

    <GitControlModal
      v-if="isGitModalVisible"
      :project-root="projectRoot"
      :is-visible="isGitModalVisible"
      @close="isGitModalVisible = false"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed, nextTick, defineExpose } from 'vue';
import FileTreeItem from './FileTreeItem.vue';
import GitControlModal from './GitControlModal.vue';
import * as api from '../services/api.js';

const PROJECT_LOCATIONS_KEY = 'gemini-project-locations';

const isProjectFilesCollapsed = ref(false);
const isWorkspaceSelectionCollapsed = ref(false);
const isSavedFilesetsCollapsed = ref(false);


const extensionColors = {
  js: {background: '#f0db4f', border: '#cba828', color: '#000'}, ts: {background: '#3178c6', border: '#235a97', color: '#fff'}, py: {background: '#3572A5', border: '#28557c', color: '#fff'}, sh: {background: '#89e051', border: '#69ab3f', color: '#000'},
  html: {background: '#e34c26', border: '#c14121', color: '#fff'}, css: {background: '#563d7c', border: '#453163', color: '#fff'}, scss: {background: '#c6538c', border: '#a24371', color: '#fff'}, vue: {background: '#42b883', border: '#33a06f', color: '#fff'},
  json: {background: '#f1e05a', border: '#d8c74e', color: '#000'}, yaml: {background: '#cb171e', border: '#a21217', color: '#fff'}, yml: {background: '#cb171e', border: '#a21217', color: '#fff'},
  md: {background: '#083fa1', border: '#062f7a', color: '#fff'}, txt: {background: '#89959e', border: '#6a7680', color: '#fff'},
  env: {background: '#a16207', border: '#ca8a04', color: '#fff'},
  kt: { background: '#A97BFF', border: '#8c65d9', color: '#fff' },
  java: { background: '#b07219', border: '#946015', color: '#fff' },
  xml: { background: '#0095d5', border: '#007bb5', color: '#fff' },
  default: {background: '#4b5563', border: '#374151', color: '#f3f4f6'}
};

const props = defineProps({
  projectRoot: { type: String, required: false },
  selectedPaths: { type: Array, default: () => [] },
  sessionFileSets: { type: Array, default: () => [] },  // Per-session file sets
  ignorePatterns: { type: Array, default: () => [] }, // Session-specific ignore patterns
});

const emit = defineEmits(['update-selection', 'set-root', 'load-set-and-root', 'view-file', 'update-filesets', 'update-ignore-patterns']);

const rootPathInput = ref('');
const isRootModalOpen = ref(false);
const rootError = ref('');
const treeData = ref([]);
const isLoadingTree = ref(false);
const isProcessing = ref(false);
const newSetName = ref('');
const expandedPaths = ref([]);
const newLocationName = ref('');
const savedLocations = ref([]);
const searchTerm = ref('');
const extensionFilterTerm = ref('');
const lastSavedLocationName = ref(null);
const lastSavedFileSetName = ref(null);
const lastLoadedFileSetName = ref(null);
const lastUpdatedFileSetName = ref(null);
const isLoadingSet = ref(false);
const isGitRepo = ref(false);
const isGitModalVisible = ref(false);
const stagedPaths = ref([]);

const findNodeByPath = (nodes, path) => {
  for (const node of nodes) {
    if (node.path === path) return node;
    if (node.type === 'directory' && node.children) {
      const found = findNodeByPath(node.children, path);
      if (found) return found;
    }
  }
  return null;
};

const isSingleFileSelected = computed(() => {
  if (stagedPaths.value.length !== 1) return false;
  const node = findNodeByPath(treeData.value, stagedPaths.value[0]);
  return node && node.type === 'file';
});

const viewStagedFile = () => {
  if (isSingleFileSelected.value) {
    emit('view-file', stagedPaths.value[0]);
  }
};

const addToWorkspace = () => {
  const newSelection = [...new Set([...props.selectedPaths, ...stagedPaths.value])];
  emit('update-selection', newSelection);
  stagedPaths.value = [];
};

const hideStaged = () => {
  const basenames = stagedPaths.value.map(path => path.split(/[/\\]/).pop());
  emit('update-ignore-patterns', basenames);
  stagedPaths.value = [];
};

const deleteStaged = async () => {
  if (confirm(`Are you sure you want to delete ${stagedPaths.value.length} items? This will move them to the recycle bin.`)) {
    try {
      await api.deleteToRecycleBin(stagedPaths.value, props.projectRoot);
      alert('Files moved to recycle bin.');
      stagedPaths.value = [];
      await fetchTree(); // Refresh the file tree
    } catch (error) {
      console.error('Failed to delete files:', error);
      alert(`Error deleting files: ${error.message}`);
    }
  }
};

function getAllFilePathsFromTree(nodes) {
    const paths = [];
    function traverse(items) {
        for (const item of items) {
            if (item.type === 'file') { paths.push(item.path); }
            else if (item.type === 'directory' && item.children) { traverse(item.children); }
        }
    }
    traverse(nodes);
    return paths;
}

const isFiltering = computed(() => {
  return searchTerm.value.trim().length > 0 || extensionFilterTerm.value.trim().length > 0;
});

const flatFilteredFiles = computed(() => {
  if (!isFiltering.value) return [];
  const nameFilter = searchTerm.value.trim().toLowerCase();
  const extFilter = extensionFilterTerm.value.trim().toLowerCase();
  const fullExtFilter = extFilter ? `.${extFilter}` : '';
  const allFiles = getAllFilePathsFromTree(treeData.value);
  return allFiles
    .filter(path => {
      const lowerNodeName = path.split(/[/\\]/).pop().toLowerCase();
      const nameMatch = !nameFilter || lowerNodeName.includes(nameFilter);
      const extMatch = !fullExtFilter || lowerNodeName.endsWith(fullExtFilter);
      return nameMatch && extMatch;
    })
    .map(path => {
      const name = path.split(/[/\\]/).pop();
      const relativePathWithFile = path.replace(props.projectRoot, '').replace(/^[/\\]/, '');
      const lastSlashIndex = relativePathWithFile.lastIndexOf('/');
      const lastBackslashIndex = relativePathWithFile.lastIndexOf('\\');
      const index = Math.max(lastSlashIndex, lastBackslashIndex);
      const relativePath = index > -1 ? relativePathWithFile.substring(0, index) : './';
      return { path, name, relativePath };
    });
});

const visibleFilePaths = computed(() => {
    if (!isFiltering.value) {
        return getAllFilePathsFromTree(treeData.value);
    }
    return flatFilteredFiles.value.map(file => file.path);
});

const areAllVisibleSelected = computed(() => {
    const visible = visibleFilePaths.value;
    if (visible.length === 0) return false;
    return visible.every(path => stagedPaths.value.includes(path));
});
const isSelectionSetModified = computed(() => {
  if (!lastLoadedFileSetName.value) return false;
  const loadedSet = props.sessionFileSets.find(s => s.name === lastLoadedFileSetName.value);  // Use session-specific file sets
  if (!loadedSet) return false;
  const savedPathsStr = JSON.stringify(loadedSet.paths.slice().sort());
  const currentPathsStr = JSON.stringify(props.selectedPaths.slice().sort());
  return savedPathsStr !== currentPathsStr;
});
const selectedFilesWithInfo = computed(() => {
  return props.selectedPaths.map(path => {
    const baseName = path.split(/[/\\]/).pop();
    const lastDotIndex = baseName.lastIndexOf('.');
    let name = baseName; let ext = '';
    if (lastDotIndex !== -1 && lastDotIndex > 0) {
      name = baseName.substring(0, lastDotIndex);
      ext = baseName.substring(lastDotIndex + 1).toLowerCase();
    }
    const colors = extensionColors[ext] || extensionColors.default;
    return { path: path, displayName: name, style: { backgroundColor: colors.background, borderColor: colors.border, color: colors.color || '#fff' } };
  });
});

const clearWorkspaceSelection = () => {
  emit('update-selection', []);
};

const openChangeRootModal = () => { rootPathInput.value = props.projectRoot || ''; isRootModalOpen.value = true; };

const getAllFilePaths = (directoryItem) => {
  let paths = [];
  if (!directoryItem || directoryItem.type !== 'directory') return paths;
  function traverse(item) {
    if (item.type === 'file') paths.push(item.path);
    else if (item.type === 'directory' && item.children) item.children.forEach(traverse);
  }
  traverse(directoryItem);
  return paths;
};
const getCommonPath = (paths) => {
  if (!paths || paths.length === 0) return null;
  if (paths.length === 1) {
    const parts = paths[0].replace(/\\/g, '/').split('/');
    parts.pop();
    return parts.join('/');
  }
  const A = paths.map(p => p.replace(/\\/g, '/').split('/'));
  let i = 0;
  while (i < A[0].length && A.every(a => a[i] === A[0][i])) i++;
  return A[0].slice(0, i).join('/');
};
const toggleDirectoryExpand = (path) => {
  const index = expandedPaths.value.indexOf(path);
  if (index > -1) expandedPaths.value.splice(index, 1);
  else expandedPaths.value.push(path);
};
const fetchTree = async () => {
  if (!props.projectRoot) return;
  isLoadingTree.value = true;
  try {
    // Use session-specific ignore patterns
    const ignorePatterns = props.ignorePatterns || [];
    treeData.value = await api.listDirectory(props.projectRoot, props.projectRoot, ignorePatterns);
  } catch (error) {
    console.error("Error fetching file tree:", error);
    alert(`Failed to load file tree: ${error.message}`);
    treeData.value = [];
  } finally {
    isLoadingTree.value = false;
  }
};
const handleSetRoot = async () => {
  const newPath = rootPathInput.value.trim();
  if (!newPath) return;
  emit('set-root', newPath);
  isRootModalOpen.value = false;
  expandedPaths.value = [];
  rootError.value = '';
};
const toggleFileSelection = (path) => {
  const index = stagedPaths.value.indexOf(path);
  if (index > -1) {
    stagedPaths.value.splice(index, 1);
  } else {
    stagedPaths.value.push(path);
  }
};
const toggleSelectAll = () => {
    const visible = visibleFilePaths.value;
    if (areAllVisibleSelected.value) {
        stagedPaths.value = [];
    } else {
        stagedPaths.value = [...visible];
    }
};
const handleSelectDirectory = (directoryItem) => {
  const filesInDirectory = getAllFilePaths(directoryItem);
  if (filesInDirectory.length === 0) return;
  
  const areAllStaged = filesInDirectory.every(filePath => stagedPaths.value.includes(filePath));
  
  if (areAllStaged) {
    // Unstage all
    stagedPaths.value = stagedPaths.value.filter(p => !filesInDirectory.includes(p));
  } else {
    // Stage all
    stagedPaths.value = [...new Set([...stagedPaths.value, ...filesInDirectory])];
  }
};
// We'll store project locations in centralized storage now
const loadSavedLocations = async () => {
  try {
    const settings = await api.getGeneralSettings();
    if (settings && settings.projectLocations) {
      savedLocations.value = settings.projectLocations;
    }
  } catch (e) {
    console.error("Could not load saved project locations from centralized storage:", e);
    savedLocations.value = [];
  }
};
const saveCurrentLocation = async () => {
  const name = newLocationName.value.trim();
  if (!name || !props.projectRoot) return;
  const existing = savedLocations.value.find(loc => loc.name === name);
  if (existing && !confirm(`A location named "${name}" already exists. Overwrite it?`)) return;
  const newLocation = {name, path: props.projectRoot};
  const index = savedLocations.value.findIndex(loc => loc.name === name);
  if (index > -1) savedLocations.value[index] = newLocation;
  else savedLocations.value.unshift(newLocation);
  
  // Save to centralized storage
  try {
    const settings = await api.getGeneralSettings();
    await api.saveGeneralSettings({ ...settings, projectLocations: savedLocations.value });
  } catch (e) {
    console.error("Could not save project locations to centralized storage:", e);
  }
  
  newLocationName.value = '';
  lastSavedLocationName.value = name;
  setTimeout(() => { lastSavedLocationName.value = null; }, 1500);
};

const savePathFromModal = async () => {
  const name = newLocationName.value.trim();
  const path = rootPathInput.value.trim();
  if (!name || !path) return;
  
  const existing = savedLocations.value.find(loc => loc.name === name);
  if (existing && !confirm(`A path named "${name}" already exists. Overwrite it?`)) return;
  
  const newLocation = {name, path};
  const index = savedLocations.value.findIndex(loc => loc.name === name);
  if (index > -1) savedLocations.value[index] = newLocation;
  else savedLocations.value.unshift(newLocation);
  
  // Save to centralized storage
  try {
    const settings = await api.getGeneralSettings();
    await api.saveGeneralSettings({ ...settings, projectLocations: savedLocations.value });
  } catch (e) {
    console.error("Could not save project locations to centralized storage:", e);
  }
  
  newLocationName.value = '';
  lastSavedLocationName.value = name;
  setTimeout(() => { lastSavedLocationName.value = null; }, 1500);
};
const loadLocation = async (location) => { emit('set-root', location.path); expandedPaths.value = []; };
const deleteLocation = async (name) => {
  if (confirm(`Are you sure you want to delete the location "${name}"?`)) {
    savedLocations.value = savedLocations.value.filter(loc => loc.name !== name);
    
    // Save to centralized storage
    try {
      const settings = await api.getGeneralSettings();
      await api.saveGeneralSettings({ ...settings, projectLocations: savedLocations.value });
    } catch (e) {
      console.error("Could not save project locations to centralized storage:", e);
    }
  }
};

const _performSaveOrUpdate = async (name, pathsToSave, isUpdate = false) => {
  if (!name || !props.projectRoot) return false;
  if (isUpdate && pathsToSave.length === 0) {
    if(!confirm(`Are you sure you want to update "${name}" to be an empty set?`)) return false;
  }
  const validation = await api.validateFiles(pathsToSave, props.projectRoot);
  if (validation.missing_paths.length > 0) {
      alert(`Some selected files no longer exist and were not saved:\n- ${validation.missing_paths.join('\n- ')}`);
  }
  const newSet = { name: name, paths: validation.existing_paths };
  const newFileSets = [...props.sessionFileSets];  // Use session-specific file sets
  const index = newFileSets.findIndex(s => s.name === name);
  if (index > -1) {
      newFileSets.splice(index, 1, newSet);
  } else {
      newFileSets.unshift(newSet);
  }
  emit('update-filesets', newFileSets);
  return true;
};
const saveFileSet = async () => {
    const name = newSetName.value.trim();
    const success = await _performSaveOrUpdate(name, props.selectedPaths);
    if (success) {
        newSetName.value = '';
        lastSavedFileSetName.value = name;
        lastLoadedFileSetName.value = null;
        setTimeout(() => { lastSavedFileSetName.value = null; }, 1500);
    }
};
const updateFileSet = async (name) => {
    const success = await _performSaveOrUpdate(name, props.selectedPaths, true);
    if (success) {
        lastUpdatedFileSetName.value = name;
        setTimeout(() => { lastUpdatedFileSetName.value = null; }, 1500);
    }
};
const loadFileSet = async (fileSet) => {
  isProcessing.value = true;
  isLoadingSet.value = true;
  try {
    // Determine which root to use for validation
    // Prefer current project root if available and files are within it
    let rootToUse = null;
    if (props.projectRoot) {
      // Normalize paths for comparison
      const normalizedProjectRoot = props.projectRoot.replace(/\\/g, '/');
      // Check if all files are within the current project root
      const allFilesInCurrentProject = fileSet.paths.every(path => {
        const normalizedPath = path.replace(/\\/g, '/');
        return normalizedPath.startsWith(normalizedProjectRoot + '/') || normalizedPath === normalizedProjectRoot;
      });
      if (allFilesInCurrentProject) {
        rootToUse = props.projectRoot;
      }
    }
    
    // If not using current project root, calculate common path
    if (!rootToUse) {
      rootToUse = getCommonPath(fileSet.paths);
      if (!rootToUse) throw new Error("Could not determine a common project root for this file set.");
    }
    
    const validation = await api.validateFiles(fileSet.paths, rootToUse);
    if (validation.existing_paths.length === 0) throw new Error("None of the files in this set exist anymore.");
    if (validation.missing_paths.length > 0) alert(`Missing files were not selected:\n- ${validation.missing_paths.join('\n- ')}`);
    const contents = {};
    for (const path of validation.existing_paths) {
      const result = await api.readFile(path, rootToUse);
      contents[path] = result.content;
    }
    // Clear any staged selection before loading new fileset
    stagedPaths.value = [];
    emit('load-set-and-root', {
      rootPath: rootToUse,
      paths: validation.existing_paths,
      contents: contents
    });
    lastLoadedFileSetName.value = fileSet.name;
  } catch (error) {
    alert('Error loading file set: ' + error.message);
    lastLoadedFileSetName.value = null;
  } finally {
    isProcessing.value = false;
    nextTick(() => {
        isLoadingSet.value = false;
    });
  }
};
const deleteFileSet = (name) => { if (confirm(`Are you sure you want to delete the set "${name}"?`)) {
    if (lastLoadedFileSetName.value === name) {
        lastLoadedFileSetName.value = null;
    }
    const newFileSets = props.sessionFileSets.filter(s => s.name !== name);  // Use session-specific file sets
    emit('update-filesets', newFileSets);
} };
onMounted(() => {
  if (props.projectRoot) fetchTree();
  loadSavedLocations();
});
watch(() => props.projectRoot, (newVal, oldVal) => {
  if (newVal && newVal !== oldVal) {
    treeData.value = [];
    fetchTree();
    api.gitIsRepo(newVal).then(result => {
        isGitRepo.value = result.is_repo;
    }).catch(err => {
        console.error("Failed to check git repo status:", err);
        isGitRepo.value = false;
    });
    if (!isLoadingSet.value) {
        lastLoadedFileSetName.value = null;
    }
  }
});

// Refresh tree when session ignore patterns change
watch(() => props.ignorePatterns, (newPatterns, oldPatterns) => {
  // Only refresh if patterns actually changed
  if (props.projectRoot && JSON.stringify(newPatterns) !== JSON.stringify(oldPatterns)) {
    console.log('Ignore patterns changed, refreshing tree...');
    fetchTree();
  }
});

defineExpose({
  openChangeRootModal,
  isRootModalOpen,
    fetchTree,

});
</script>

<style>
.file-explorer-container { display: flex; flex-direction: column; height: 100%; }
.explorer-content { display: flex; flex-direction: column; height: 100%; overflow: hidden; gap: 1rem; }
.panel-group { background-color: #2e3136; border-radius: 8px; padding: 1rem; overflow-y: auto; display: flex; flex-direction: column; flex-shrink: 0; }
.panel-group.project-files-group { overflow-y: auto; }
.panel-group.selected-files-group { overflow-y: auto; max-height: 40%; }
.project-files-group, .selected-files-group { padding-top: 0.5rem; }
.project-files-group {
  border: 2px solid #4a71a3;
  flex-grow: 1;
  flex-shrink: 1;
  min-height: 0;
  padding-bottom: 0.5rem;
}
.selected-files-group { border: 2px solid #8e579e; }
.saved-locations-group { border: 2px solid #38703a; }
.panel-group.saved-filesets-group { max-height: 30%; }
.saved-filesets-group { border: 2px solid #a16207; min-height: 120px; }

.section-title-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.2rem; flex-shrink: 0; }
.title-bar-actions { display: flex; align-items: center; gap: 0.75rem; }

.section-title { margin: 0; color: #e8eaed; font-weight: 500; font-size: 0.9em; }

.text-btn { background: none; border: 1px solid #666; color: #ccc; padding: 2px 8px; border-radius: 4px; cursor: pointer; font-size: 0.8em; }
.text-btn:hover:not(:disabled) { background-color: #444; border-color: #888; color: #fff; }
.text-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.remove-all-btn { border-color: #a44; color: #f99; }
.remove-all-btn:hover:not(:disabled) { background-color: #a44; border-color: #c66; color: #fff; }

.git-btn {
    /* Base styles from text-btn for consistency */
    background: none;
    border: 1px solid #666;
    color: #ccc;
    padding: 2px 8px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.8em;
    transition: background-color 0.2s, border-color 0.2s, color 0.2s;
}
.git-btn:not(:disabled) {
    border-color: #38703a;
    color: #89e051;
}
.git-btn:hover:not(:disabled) {
    background-color: #38703a;
    border-color: #4a8a4f;
    color: white;
}
.git-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.icon-btn { background: none; border: none; color: #9e9e9e; cursor: pointer; font-size: 1.0rem; padding: 2px; border-radius: 4px; }
.icon-btn:hover { background-color: rgba(255, 255, 255, 0.1); color: #fff; }
.loading-text, .empty-text { color: #888; font-style: italic; font-size: 0.9em; padding: 1rem 0.5rem; text-align: center; margin: auto; }
.project-root-display { display: flex; align-items: center; gap: 8px; font-size: 0.9em; background: #333; padding: 6px 10px; border-radius: 4px; margin-bottom: 1rem; flex-shrink: 0; }
.root-path-container { flex: 1 1 auto; min-width: 0; overflow: hidden; }
.root-path-text { color: #ddd; font-family: monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.change-root-btn { flex-shrink: 0; background: #4a71a3; border: 1px solid #5a81b3; color: white; cursor: pointer; border-radius: 3px; padding: 4px 8px; font-weight: 500; }
.change-root-btn:hover { background: #5a81b3; }

.collapsible-header, .collapsible-title { display: flex; align-items: center; gap: 0.5rem; cursor: pointer; flex-grow: 1; min-width: 0; }
.collapsible-header:hover .section-title, .collapsible-title:hover .section-title { color: #fff; }
.collapse-toggle { color: #9aa0a6; font-size: 0.8em; }
.collapsible-content { display: flex; flex-direction: column; overflow: hidden; } /* Added overflow hidden */
.project-files-group > .collapsible-content {
  flex-grow: 1;
  min-height: 0; /* Ensures child flex items can shrink properly */
  overflow-y: auto;
}
.selected-files-group > .collapsible-content { flex-grow: 1; min-height: 0; overflow-y: auto; }
.panel-group .collapsible-header { margin-bottom: 0; padding-bottom: 0.8rem; }
.panel-group .collapsible-content { padding-top: 0.8rem; }
/* Remove top padding from groups that now have collapsible content */
.saved-locations-group .collapsible-content, .saved-filesets-group .collapsible-content { padding-top: 0; overflow-y: auto; }
.saved-locations-group .collapsible-header, .saved-filesets-group .collapsible-header { padding-bottom: 0.8rem; }
.save-set-form { margin-top: 0.8rem; }

.tree-controls { margin-bottom: 0.4rem; flex-shrink: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.filter-bar { display: flex; gap: 0.5rem; }
.search-input-name { flex-grow: 1; min-width: 100px; }
.search-input-ext { flex-grow: 0; flex-shrink: 0; width: 80px; }
.search-input-name, .search-input-ext { box-sizing: border-box; padding: 6px 8px; background: #333; border: 1px solid #555; color: #eee; border-radius: 3px; min-height: 34px; }
.search-input-name:focus, .search-input-ext:focus { border-color: #6d9ce8; outline: none; }

.save-set-form { display: flex; gap: 0.5rem; margin-bottom: 1rem; flex-shrink: 0; }
.save-set-form input { flex-grow: 1; background: #333; border: 1px solid #555; color: #eee; padding: 8px; border-radius: 3px; min-width: 0; }
.save-set-form input:focus { border-color: #6d9ce8; outline: none; }
.save-set-form button { border: 1px solid; color: white; padding: 8px 12px; border-radius: 3px; cursor: pointer; font-weight: 500; }
.save-set-form button:hover:not(:disabled) { filter: brightness(1.2); }
.save-set-form button:disabled { background: #555; border-color: #666; cursor: not-allowed; opacity: 0.7; }
.saved-locations-group .save-set-form button { background: #38703a; border-color: #4a8a4f; }
.saved-filesets-group .save-set-form button { background: #a16207; border-color: #ca8a04; }
.tags-container { display: flex; flex-wrap: wrap; gap: 0.4rem; align-content: flex-start; }
.selected-files-tags { flex-grow: 1; margin-top: 0; }
.item-tag { display: inline-flex; align-items: center; gap: 0.4rem; padding: 5px 5px; border-radius: 15px; font-size: 0.75em; font-weight: 500; cursor: pointer; transition: all 0.2s ease; flex-shrink: 0; height: fit-content; }
@keyframes flash-new-item { 0% { box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.4); } 100% { box-shadow: 0 0 0 0 rgba(255, 255, 255, 0); } }
.item-tag.newly-added { animation: flash-new-item 1s ease-out; }

@keyframes flash-update-item { 0% { box-shadow: 0 0 0 2px rgba(74, 113, 163, 0.7); } 100% { box-shadow: 0 0 0 0 rgba(74, 113, 163, 0); } }
.item-tag.newly-updated { animation: flash-update-item 1s ease-out; }
.tag-update { background: rgba(0, 0, 0, 0.2); border: none; color: #a0c3ef; border-radius: 50%; width: 18px; height: 18px; line-height: 18px; text-align: center; padding: 0; font-size: 0.8em; font-weight: bold; cursor: pointer; transition: all 0.2s; margin-left: 4px; order: 1; }
.tag-update:hover { background: #4a71a3; color: #fff; }

.location-tag { background-color: #314b6e; border: 1px solid #4a71a3; color: #d1e3ff; }
.location-tag:hover { background-color: #4a71a3; color: #fff; }
.fileset-tag { background-color: #5c3566; border: 1px solid #8e579e; color: #f3d9ff; }
.fileset-tag:hover { background-color: #8e579e; color: #fff; }
.selected-file-tag { border-width: 1px; border-style: solid; cursor: pointer; }
.tag-name { white-space: nowrap; order: 0; }
.tag-delete { background: rgba(0, 0, 0, 0.2); border: none; color: rgba(255, 255, 255, 0.6); border-radius: 50%; width: 18px; height: 18px; line-height: 18px; text-align: center; padding: 0; font-size: 0.8em; font-weight: bold; cursor: pointer; transition: all 0.2s; margin-left: auto; order: 2; }
.tag-delete:hover { background: #e57373; color: #fff; }
.root-modal-overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0, 0, 0, 0.7); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.root-modal-content { background: #282a2d; padding: 2rem; border-radius: 8px; border: 1px solid #444; width: 90%; max-width: 600px; display: flex; flex-direction: column; gap: 1rem; }
.root-modal-content input.path-input { width: 100%; padding: 0.5rem; background-color: #202124; border: 1px solid #555; color: #eee; border-radius: 4px; box-sizing: border-box; }
.save-path-section { 
  display: flex; 
  gap: 0.5rem; 
  padding: 0.75rem; 
  background: #1e2124; 
  border-radius: 4px; 
  border: 1px solid #444;
}
.save-path-section .tag-input {
  flex: 1;
  padding: 0.5rem;
  background-color: #202124;
  border: 1px solid #555;
  color: #eee;
  border-radius: 4px;
  box-sizing: border-box;
}
.save-path-section .save-path-btn {
  padding: 0.5rem 1rem;
  background-color: #38703a;
  border: none;
  color: white;
  font-weight: 500;
  border-radius: 4px;
  cursor: pointer;
  white-space: nowrap;
}
.save-path-section .save-path-btn:hover:not(:disabled) {
  background-color: #4a8f4d;
}
.save-path-section .save-path-btn:disabled {
  background: #555;
  cursor: not-allowed;
  opacity: 0.6;
}
.modal-actions { display: flex; gap: 1rem; margin-top: 0.5rem; }
.modal-actions button { flex-grow: 1; padding: 0.7rem; background-color: #4a71a3; border: none; color: white; font-weight: bold; border-radius: 4px; cursor: pointer; }
.modal-actions button:disabled { background: #555; cursor: not-allowed; }
.modal-actions .cancel-btn { background-color: #555; }
.modal-actions .primary-btn { background-color: #4a71a3; }
.modal-actions .primary-btn:hover:not(:disabled) { background-color: #5a81b3; }
.error-text { color: #ff8e8e; margin-top: 1rem; }
.saved-locations-in-modal { border: 1px dashed #555; border-radius: 4px; padding: 0.75rem; display: flex; flex-direction: column; gap: 0.5rem; background: #1e2124; }
.modal-label { font-size: 0.9em; color: #aaa; margin-bottom: 0.25rem; font-weight: 500; }

.tree-container, .search-results-container { flex-grow: 1; overflow-y: auto; min-height: 50px; }
.search-result-item { display: flex; align-items: center; gap: 0.5rem; padding: 4px; border-radius: 4px; cursor: pointer; }
.search-result-item:hover { background-color: #3c4043; }
.search-result-info { display: flex; flex-direction: column; min-width: 0; }
.search-result-info .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #e8eaed; }
.search-result-info .path { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 0.8em; color: #9aa0a6; }
.checkbox { cursor: pointer; flex-shrink: 0; }
.icon { width: 1.2rem; text-align: center; flex-shrink: 0; }

/* Styles for no project content */
.no-project-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 2rem;
  text-align: center;
  color: #ccc;
}

.start-session-btn {
  margin-top: 1rem;
  padding: 0.7rem 1.5rem;
  background-color: #4a71a3;
  border: none;
  color: white;
  font-weight: bold;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1rem;
}

.start-session-btn:hover {
  background-color: #5a8ac3;
}

.settings-hint {
  font-size: 0.75rem;
  color: #9aa0a6;
  margin: 0;
  padding: 4px 8px;
  background: rgba(154, 160, 166, 0.1);
  border-radius: 4px;
  white-space: nowrap;
}

.explorer-actions-footer {
  display: flex;
  gap: 0.5rem;
  padding: 0.25rem 0 0 0;
  border-top: 1px solid #444;
  align-items: center;
}

.file-explorer-action-btn {
  flex-grow: 1;
  padding: 5px 10px;
  border: 1px solid transparent;
  border-radius: 4px;
  color: white !important;
  cursor: pointer;
  transition: background-color 0.2s;
  font-size: 0.82em;
  opacity: 1 !important;
  filter: none !important;
}

.file-explorer-action-btn:disabled {
  cursor: not-allowed;
}

.file-explorer-action-btn.add-btn {
  background-color: #38703a !important;
  border-color: #4a8a4f !important;
}
.file-explorer-action-btn.add-btn:hover:not(:disabled) {
  background-color: #4a8a4f;
}

.file-explorer-action-btn.add-btn:disabled {
  background-color: #555 !important;
  border-color: #666 !important;
  color: #999 !important;
}

.file-explorer-action-btn.hide-btn {
  background-color: #a16207 !important;
  border-color: #ca8a04 !important;
}
.file-explorer-action-btn.hide-btn:hover:not(:disabled) {
  background-color: #b9791c;
}

.file-explorer-action-btn.hide-btn:disabled {
  background-color: #555 !important;
  border-color: #666 !important;
  color: #999 !important;
}

.file-explorer-action-btn.delete-btn {
  background-color: #b73a3a !important;
  border-color: #c74a4a !important;
}
.file-explorer-action-btn.delete-btn:hover:not(:disabled) {
  background-color: #c74a4a;
}

.file-explorer-action-btn.delete-btn:disabled {
  background-color: #555 !important;
  border-color: #666 !important;
  color: #999 !important;
}

.file-explorer-action-btn.view-btn {
    flex-grow: 0;
    padding: 2px;
    font-size: 1.1rem;
    color: #9e9e9e;
    background-color: transparent;
}
.file-explorer-action-btn.view-btn:hover:not(:disabled) {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.file-explorer-action-btn.view-btn:disabled {
  opacity: 0.5;
}
</style>
