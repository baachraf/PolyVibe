<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h3>Version Control</h3>
        <div class="header-info">
          <span v-if="currentBranch" class="branch-info">
            Branch: <strong>{{ currentBranch }}</strong>
          </span>
          <span v-if="repoInfo.is_repo" class="repo-status">
            ✓ Git Repository
          </span>
          <span v-else class="repo-status error">
            ✗ Not a Git Repository
          </span>
        </div>
        <button @click="$emit('close')" class="close-btn">&times;</button>
      </div>

      <div class="modal-body">
        <!-- Repository Setup for Non-Git Projects -->
        <div v-if="!repoInfo.is_repo && isVisible" class="repo-setup">
          <div class="setup-content">
            <h4>Initialize Git Repository</h4>
            <p>This project is not under version control. Would you like to initialize a Git repository?</p>
            <div class="setup-actions">
              <button @click="initializeRepo" class="action-btn primary">
                Initialize Git Repository
              </button>
              <button @click="$emit('close')" class="action-btn secondary">
                Cancel
              </button>
            </div>
          </div>
        </div>

        <!-- Main Git Interface for Git Repositories -->
        <div v-else-if="repoInfo.is_repo" class="git-interface">
          <div class="tabs">
            <button
              v-for="tab in tabs"
              :key="tab.id"
              :class="{ active: activeTab === tab.id }"
              @click="activeTab = tab.id"
              class="tab-btn"
            >
              {{ tab.label }}
              <span v-if="tab.badge" class="tab-badge">{{ tab.badge }}</span>
            </button>
          </div>

          <div class="tab-content">
            <!-- Changes Tab -->
            <div v-if="activeTab === 'changes'" class="changes-tab">
              <div class="changes-layout">
                <div class="status-panel">
                  <GitStatusPanel
                    :project-root="projectRoot"
                    @file-selected="handleFileSelected"
                    @status-updated="handleStatusUpdated"
                  />
                </div>
                <div class="diff-panel">
                  <GitDiffViewer
                    :project-root="projectRoot"
                    :current-file="selectedFile"
                    :file-list="allChangedFiles"
                    :is-staged="isCurrentFileStaged"
                    @file-change="handleFileChange"
                  />
                </div>
              </div>
            </div>

            <!-- Commit Tab -->
            <div v-if="activeTab === 'commit'" class="commit-tab">
              <GitCommitPanel
                :project-root="projectRoot"
                :staged-files="stagedFiles"
                @commit-created="handleCommitCreated"
                @error="handleError"
              />
            </div>

            <!-- Branches Tab -->
            <div v-if="activeTab === 'branches'" class="branches-tab">
              <GitBranchPanel
                :project-root="projectRoot"
                @branch-switched="handleBranchSwitched"
                @error="handleError"
                @info="handleInfo"
              />
            </div>

            <!-- History Tab -->
            <div v-if="activeTab === 'history'" class="history-tab">
              <div class="history-layout">
                <div class="history-graph">
                  <h4>Commit History</h4>
                  <div v-if="isLoadingHistory" class="loading-indicator">
                    Loading history...
                  </div>
                  <div v-else-if="commitHistory.length === 0" class="no-history">
                    No commit history found.
                  </div>
                  <div v-else class="commit-list">
                    <div
                      v-for="commit in commitHistory"
                      :key="commit.hash"
                      class="commit-item"
                      :class="{ selected: selectedCommit === commit.hash }"
                      @click="selectCommit(commit)"
                    >
                      <div class="commit-graph">
                        <div class="commit-node"></div>
                        <div class="commit-line" v-if="!commit.isFirst"></div>
                      </div>
                      <div class="commit-details">
                        <div class="commit-message">
                          {{ truncateMessage(commit.message) }}
                        </div>
                        <div class="commit-meta">
                          <span class="commit-author">{{ commit.author }}</span>
                          <span class="commit-date">{{ formatDate(commit.date) }}</span>
                          <span class="commit-hash">{{ commit.hash.substring(0, 7) }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="commit-detail">
                  <div v-if="selectedCommit" class="commit-detail-content">
                    <h5>Commit Details</h5>
                    <div class="commit-info">
                      <div class="info-row">
                        <label>Hash:</label>
                        <span class="commit-hash-full">{{ selectedCommit.hash }}</span>
                        <button @click="copyHash(selectedCommit.hash)" class="copy-btn">📋</button>
                      </div>
                      <div class="info-row">
                        <label>Author:</label>
                        <span>{{ selectedCommit.author }} &lt;{{ selectedCommit.email }}&gt;</span>
                      </div>
                      <div class="info-row">
                        <label>Date:</label>
                        <span>{{ formatFullDate(selectedCommit.date) }}</span>
                      </div>
                    </div>
                    <div class="commit-message-full">
                      <h6>Commit Message</h6>
                      <pre>{{ selectedCommit.message }}</pre>
                      <pre v-if="selectedCommit.body" class="commit-body">{{ selectedCommit.body }}</pre>
                    </div>
                    <div class="commit-actions">
                      <button
                        @click="viewCommitDiff(selectedCommit.hash)"
                        class="action-btn"
                      >
                        View Changes
                      </button>
                      <button
                        @click="checkoutCommit(selectedCommit.hash)"
                        class="action-btn secondary"
                      >
                        Checkout
                      </button>
                    </div>
                  </div>
                  <div v-else class="select-commit-prompt">
                    <p>Select a commit to view details</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Commit Diff Modal -->
    <div v-if="showCommitDiffModal" class="modal-overlay" @click.self="showCommitDiffModal = false">
      <div class="modal-content diff-modal-content">
        <div class="modal-header">
          <h3>Diff for commit {{ diffCommitHash.substring(0, 7) }}</h3>
          <button @click="showCommitDiffModal = false" class="close-btn">&times;</button>
        </div>
        <div class="modal-body">
                <CommitDiffViewer
                  :project-root="projectRoot"
                  :files="commitDiffFiles"
                />        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import * as api from '../services/api.js';

// Import the new Git components
import GitStatusPanel from './git/GitStatusPanel.vue';
import GitCommitPanel from './git/GitCommitPanel.vue';
import GitBranchPanel from './git/GitBranchPanel.vue';
import GitDiffViewer from './git/GitDiffViewer.vue';
import CommitDiffViewer from './git/CommitDiffViewer.vue';

const props = defineProps({
  projectRoot: { type: String, required: true },
  isVisible: { type: Boolean, default: false },
});

defineEmits(['close']);

// Reactive state
const activeTab = ref('changes');
const repoInfo = ref({ is_repo: false });
const gitStatus = ref({ staged: [], unstaged: [], untracked: [] });
const commitHistory = ref([]);
const selectedCommit = ref(null);
const selectedFile = ref(null);
const isLoadingHistory = ref(false);
const error = ref('');
const commitDiffFiles = ref([]);
const showCommitDiffModal = ref(false);
const diffCommitHash = ref('');

// Computed properties
const tabs = computed(() => [
  {
    id: 'changes',
    label: 'Changes',
    badge: totalChangedFiles.value > 0 ? totalChangedFiles.value : null
  },
  {
    id: 'commit',
    label: 'Commit',
    badge: stagedFiles.value.length > 0 ? stagedFiles.value.length : null
  },
  { id: 'branches', label: 'Branches' },
  { id: 'history', label: 'History' },
]);

const stagedFiles = computed(() => gitStatus.value.staged || []);
const unstagedFiles = computed(() => gitStatus.value.unstaged || []);
const untrackedFiles = computed(() => gitStatus.value.untracked || []);
const totalChangedFiles = computed(() =>
  stagedFiles.value.length + unstagedFiles.value.length + untrackedFiles.value.length
);

const isCurrentFileStaged = computed(() => {
  if (!selectedFile.value) {
    return false;
  }
  return stagedFiles.value.some(f => f.path === selectedFile.value);
});

const allChangedFiles = computed(() => [
  ...stagedFiles.value,
  ...unstagedFiles.value,
  ...untrackedFiles.value,
]);

const currentBranch = computed(() => {
  // This would need to be set from the branch panel or status
  return 'main'; // Placeholder - would need real implementation
});

// Methods
const checkRepoStatus = async () => {
  try {
    const result = await api.gitIsRepo(props.projectRoot);
    repoInfo.value = result;
  } catch (err) {
    console.error('Error checking repo status:', err);
    repoInfo.value = { is_repo: false };
  }
};

const loadGitStatus = async () => {
  try {
    const result = await api.gitStatus(props.projectRoot);
    gitStatus.value = result;
  } catch (err) {
    console.error('Error loading Git status:', err);
  }
};

const loadCommitHistory = async () => {
  if (activeTab.value !== 'history') return;

  isLoadingHistory.value = true;
  try {
    const result = await api.gitLog(props.projectRoot, 50);
    commitHistory.value = result.commits || [];

    // Add first commit flag for graph display
    if (commitHistory.value.length > 0) {
      commitHistory.value[commitHistory.value.length - 1].isFirst = true;
    }
  } catch (err) {
    console.error('Error loading commit history:', err);
    error.value = `Failed to load commit history: ${err.message}`;
  } finally {
    isLoadingHistory.value = false;
  }
};

const initializeRepo = async () => {
  try {
    const result = await api.gitInitRepo(props.projectRoot);
    if (result.success) {
      // Refresh the repository status after initialization
      await checkRepoStatus();
      successMessage.value = 'Git repository initialized successfully';
      // Optionally switch to changes tab to show the new repo state
      activeTab.value = 'changes';
    } else {
      throw new Error(result.message || result.error);
    }
  } catch (err) {
    error.value = `Failed to initialize repository: ${err.message}`;
  }
};

const handleFileSelected = (filePath) => {
  console.log('File selected in GitControlModal:', filePath);
  selectedFile.value = filePath;
};

const handleFileChange = (filePath) => {
  selectedFile.value = filePath;
};

const handleStatusUpdated = (newStatus) => {
  gitStatus.value = newStatus;
};

const handleCommitCreated = () => {
  // Refresh status and history after commit
  loadGitStatus();
  if (activeTab.value === 'history') {
    loadCommitHistory();
  }
  // Switch to history tab to show the new commit
  activeTab.value = 'history';
};

const handleBranchSwitched = (branchName) => {
  // Refresh status after branch switch
  loadGitStatus();
  // Show success message or update UI accordingly
  console.log(`Switched to branch: ${branchName}`);
};

const handleError = (errorMessage) => {
  error.value = errorMessage;
};

const handleInfo = (infoMessage) => {
  console.log('Git info:', infoMessage);
};

const selectCommit = (commit) => {
  selectedCommit.value = commit;
};

const truncateMessage = (message, length = 60) => {
  if (!message) return '';
  if (message.length <= length) return message;
  return message.substring(0, length) + '...';
};

const formatDate = (dateString) => {
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString();
  } catch {
    return dateString;
  }
};

