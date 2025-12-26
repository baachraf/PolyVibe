<template>
  <div class="git-commit-panel">
    <div class="panel-header">
      <h4>Create Commit</h4>
      <div class="commit-info">
        <span v-if="stagedFilesCount > 0" class="files-count">
          {{ stagedFilesCount }} file(s) staged
        </span>
        <span v-else class="no-files-warning">
          No files staged for commit
        </span>
      </div>
    </div>

    <div v-if="error" class="error-message">{{ error }}</div>
    <div v-if="successMessage" class="success-message">{{ successMessage }}</div>

    <div class="commit-form">
      <div class="form-group">
        <label for="commit-message">Commit Message *</label>
      <textarea
        id="commit-message"
        v-model="commitMessage"
        placeholder="Enter a descriptive commit message..."
        rows="4"
        @keydown.ctrl.enter="createCommit"
        @keydown.meta.enter="createCommit"
      ></textarea>
        <div class="character-count">
          {{ commitMessage.length }}/{{ maxMessageLength }} characters
        </div>
      </div>

      <div class="form-group">
        <label class="checkbox-label">
          <input
            type="checkbox"
            v-model="allowEmptyCommit"
            :disabled="!canCommit"
          />
          <span>Allow empty commit</span>
        </label>
        <small class="help-text">Create commit even if no changes are staged</small>
      </div>

      <div class="commit-actions">
        <button
          @click="createCommit"
          :disabled="!canCommit || isCommitting"
          class="action-btn primary"
        >
          <span v-if="isCommitting" class="spinner"></span>
          {{ isCommitting ? 'Committing...' : 'Create Commit' }}
        </button>

        <button
          @click="clearForm"
          :disabled="isCommitting"
          class="action-btn secondary"
        >
          Clear
        </button>
      </div>
    </div>

    <!-- Staged Files Preview -->
    <div v-if="stagedFiles.length > 0" class="staged-files-preview">
      <h5>Staged Files</h5>
      <div class="files-list">
        <div
          v-for="file in stagedFiles"
          :key="file.path"
          class="staged-file-item"
        >
          <span class="status-badge">{{ getStatusSymbol(file.status) }}</span>
          <span class="file-path">{{ file.path }}</span>
        </div>
      </div>
    </div>

    <!-- Recent Commit Messages -->
    <div v-if="recentCommits.length > 0" class="recent-commits">
      <h5>Recent Commit Messages</h5>
      <div class="recent-commits-list">
        <div
          v-for="commit in recentCommits"
          :key="commit.hash"
          class="recent-commit-item"
          @click="useCommitMessage(commit.message)"
        >
          <div class="commit-message-preview">
            {{ truncateMessage(commit.message) }}
          </div>
          <div class="commit-meta">
            <span class="commit-author">{{ commit.author }}</span>
            <span class="commit-date">{{ formatDate(commit.date) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Commit Templates -->
    <div class="commit-templates">
      <h5>Quick Templates</h5>
      <div class="templates-grid">
        <button
          v-for="template in commitTemplates"
          :key="template.type"
          @click="applyTemplate(template)"
          class="template-btn"
          :title="template.description"
        >
          {{ template.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import * as api from '../../services/api.js';

const props = defineProps({
  projectRoot: { type: String, required: true },
  stagedFiles: { type: Array, default: () => [] }
});

const emit = defineEmits(['commitCreated', 'error']);

// Reactive state
const commitMessage = ref('');
const allowEmptyCommit = ref(false);
const isCommitting = ref(false);
const error = ref('');
const successMessage = ref('');
const recentCommits = ref([]);

// Constants
const maxMessageLength = 500;

// Computed properties
const stagedFilesCount = computed(() => props.stagedFiles.length);
const canCommit = computed(() => {
  return (stagedFilesCount.value > 0 || allowEmptyCommit.value) &&
         commitMessage.value.trim().length > 0;
});

const commitTemplates = [
  {
    type: 'feat',
    label: '✨ Feature',
    prefix: 'feat: ',
    description: 'A new feature'
  },
  {
    type: 'fix',
    label: '🐛 Fix',
    prefix: 'fix: ',
    description: 'A bug fix'
  },
  {
    type: 'docs',
    label: '📚 Docs',
    prefix: 'docs: ',
    description: 'Documentation only changes'
  },
  {
    type: 'refactor',
    label: '🔧 Refactor',
    prefix: 'refactor: ',
    description: 'Code refactoring'
  },
  {
    type: 'style',
    label: '💄 Style',
    prefix: 'style: ',
    description: 'Code style changes'
  },
  {
    type: 'test',
    label: '✅ Test',
    prefix: 'test: ',
    description: 'Adding tests'
  }
];

// Methods
const getStatusSymbol = (status) => {
  const symbols = {
    'A': 'A', 'M': 'M', 'D': 'D', 'R': 'R', 'C': 'C', 'U': 'U'
  };
  return symbols[status] || status.charAt(0);
};

const truncateMessage = (message, length = 60) => {
  if (message.length <= length) return message;
  return message.substring(0, length) + '...';
};

const formatDate = (dateString) => {
  try {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {
      hour: '2-digit', minute: '2-digit'
    });
  } catch {
    return dateString;
  }
};

const loadRecentCommits = async () => {
  try {
    const result = await api.gitLog(props.projectRoot, 5); // Last 5 commits
    recentCommits.value = result.commits || [];
  } catch (err) {
    console.error('Failed to load recent commits:', err);
  }
};

const validateCommitMessage = (message) => {
    const trimmed = message.trim();
    if (trimmed.length === 0) {
        return { valid: false, error: 'Commit message cannot be empty' };
    }
    if (trimmed.length > maxMessageLength) {
        return { valid: false, error: `Commit message exceeds ${maxMessageLength} characters` };
    }
    if (trimmed.split('\n').length > 10) {
        return { valid: false, error: 'Commit message too long (max 10 lines)' };
    }
    return { valid: true };
};

const createCommit = async () => {
    if (!canCommit.value || isCommitting.value) return;

    // Validate commit message
    const validation = validateCommitMessage(commitMessage.value);
    if (!validation.valid) {
        error.value = validation.error;
        return;
    }

    isCommitting.value = true;
    error.value = '';
    successMessage.value = '';

    try {
        const result = await api.gitCreateCommit(
            props.projectRoot,
            commitMessage.value.trim(),
            allowEmptyCommit.value
        );

        if (result.success) {
            successMessage.value = `Commit created successfully! ${result.commit_hash ? `(${result.commit_hash.substring(0, 8)})` : ''}`;
            commitMessage.value = '';
            allowEmptyCommit.value = false;
            emit('commitCreated', result);

            // Clear success message after 3 seconds
            setTimeout(() => {
                successMessage.value = '';
            }, 3000);
        } else {
            throw new Error(result.message || 'Commit failed');
        }
    } catch (err) {
        error.value = `Failed to create commit: ${err.message}`;
        emit('error', err);
    } finally {
        isCommitting.value = false;
    }
};

const clearForm = () => {
  commitMessage.value = '';
  allowEmptyCommit.value = false;
  error.value = '';
  successMessage.value = '';
};

const useCommitMessage = (message) => {
  commitMessage.value = message;
};

const applyTemplate = (template) => {
  if (commitMessage.value.startsWith(template.prefix)) {
    return; // Already has this prefix
  }

  if (commitMessage.value.trim() === '') {
    commitMessage.value = template.prefix;
  } else if (!commitMessage.value.includes(': ')) {
    commitMessage.value = template.prefix + commitMessage.value;
  }
};

// Keyboard shortcut handler
const handleKeydown = (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
    event.preventDefault();
    createCommit();
  }
};

// Lifecycle
onMounted(() => {
  loadRecentCommits();
  document.addEventListener('keydown', handleKeydown);
});

// Cleanup
import { onUnmounted } from 'vue';
onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown);
});


