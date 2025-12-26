<template>
  <div class="git-branch-panel">
    <div class="panel-header">
      <h4>Branch Management</h4>
      <div class="header-actions">
        <button
          @click="showCreateBranch = true"
          class="action-btn primary"
          title="Create new branch"
        >
          + New Branch
        </button>
        <button
          @click="refreshBranches"
          :disabled="isLoading"
          class="action-btn"
          title="Refresh branches"
        >
          ↻
        </button>
      </div>
    </div>

    <div v-if="error" class="error-message">{{ error }}</div>
    <div v-if="successMessage" class="success-message">{{ successMessage }}</div>

    <!-- Create Branch Modal -->
    <div v-if="showCreateBranch" class="modal-overlay" @click.self="closeCreateBranch">
      <div class="modal-content">
        <div class="modal-header">
          <h5>Create New Branch</h5>
          <button @click="closeCreateBranch" class="close-btn">&times;</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label for="new-branch-name">Branch Name *</label>
            <input
              id="new-branch-name"
              v-model="newBranchName"
              placeholder="feature/new-feature"
              @keyup.enter="createNewBranch"
            />
            <small class="help-text">Use lowercase, hyphens, and numbers only</small>
          </div>
          <div class="form-group">
            <label for="base-branch">Base Branch</label>
            <select id="base-branch" v-model="baseBranch">
              <option value="">Current branch</option>
              <option
                v-for="branch in localBranches"
                :key="branch.name"
                :value="branch.name"
                :disabled="branch.is_current"
              >
                {{ branch.name }} {{ branch.is_current ? '(current)' : '' }}
              </option>
            </select>
          </div>
          <div class="modal-actions">
            <button
              @click="createNewBranch"
              :disabled="!canCreateBranch || isCreatingBranch"
              class="action-btn primary"
            >
              {{ isCreatingBranch ? 'Creating...' : 'Create Branch' }}
            </button>
            <button @click="closeCreateBranch" class="action-btn secondary">Cancel</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Branch List -->
    <div v-if="isLoading" class="loading-indicator">
      <div class="spinner"></div>
      Loading branches...
    </div>

    <div class="branch-sections">
  <!-- Current Branch -->
  <div v-if="currentBranch" class="current-branch-section">
    <h5>Current Branch</h5>
    <div class="current-branch-card">
      <div class="branch-info">
        <span class="branch-name current">{{ currentBranch }}</span>
        <span class="branch-indicator">✓ Current</span>
      </div>
      <div class="branch-actions">
        <button
          @click="copyBranchName(currentBranch)"
          class="action-btn small"
          title="Copy branch name"
        >
          📋
        </button>
      </div>
    </div>
  </div>

  <!-- Local Branches -->
  <div v-if="localBranches.length > 0" class="branch-section">
    <h5 @click="isLocalCollapsed = !isLocalCollapsed" class="collapsible-header">
      <span>Local Branches ({{ localBranches.length }})</span>
      <span class="collapse-icon">{{ isLocalCollapsed ? '▶' : '▼' }}</span>
    </h5>
    <div v-show="!isLocalCollapsed" class="branch-list">
      <div
        v-for="branch in localBranches"
        :key="branch.name"
        class="branch-item"
        :class="{ current: branch.is_current }"
      >
        <div class="branch-info">
          <span class="branch-name">{{ branch.name }}</span>
          <span v-if="branch.is_current" class="branch-indicator">current</span>
        </div>
        <div class="branch-actions">
          <button
            v-if="!branch.is_current"
            @click="switchToBranch(branch.name)"
            class="action-btn small primary"
            title="Switch to this branch"
          >
            Switch
          </button>
          <button
            v-if="!branch.is_current && branch.name !== 'main' && branch.name !== 'master'"
            @click="confirmDeleteBranch(branch.name)"
            class="action-btn small danger"
            title="Delete this branch"
          >
            Delete
          </button>
          <button
            @click="copyBranchName(branch.name)"
            class="action-btn small"
            title="Copy branch name"
          >
            📋
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- Remote Branches - ADD THIS NEW SECTION -->
  <div v-if="remoteBranches.length > 0" class="branch-section">
    <h5 @click="isRemoteCollapsed = !isRemoteCollapsed" class="collapsible-header">
      <span>Remote Branches ({{ remoteBranches.length }})</span>
      <span class="collapse-icon">{{ isRemoteCollapsed ? '▶' : '▼' }}</span>
    </h5>
    <div v-show="!isRemoteCollapsed" class="branch-list">
      <div
        v-for="branch in remoteBranches"
        :key="branch.name"
        class="branch-item remote"
      >
        <div class="branch-info">
          <span class="branch-name">{{ branch.name.replace('remotes/', '') }}</span>
          <span class="branch-indicator">remote</span>
        </div>
        <div class="branch-actions">
          <button
            @click="createTrackingBranch(branch.name)"
            class="action-btn small primary"
            title="Create local tracking branch"
          >
            Track
          </button>
          <button
            @click="copyBranchName(branch.name)"
            class="action-btn small"
            title="Copy branch name"
          >
            📋
          </button>
        </div>
      </div>
    </div>
  </div>

  <div v-if="totalBranches === 0" class="no-branches">
    No branches found in this repository.
  </div>