const formatFullDate = (dateString) => {
  try {
    const date = new Date(dateString);
    return date.toLocaleString();
  } catch {
    return dateString;
  }
};

const copyHash = async (hash) => {
  try {
    await navigator.clipboard.writeText(hash);
    // Show temporary feedback
    const btn = event?.target;
    if (btn) {
      const originalText = btn.textContent;
      btn.textContent = '✓';
      setTimeout(() => { btn.textContent = originalText; }, 2000);
    }
  } catch (err) {
    // Fallback
    const textArea = document.createElement('textarea');
    textArea.value = hash;
    document.body.appendChild(textArea);
    textArea.select();
    document.execCommand('copy');
    document.body.removeChild(textArea);
  }
};

const viewCommitDiff = async (commitHash) => {
  try {
    const result = await api.gitGetCommitDiff(props.projectRoot, commitHash);
    if (result.success) {
      commitDiffFiles.value = result.files;
      diffCommitHash.value = commitHash;
      showCommitDiffModal.value = true;
    } else {
      throw new Error(result.error || 'Failed to load commit diff');
    }
  } catch (err) {
    error.value = `Failed to load commit diff: ${err.message}`;
  }
};

const checkoutCommit = (commitHash) => {
  // This would require a new API endpoint for commit checkout
  error.value = 'Commit checkout functionality requires additional implementation.';
};