</script>

<style scoped>
.git-commit-panel {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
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

.commit-info {
  font-size: 0.9em;
}

.files-count {
  color: #28a745;
}

.no-files-warning {
  color: #dc3545;
}

.commit-form {
  background-color: #2a2d32;
  padding: 1rem;
  border-radius: 6px;
  border: 1px solid #444;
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

textarea {
  width: 100%;
  background-color: #1e2124;
  border: 1px solid #555;
  border-radius: 4px;
  padding: 0.75rem;
  color: #e8eaed;
  font-family: inherit;
  resize: vertical;
  transition: border-color 0.2s ease;
}

textarea:focus {
  outline: none;
  border-color: #8ab4f8;
}

textarea:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.character-count {
  text-align: right;
  font-size: 0.8em;
  color: #9e9e9e;
  margin-top: 0.25rem;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  margin-bottom: 0.25rem;
}

.checkbox-label input[type="checkbox"] {
  margin: 0;
}

.help-text {
  color: #9e9e9e;
  font-size: 0.8em;
  margin-left: 1.5rem;
}

.commit-actions {
  display: flex;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.action-btn {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.action-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.action-btn.primary {
  background-color: #28a745;
  color: white;
}

.action-btn.primary:hover:not(:disabled) {
  background-color: #34ce57;
}

.action-btn.secondary {
  background-color: #6c757d;
  color: white;
}

.action-btn.secondary:hover:not(:disabled) {
  background-color: #5a6268;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid transparent;
  border-top: 2px solid currentColor;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.staged-files-preview,
.recent-commits,
.commit-templates {
  border: 1px solid #444;
  border-radius: 6px;
  padding: 1rem;
}

.staged-files-preview h5,
.recent-commits h5,
.commit-templates h5 {
  margin: 0 0 0.75rem 0;
  color: #b0bec5;
  font-size: 0.9em;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.files-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.staged-file-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.25rem 0;
  font-family: 'Fira Code', monospace;
  font-size: 0.85em;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 3px;
  background-color: #28a745;
  color: white;
  font-size: 0.7em;
  font-weight: bold;
}

.recent-commits-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.recent-commit-item {
  padding: 0.75rem;
  border: 1px solid #444;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.recent-commit-item:hover {
  background-color: #3c4043;
}

.commit-message-preview {
  font-weight: 500;
  margin-bottom: 0.25rem;
  color: #e8eaed;
}

.commit-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.8em;
  color: #9e9e9e;
}

.templates-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 0.5rem;
}

.template-btn {
  background-color: #3c4043;
  border: 1px solid #555;
  color: #e8eaed;
  padding: 0.5rem;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8em;
  transition: all 0.2s ease;
}

.template-btn:hover {
  background-color: #4a71a3;
  border-color: #8ab4f8;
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

  .commit-actions {
    flex-direction: column;
  }

  .templates-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .commit-meta {
    flex-direction: column;
    gap: 0.25rem;
  }
}
</style>