</div>

    <!-- Branch Operations Info -->
    <div class="operations-info">
      <h5>Quick Actions</h5>
      <div class="quick-actions">
        <button
          @click="createBranchFromCurrent"
          class="quick-action-btn"
          title="Create branch from current"
        >
          + From Current
        </button>
        <button
          @click="fetchRemoteBranches"
          class="quick-action-btn"
          title="Fetch remote branches"
        >
          🔄 Fetch
        </button>
        <button
          @click="showAllBranches = !showAllBranches"
          class="quick-action-btn"
          :title="showAllBranches ? 'Show important branches only' : 'Show all branches'"
        >
          {{ showAllBranches ? '📋 Filtered' : '📂 All' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import * as api from '../../services/api.js';

const props = defineProps({
  projectRoot: { type: String, required: true }
});

const emit = defineEmits(['branchSwitched', 'error', 'info']);

// Reactive state
const branches = ref([]);
const isLoading = ref(false);
const error = ref('');
const successMessage = ref('');
const showCreateBranch = ref(false);
const newBranchName = ref('');
const baseBranch = ref('');
const isCreatingBranch = ref(false);
const showAllBranches = ref(false);
const isLocalCollapsed = ref(false);
const isRemoteCollapsed = ref(false);

// Computed properties
const currentBranch = computed(() => {
  return branches.value.current || '';
});

// REPLACE these computed properties:
const localBranches = computed(() => {
  const allBranches = branches.value.branches || [];
  return allBranches.filter(branch => !branch.is_remote);
});

const remoteBranches = computed(() => {
  const allBranches = branches.value.branches || [];
  return allBranches.filter(branch => branch.is_remote);
});

const totalBranches = computed(() => {
  return (branches.value.branches || []).length;
});

const canCreateBranch = computed(() => {
  return newBranchName.value.trim().length > 0 &&
         /^[a-z0-9\-_\/]+$/.test(newBranchName.value.trim());
});

// Methods
const isImportantBranch = (branchName) => {
  const importantPatterns = [
    'main', 'master', 'develop', 'release/', 'feature/', 'hotfix/', 'bugfix/'
  ];
  return importantPatterns.some(pattern => branchName.includes(pattern));
};

const loadBranches = async () => {
  isLoading.value = true;
  error.value = '';
  try {
    const result = await api.gitGetBranches(props.projectRoot);
    branches.value = result;
  } catch (err) {
    error.value = `Failed to load branches: ${err.message}`;
    emit('error', err);
  } finally {
    isLoading.value = false;
  }
};

const refreshBranches = async () => {
  await loadBranches();
  successMessage.value = 'Branches refreshed';
  setTimeout(() => { successMessage.value = ''; }, 3000);
};

const switchToBranch = async (branchName) => {
  try {
    const result = await api.gitSwitchBranch(props.projectRoot, branchName);
    if (result.success) {
      successMessage.value = `Switched to branch '${branchName}'`;
      await loadBranches();
      emit('branchSwitched', branchName);
      setTimeout(() => { successMessage.value = ''; }, 3000);
    } else {
      throw new Error(result.message);
    }
  } catch (err) {
    error.value = `Failed to switch branch: ${err.message}`;
    emit('error', err);
  }
};

const createNewBranch = async () => {
  if (!canCreateBranch.value || isCreatingBranch.value) return;

  isCreatingBranch.value = true;
  try {
    const branchToCreate = newBranchName.value.trim();
    const createNew = true; // Always create new branch

    const result = await api.gitSwitchBranch(
      props.projectRoot,
      branchToCreate,
      createNew
    );

    if (result.success) {
      successMessage.value = `Branch '${branchToCreate}' created successfully`;
      closeCreateBranch();
      await loadBranches();
      emit('info', `Branch '${branchToCreate}' created`);
    } else {
      throw new Error(result.message);
    }
  } catch (err) {
    error.value = `Failed to create branch: ${err.message}`;
    emit('error', err);
  } finally {
    isCreatingBranch.value = false;
  }
};

const createBranchFromCurrent = () => {
  newBranchName.value = `feature/${currentBranch.value}-feature`;
  baseBranch.value = '';
  showCreateBranch.value = true;
};

const createTrackingBranch = async (remoteBranchName) => {
  const localName = remoteBranchName.replace('remotes/', '').split('/').slice(1).join('/');
  try {
    const result = await api.gitSwitchBranch(props.projectRoot, localName, true);
    if (result.success) {
      successMessage.value = `Tracking branch '${localName}' created`;
      await loadBranches();
    } else {
      throw new Error(result.message);
    }
  } catch (err) {
    error.value = `Failed to create tracking branch: ${err.message}`;
  }
};

const confirmDeleteBranch = (branchName) => {
  if (confirm(`Are you sure you want to delete branch '${branchName}'?`)) {
    deleteBranch(branchName);
  }
};

const deleteBranch = async (branchName) => {
    try {
        const result = await api.gitDeleteBranch(props.projectRoot, branchName, false);
        if (result.success) {
            successMessage.value = `Branch '${branchName}' deleted successfully`;
            await loadBranches();
            emit('info', `Branch '${branchName}' deleted`);
        } else {
            throw new Error(result.message || result.error);
        }
    } catch (err) {
        error.value = `Failed to delete branch: ${err.message}`;
        emit('error', err);
    }
};

const fetchRemoteBranches = async () => {
    try {
        const result = await api.gitFetchRemote(props.projectRoot);
        if (result.success) {
            successMessage.value = 'Remote branches fetched successfully';
            await loadBranches();
            emit('info', 'Remote branches updated');
        } else {
            throw new Error(result.message || result.error);
        }
    } catch (err) {
        error.value = `Failed to fetch remote branches: ${err.message}`;
        emit('error', err);
    }
};

const copyBranchName = async (branchName) => {
  try {
    await navigator.clipboard.writeText(branchName);
    successMessage.value = `Copied: ${branchName}`;
    setTimeout(() => { successMessage.value = ''; }, 2000);
  } catch (err) {
    // Fallback for older browsers
    const textArea = document.createElement('textarea');
    textArea.value = branchName;
    document.body.appendChild(textArea);
    textArea.select();
    document.execCommand('copy');
    document.body.removeChild(textArea);
    successMessage.value = `Copied: ${branchName}`;
    setTimeout(() => { successMessage.value = ''; }, 2000);
  }
};



const closeCreateBranch = () => {
  showCreateBranch.value = false;
  newBranchName.value = '';
  baseBranch.value = '';
};

// Lifecycle
onMounted(() => {
  loadBranches();
});
</script>

<style scoped>
.git-branch-panel {
    padding-bottom: 3rem; /* Add space for bottom buttons */
    position: relative;
}

.operations-info {
    position: sticky;
    bottom: 0;
    background: #2e3136;
    padding: 1rem 0;
    margin-top: 1rem;
    border-top: 1px solid #444;
}

.quick-actions {
    display: flex;
    gap: 0.5rem;
    justify-content: center;
    flex-wrap: wrap;
}

.quick-action-btn {
    padding: 0.5rem 1rem;
    background: #3c4043;
    border: 1px solid #555;
    color: #e8eaed;
    border-radius: 4px;
    cursor: pointer;
    white-space: nowrap;
    min-width: 100px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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

.branch-sections {
  flex: 1;
  overflow-y: auto;
}

.branch-section {
  margin-bottom: 1rem;
}

.branch-section h5 {
  margin: 0 0 0.5rem 0;
  color: #b0bec5;
  font-size: 0.9em;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.collapsible-header {
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.collapse-icon {
  font-size: 0.8em;
}

.branch-list {
  border: 1px solid #444;
  border-radius: 6px;
}

.branch-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 1rem;
  border-bottom: 1px solid #333;
  transition: background-color 0.2s ease;
}

.branch-item:last-child {
  border-bottom: none;
}

.branch-item:hover {
  background-color: #3c4043;
}

.branch-item.current {
  background-color: #2d4d5f;
}

.branch-item.remote {
  opacity: 0.8;
}

.branch-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.branch-name {
  font-family: 'Fira Code', monospace;
  font-weight: 500;
  color: #e8eaed;
}

.branch-name.current {
  color: #4a90e2;
  font-weight: bold;
}

.branch-indicator {
  font-size: 0.8em;
  padding: 0.2rem 0.5rem;
  background-color: #444;
  border-radius: 12px;
  color: #b0bec5;
}

.branch-actions {
  display: flex;
  gap: 0.5rem;
}

.action-btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
  transition: all 0.2s ease;
}

.action-btn.small {
  padding: 0.25rem 0.5rem;
  font-size: 0.8em;
}

.action-btn.primary {
  background-color: #28a745;
  color: white;
}

.action-btn.primary:hover:not(:disabled) {
  background-color: #34ce57;
}

.action-btn.danger {
  background-color: #dc3545;
  color: white;
}

.action-btn.danger:hover:not(:disabled) {
  background-color: #e74c3c;
}

.action-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Modal Styles */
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
  z-index: 1000;
}

.modal-content {
  background-color: #2e3136;
  padding: 1.5rem;
  border-radius: 8px;
  border: 1px solid #4a71a3;
  width: 90%;
  max-width: 500px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.modal-header h5 {
  margin: 0;
  color: #e8eaed;
}

.close-btn {
  background: none;
  border: none;
  color: #ccc;
  font-size: 1.5rem;
  cursor: pointer;
  line-height: 1;
}

.form-group {
  margin-bottom: 1rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  color: #b0bec5;
  font-weight: 500;
}

input, select {
  width: 100%;
  background-color: #1e2124;
  border: 1px solid #555;
  border-radius: 4px;
  padding: 0.75rem;
  color: #e8eaed;
  font-family: inherit;
}

input:focus, select:focus {
  outline: none;
  border-color: #8ab4f8;
}

.help-text {
  color: #9e9e9e;
  font-size: 0.8em;
  margin-top: 0.25rem;
}

.modal-actions {
  display: flex;
  gap: 0.75rem;
  justify-content: flex-end;
  margin-top: 1.5rem;
}

.operations-info {
  border-top: 1px solid #444;
  padding-top: 1rem;
  margin-top: auto;
}

.operations-info h5 {
  margin: 0 0 0.75rem 0;
  color: #b0bec5;
  font-size: 0.9em;
}

.quick-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.quick-action-btn {
  background-color: #3c4043;
  border: 1px solid #555;
  color: #e8eaed;
  padding: 0.5rem 0.75rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8em;
  transition: all 0.2s ease;
}

.quick-action-btn:hover {
  background-color: #4a71a3;
  border-color: #8ab4f8;
}

.loading-indicator {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  justify-content: center;
  padding: 2rem;
  color: #9e9e9e;
}

.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid transparent;
  border-top: 2px solid currentColor;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.no-branches {
  text-align: center;
  padding: 3rem;
  color: #9e9e9e;
  font-style: italic;
}

.error-message {
  background-color: #dc3545;
  color: white;
  padding: 0.75rem;
  border-radius: 4px;
}

.success-message {
  background-color: #28a745;
  color: white;
  padding: 0.75rem;
  border-radius: 4px;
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

  .branch-item {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .branch-actions {
    justify-content: flex-end;
  }

  .quick-actions {
    justify-content: center;
  }

  .modal-content {
    width: 95%;
    margin: 1rem;
  }
}.quick-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  justify-content: center;
}

.quick-action-btn {
  background-color: #3c4043;
  border: 1px solid #555;
  color: #e8eaed;
  padding: 0.5rem 0.75rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8em;
  transition: all 0.2s ease;
  white-space: nowrap;
  min-width: auto;
  flex-shrink: 0;
}

/* Ensure branch actions don't truncate */
.branch-actions {
  display: flex;
  gap: 0.5rem;
  flex-shrink: 0;
}

.branch-actions .action-btn.small {
  padding: 0.3rem 0.6rem;
  font-size: 0.75em;
  white-space: nowrap;
}

/* Responsive improvements */
@media (max-width: 768px) {
  .quick-actions {
    justify-content: flex-start;
  }

  .quick-action-btn {
    flex: 1;
    min-width: 120px;
    text-align: center;
  }

  .branch-item {
    flex-direction: column;
    align-items: stretch;
    gap: 0.5rem;
  }

  .branch-actions {
    justify-content: flex-end;
    flex-wrap: wrap;
  }
}

</style>