// Watchers
watch(() => props.isVisible, (newValue) => {
  if (newValue) {
    checkRepoStatus();
    loadGitStatus();
  }
});

watch(() => activeTab.value, (newTab) => {
  if (newTab === 'history') {
    loadCommitHistory();
  }
});

watch(() => props.projectRoot, (newRoot) => {
  if (newRoot && props.isVisible) {
    checkRepoStatus();
    loadGitStatus();
  }
});

// Lifecycle
onMounted(() => {
  if (props.isVisible) {
    checkRepoStatus();
    loadGitStatus();
  }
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
  z-index: 4000;
}

.modal-content {
  background-color: #2e3136;
  padding: 0;
  border-radius: 8px;
  border: 1px solid #4a71a3;
  width: 95%;
  max-width: 1400px;
  height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 5px 15px rgba(0,0,0,0.5);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #444;
  background-color: #2a2d32;
}

.modal-header h3 {
  margin: 0;
  color: #e8eaed;
}

.header-info {
  display: flex;
  gap: 1.5rem;
  align-items: center;
  font-size: 0.9em;
}

.branch-info {
  color: #b0bec5;
}

.repo-status {
  padding: 0.3rem 0.6rem;
  border-radius: 4px;
  font-size: 0.8em;
  font-weight: 500;
}

.repo-status:not(.error) {
  background-color: #28a745;
  color: white;
}

.repo-status.error {
  background-color: #dc3545;
  color: white;
}

.close-btn {
  background: none;
  border: none;
  color: #ccc;
  font-size: 1.8rem;
  cursor: pointer;
  line-height: 1;
  padding: 0 0.25rem;
}

.modal-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Repository Setup Styles */
.repo-setup {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
}

.setup-content {
  text-align: center;
  max-width: 400px;
}

.setup-content h4 {
  margin-bottom: 1rem;
  color: #e8eaed;
}

.setup-content p {
  color: #b0bec5;
  margin-bottom: 2rem;
  line-height: 1.5;
}

.setup-actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

/* Git Interface Styles */
.git-interface {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.tabs {
  display: flex;
  background-color: #2a2d32;
  border-bottom: 1px solid #444;
}

.tab-btn {
  background: none;
  border: none;
  color: #9e9e9e;
  padding: 1rem 1.5rem;
  cursor: pointer;
  font-size: 1em;
  border-bottom: 3px solid transparent;
  position: relative;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.tab-btn.active {
  color: #e8eaed;
  border-bottom-color: #8ab4f8;
}

.tab-btn:hover:not(.active) {
  color: #fff;
  background-color: #3c4043;
}

.tab-badge {
  background-color: #dc3545;
  color: white;
  border-radius: 10px;
  padding: 0.2rem 0.5rem;
  font-size: 0.8em;
  min-width: 1.5rem;
  text-align: center;
}

.tab-content {
  flex: 1;
  overflow: hidden;
}

/* Changes Tab Layout */
.changes-tab {
  height: 100%;
  display: flex;
}

.changes-layout {
  display: grid;
  grid-template-columns: 1fr 1.5fr;
  gap: 1px;
  height: 100%;
  background-color: #444;
}

.status-panel,
.diff-panel {
  background-color: #2e3136;
  overflow: hidden;
}

/* Commit Tab */
.commit-tab {
  height: 100%;
  padding: 1rem;
}

/* Branches Tab */
.branches-tab {
  height: 100%;
  padding: 1rem;
}

/* History Tab */
.history-tab {
  height: 100%;
  display: flex;
}

.history-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px;
  height: 100%;
  background-color: #444;
}

.history-graph,
.commit-detail {
  background-color: #2e3136;
  overflow: auto;
  padding: 1rem;
}

.history-graph h4,
.commit-detail h5 {
  margin: 0 0 1rem 0;
  color: #e8eaed;
}

.commit-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.commit-item {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
  padding: 0.75rem;
  border: 1px solid #444;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.commit-item:hover {
  background-color: #3c4043;
  border-color: #555;
}

.commit-item.selected {
  background-color: #4a71a3;
  border-color: #8ab4f8;
}

.commit-graph {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 20px;
}

.commit-node {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background-color: #8ab4f8;
  border: 2px solid #2e3136;
  z-index: 2;
}

.commit-line {
  width: 2px;
  flex: 1;
  background-color: #555;
  margin-top: 2px;
}

.commit-details {
  flex: 1;
}

.commit-message {
  font-weight: 500;
  margin-bottom: 0.25rem;
  color: #e8eaed;
}

.commit-meta {
  display: flex;
  gap: 1rem;
  font-size: 0.8em;
  color: #9e9e9e;
}

.commit-detail-content {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.commit-info {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.info-row label {
  font-weight: 500;
  color: #b0bec5;
  min-width: 60px;
}

.commit-hash-full {
  font-family: 'Fira Code', monospace;
  font-size: 0.9em;
}

.copy-btn {
  background: none;
  border: 1px solid #555;
  color: #9e9e9e;
  padding: 0.25rem 0.5rem;
  border-radius: 3px;
  cursor: pointer;
  font-size: 0.8em;
}

.copy-btn:hover {
  background-color: #555;
  color: white;
}

.commit-message-full h6 {
  margin: 0 0 0.5rem 0;
  color: #b0bec5;
  font-size: 0.9em;
}

.commit-message-full pre {
  background-color: #1e2124;
  padding: 1rem;
  border-radius: 4px;
  border: 1px solid #444;
  white-space: pre-wrap;
  font-family: inherit;
  margin: 0;
}

.commit-body {
  margin-top: 0.5rem;
  color: #9e9e9e;
  font-size: 0.9em;
}

.commit-actions {
  display: flex;
  gap: 0.75rem;
}

.select-commit-prompt {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #9e9e9e;
  font-style: italic;
}

/* Action Button Styles */
.action-btn {
  background-color: #5c6370;
  border: none;
  color: white;
  padding: 0.75rem 1.5rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
  transition: background-color 0.2s ease;
}

.action-btn:hover:not(:disabled) {
  background-color: #6d737f;
}

.action-btn.primary {
  background-color: #28a745;
}

.action-btn.primary:hover:not(:disabled) {
  background-color: #34ce57;
}

.action-btn.secondary {
  background-color: #6c757d;
}

.action-btn.secondary:hover:not(:disabled) {
  background-color: #5a6268;
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Utility Styles */
.loading-indicator {
  text-align: center;
  padding: 2rem;
  color: #9e9e9e;
}

.no-history {
  text-align: center;
  padding: 2rem;
  color: #9e9e9e;
  font-style: italic;
}

.error-message {
  background-color: #dc3545;
  color: white;
  padding: 0.75rem;
  margin: 1rem;
  border-radius: 4px;
}

/* Responsive Design */
@media (max-width: 1024px) {
  .modal-content {
    width: 98%;
    height: 95vh;
    margin: 1rem;
  }

  .changes-layout,
  .history-layout {
    grid-template-columns: 1fr;
  }

  .status-panel,
  .history-graph {
    max-height: 40vh;
  }
}

@media (max-width: 768px) {
  .modal-header {
    flex-direction: column;
    gap: 1rem;
    align-items: stretch;
  }

  .header-info {
    justify-content: center;
  }

  .tabs {
    flex-wrap: wrap;
  }

  .tab-btn {
    flex: 1;
    min-width: 120px;
    justify-content: center;
  }

  .setup-actions {
    flex-direction: column;
  }

  .commit-meta {
    flex-direction: column;
    gap: 0.25rem;
  }

  .commit-actions {
    flex-direction: column;
  }
}
</style>