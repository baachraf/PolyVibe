<template>
  <div class="git-diff-viewer">
    <div class="viewer-header">
      <h4>Diff Viewer</h4>
      <div class="header-actions">
        <div class="view-mode-toggle">
          <button
            :class="{ active: viewMode === 'unified' }"
            @click="viewMode = 'unified'"
            class="mode-btn"
          >
            Unified
          </button>
          <button
            :class="{ active: viewMode === 'split' }"
            @click="viewMode = 'split'"
            class="mode-btn"
          >
            Split
          </button>
        </div>
        <div class="diff-actions">
          <button
            @click="copyDiff"
            class="action-btn"
            title="Copy diff to clipboard"
          >
            📋
          </button>
          <button
            @click="toggleWordWrap"
            class="action-btn"
            :title="wordWrap ? 'Disable word wrap' : 'Enable word wrap'"
          >
            {{ wordWrap ? '↶' : '↷' }}
          </button>
          <button
            @click="toggleSyntaxHighlighting"
            class="action-btn"
            :title="syntaxHighlighting ? 'Disable syntax highlighting' : 'Enable syntax highlighting'"
          >
            { }
          </button>
        </div>
      </div>
    </div>

    <div v-if="error" class="error-message">{{ error }}</div>
    <div v-if="isLoading" class="loading-indicator">Loading diff...</div>

    <div v-else-if="diffContent" class="diff-container">
      <!-- File Header -->
      <div class="diff-header">
        <div class="file-info">
          <span class="file-name">{{ currentFile }}</span>
          <span class="file-status">{{ fileStatus }}</span>
        </div>
        <div class="diff-stats">
          <span class="stat added">+{{ stats.added }}</span>
          <span class="stat removed">-{{ stats.removed }}</span>
          <span class="stat changed">{{ stats.changed }} changes</span>
        </div>
      </div>

      <!-- Unified Diff View -->
      <div v-if="viewMode === 'unified'" class="unified-diff">
        <div
          v-for="(chunk, chunkIndex) in parsedDiff.chunks"
          :key="chunkIndex"
          class="diff-chunk"
        >
          <div class="chunk-header">
            <span class="chunk-range">{{ chunk.oldRange }} → {{ chunk.newRange }}</span>
          </div>
          <div class="chunk-lines">
            <div
              v-for="(line, lineIndex) in chunk.lines"
              :key="lineIndex"
              class="diff-line"
              :class="getLineClass(line.type)"
            >
              <span class="line-number old">{{ line.oldLine || '' }}</span>
              <span class="line-number new">{{ line.newLine || '' }}</span>
              <span class="line-content">
                <span class="line-prefix">{{ line.prefix }}</span>
                <span
                  v-if="syntaxHighlighting && line.type !== 'context'"
                  class="line-text"
                  v-html="highlightLine(line.content)"
                ></span>
                <span v-else class="line-text">{{ line.content }}</span>
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Split Diff View -->
      <div v-else class="split-diff">
        <div class="split-panels">
          <div class="split-panel old-version">
            <div class="panel-header">
              <span class="version-label">Original</span>
            </div>
            <div class="panel-content">
              <div
                v-for="(chunk, chunkIndex) in parsedDiff.chunks"
                :key="'old-' + chunkIndex"
                class="diff-chunk"
              >
                <div class="chunk-lines">
                  <div
                    v-for="(line, lineIndex) in chunk.lines"
                    :key="lineIndex"
                    class="diff-line"
                    :class="getLineClass(line.type, 'old')"
                  >
                    <span class="line-number">{{ line.oldLine || '' }}</span>
                    <span class="line-content">
                      <span
                        v-if="syntaxHighlighting && (line.type === 'deleted' || line.type === 'context')"
                        class="line-text"
                        v-html="highlightLine(line.content)"
                      ></span>
                      <span v-else class="line-text">{{ line.content }}</span>
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="split-panel new-version">
            <div class="panel-header">
              <span class="version-label">Modified</span>
            </div>
            <div class="panel-content">
              <div
                v-for="(chunk, chunkIndex) in parsedDiff.chunks"
                :key="'new-' + chunkIndex"
                class="diff-chunk"
              >
                <div class="chunk-lines">
                  <div
                    v-for="(line, lineIndex) in chunk.lines"
                    :key="lineIndex"
                    class="diff-line"
                    :class="getLineClass(line.type, 'new')"
                  >
                    <span class="line-number">{{ line.newLine || '' }}</span>
                    <span class="line-content">
                      <span
                        v-if="syntaxHighlighting && (line.type === 'added' || line.type === 'context')"
                        class="line-text"
                        v-html="highlightLine(line.content)"
                      ></span>
                      <span v-else class="line-text">{{ line.content }}</span>
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="no-diff">
      <div class="no-diff-content">
        <span class="icon">📄</span>
        <p>Select a file to view its changes</p>
        <small>Changes will appear here when you select a modified file</small>
      </div>
    </div>

    <!-- File Navigation -->
    <div v-if="fileList.length > 1" class="file-navigation">
      <button
        @click="previousFile"
        :disabled="currentFileIndex <= 0"
        class="nav-btn"
      >
        ← Previous
      </button>
      <span class="file-counter">
        {{ currentFileIndex + 1 }} of {{ fileList.length }}
      </span>
      <button
        @click="nextFile"
        :disabled="currentFileIndex >= fileList.length - 1"
        class="nav-btn"
      >
        Next →
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue';
import * as api from '../../services/api.js';

const props = defineProps({
  projectRoot: { type: String, required: true },
  currentFile: { type: String, default: '' },
  fileList: { type: Array, default: () => [] },
  isStaged: { type: Boolean, default: false },
  diffContentProp: { type: String, default: '' }
});

const emit = defineEmits(['fileChange', 'error']);

// Reactive state
const diffContent = ref('');
const isLoading = ref(false);
const error = ref('');
const viewMode = ref('unified');
const wordWrap = ref(false);
const syntaxHighlighting = ref(true);
const currentFileIndex = ref(0);

// Computed properties
const currentFile = computed(() => {
  return props.currentFile || (props.fileList[currentFileIndex.value]?.path || '');
});

const fileStatus = computed(() => {
  const file = props.fileList.find(f => f.path === currentFile.value);
  return file?.status || '';
});

const stats = computed(() => {
  let added = 0;
  let removed = 0;
  let changed = 0;

  parsedDiff.value.chunks.forEach(chunk => {
    chunk.lines.forEach(line => {
      if (line.type === 'added') added++;
      if (line.type === 'deleted') removed++;
    });
  });

  changed = Math.min(added, removed);
  added -= changed;
  removed -= changed;

  return { added, removed, changed };
});

const parsedDiff = computed(() => {
  if (!diffContent.value) {
    return { chunks: [] };
  }

  return parseDiff(diffContent.value);
});

// Methods
const loadDiff = async () => {
  if (props.diffContentProp) {
    diffContent.value = props.diffContentProp;
    return;
  }

  if (!currentFile.value) {
    diffContent.value = '';
    return;
  }

  isLoading.value = true;
  error.value = '';

  try {
    const result = await api.gitDiff(props.projectRoot, currentFile.value, props.isStaged);
    if (result.success) {
      diffContent.value = result.diff || '';
    } else {
      throw new Error(result.error || 'Failed to load diff');
    }
  } catch (err) {
    error.value = `Failed to load diff: ${err.message}`;
    emit('error', err);
  } finally {
    isLoading.value = false;
  }
};

const parseDiff = (diffText) => {
  const lines = diffText.split('\n');
  const chunks = [];
  let currentChunk = null;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // Chunk header
    if (line.startsWith('@@')) {
      if (currentChunk) {
        chunks.push(currentChunk);
      }

      const chunkMatch = line.match(/@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@/);
      if (chunkMatch) {
        currentChunk = {
          oldStart: parseInt(chunkMatch[1]),
          oldLines: parseInt(chunkMatch[2] || 1),
          newStart: parseInt(chunkMatch[3]),
          newLines: parseInt(chunkMatch[4] || 1),
          lines: [],
          oldRange: `-${chunkMatch[1]},${chunkMatch[2] || 1}`,
          newRange: `+${chunkMatch[3]},${chunkMatch[4] || 1}`
        };
      }
      continue;
    }

    if (currentChunk) {
      let type = 'context';
      let content = line;
      let prefix = ' ';

      if (line.startsWith('+')) {
        type = 'added';
        prefix = '+';
        content = line.substring(1);
      } else if (line.startsWith('-')) {
        type = 'deleted';
        prefix = '-';
        content = line.substring(1);
      } else if (line.startsWith(' ')) {
        content = line.substring(1);
      }

      currentChunk.lines.push({
        type,
        prefix,
        content,
        oldLine: type !== 'added' ? currentChunk.oldStart + currentChunk.lines.length : null,
        newLine: type !== 'deleted' ? currentChunk.newStart + currentChunk.lines.length : null
      });
    }
  }

  if (currentChunk) {
    chunks.push(currentChunk);
  }

  return { chunks };
};

const getLineClass = (type, version = null) => {
  const classes = [];

  if (type === 'added') classes.push('added');
  if (type === 'deleted') classes.push('deleted');
  if (version) classes.push(version);

  return classes;
};

const highlightLine = (content) => {
  if (!content.trim()) return content;

  // Simple syntax highlighting for common patterns
  return content
    .replace(/(def|class|function|const|let|var|import|export)\b/g, '<span class="keyword">$1</span>')
    .replace(/(["'`].*?["'`])/g, '<span class="string">$1</span>')
    .replace(/(\/\/.*$)/g, '<span class="comment">$1</span>')
    .replace(/(\/\*[\s\S]*?\*\/)/g, '<span class="comment">$1</span>')
    .replace(/(\b\d+\b)/g, '<span class="number">$1</span>');
};

const copyDiff = async () => {
  try {
    await navigator.clipboard.writeText(diffContent.value);
    // Show temporary success feedback
    const btn = event?.target;
    if (btn) {
      const originalText = btn.textContent;
      btn.textContent = '✓';
      setTimeout(() => { btn.textContent = originalText; }, 2000);
    }
  } catch (err) {
    // Fallback
    const textArea = document.createElement('textarea');
    textArea.value = diffContent.value;
    document.body.appendChild(textArea);
    textArea.select();
    document.execCommand('copy');
    document.body.removeChild(textArea);
  }
};

const toggleWordWrap = () => {
  wordWrap.value = !wordWrap.value;
};

const toggleSyntaxHighlighting = () => {
  syntaxHighlighting.value = !syntaxHighlighting.value;
};

const nextFile = () => {
  if (currentFileIndex.value < props.fileList.length - 1) {
    currentFileIndex.value++;
    emit('fileChange', props.fileList[currentFileIndex.value].path);
  }
};

const previousFile = () => {
  if (currentFileIndex.value > 0) {
    currentFileIndex.value--;
    emit('fileChange', props.fileList[currentFileIndex.value].path);
  }
};

// Watchers
watch(() => props.diffContentProp, (newDiff) => {
  if (newDiff) {
    diffContent.value = newDiff;
  }
});

watch(() => props.currentFile, (newFile) => {
  if (newFile && !props.diffContentProp) {
    const index = props.fileList.findIndex(f => f.path === newFile);
    if (index !== -1) {
      currentFileIndex.value = index;
    }
    loadDiff();
  }
});

watch(currentFileIndex, (newIndex) => {
  if (props.fileList[newIndex]) {
    emit('fileChange', props.fileList[newIndex].path);
  }
});

// Lifecycle
onMounted(() => {
  if (props.diffContentProp) {
    diffContent.value = props.diffContentProp;
  } else if (currentFile.value) {
    loadDiff();
  }
});
</script>

<style scoped>
.git-diff-viewer {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: #1e2124;
}

.viewer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background-color: #2a2d32;
  border-bottom: 1px solid #444;
}

.viewer-header h4 {
  margin: 0;
  color: #e8eaed;
}

.header-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.view-mode-toggle {
  display: flex;
  border: 1px solid #555;
  border-radius: 4px;
  overflow: hidden;
}

.mode-btn {
  background-color: #3c4043;
  border: none;
  color: #9e9e9e;
  padding: 0.5rem 1rem;
  cursor: pointer;
  transition: all 0.2s ease;
}

.mode-btn.active {
  background-color: #4a71a3;
  color: #e8eaed;
}

.mode-btn:hover:not(.active) {
  background-color: #4a4f5a;
}

.diff-actions {
  display: flex;
  gap: 0.5rem;
}

.action-btn {
  background: none;
  border: 1px solid #555;
  color: #9e9e9e;
  padding: 0.5rem;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.action-btn:hover {
  background-color: #4a4f5a;
  color: #e8eaed;
}

.diff-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.diff-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  background-color: #2a2d32;
  border-bottom: 1px solid #444;
}

.file-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.file-name {
  font-family: 'Fira Code', monospace;
  font-weight: 500;
  color: #e8eaed;
}

.file-status {
  padding: 0.2rem 0.5rem;
  background-color: #444;
  border-radius: 12px;
  font-size: 0.8em;
  color: #b0bec5;
}

.diff-stats {
  display: flex;
  gap: 1rem;
}

.stat {
  font-size: 0.9em;
  font-weight: 500;
}

.stat.added {
  color: #28a745;
}

.stat.removed {
  color: #dc3545;
}

.stat.changed {
  color: #ffc107;
}

.unified-diff,
.split-diff {
  flex: 1;
  overflow: auto;
}

.split-diff {
  display: flex;
}

.split-panels {
  display: flex;
  flex: 1;
}

.split-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #444;
}

.split-panel:last-child {
  border-right: none;
}

.panel-header {
  padding: 0.5rem 1rem;
  background-color: #2a2d32;
  border-bottom: 1px solid #444;
  font-size: 0.9em;
  color: #b0bec5;
}

.panel-content {
  flex: 1;
  overflow: auto;
}

.diff-chunk {
  border-bottom: 1px solid #333;
}

.chunk-header {
  padding: 0.5rem 1rem;
  background-color: #2d3741;
  color: #8ab4f8;
  font-family: 'Fira Code', monospace;
  font-size: 0.85em;
}

.chunk-lines {
  font-family: 'Fira Code', monospace;
  font-size: 0.9em;
  line-height: 1.4;
}

.diff-line {
  display: flex;
  min-height: 1.4em;
}

.diff-line.added {
  background-color: rgba(40, 167, 69, 0.1);
}

.diff-line.deleted {
  background-color: rgba(220, 53, 69, 0.1);
}

.diff-line.added .line-number {
  background-color: rgba(40, 167, 69, 0.2);
}

.diff-line.deleted .line-number {
  background-color: rgba(220, 53, 69, 0.2);
}

.line-number {
  padding: 0 0.5rem;
  min-width: 3rem;
  text-align: right;
  color: #6c757d;
  font-size: 0.85em;
  border-right: 1px solid #444;
  user-select: none;
}

.line-content {
  flex: 1;
  padding: 0 0.5rem;
  display: flex;
  white-space: pre-wrap;
}

.line-prefix {
  min-width: 1rem;
  text-align: center;
  font-weight: bold;
  user-select: none;
}

.diff-line.added .line-prefix {
  color: #28a745;
}

.diff-line.deleted .line-prefix {
  color: #dc3545;
}

.line-text {
  flex: 1;
}

/* Syntax highlighting */
.keyword {
  color: #c678dd;
  font-weight: bold;
}

.string {
  color: #98c379;
}

.comment {
  color: #5c6370;
  font-style: italic;
}

.number {
  color: #d19a66;
}

/* Unified view specific */
.unified-diff .diff-line {
  border-left: 3px solid transparent;
}

.unified-diff .diff-line.added {
  border-left-color: #28a745;
}

.unified-diff .diff-line.deleted {
  border-left-color: #dc3545;
}

/* Split view specific */
.split-panel.old-version .diff-line:not(.deleted) {
  opacity: 0.6;
}

.split-panel.new-version .diff-line:not(.added) {
  opacity: 0.6;
}

.file-navigation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  background-color: #2a2d32;
  border-top: 1px solid #444;
}

.nav-btn {
  background-color: #3c4043;
  border: 1px solid #555;
  color: #e8eaed;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.nav-btn:hover:not(:disabled) {
  background-color: #4a71a3;
}

.nav-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.file-counter {
  color: #9e9e9e;
  font-size: 0.9em;
}

.no-diff {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #9e9e9e;
}

.no-diff-content {
  text-align: center;
}

.no-diff-content .icon {
  font-size: 3rem;
  display: block;
  margin-bottom: 1rem;
}

.loading-indicator {
  text-align: center;
  padding: 2rem;
  color: #9e9e9e;
}

.error-message {
  background-color: #dc3545;
  color: white;
  padding: 0.75rem;
  margin: 1rem;
  border-radius: 4px;
}

/* Responsive design */
@media (max-width: 768px) {
  .viewer-header {
    flex-direction: column;
    gap: 1rem;
    align-items: stretch;
  }

  .header-actions {
    justify-content: space-between;
  }

  .diff-header {
    flex-direction: column;
    gap: 0.5rem;
    align-items: stretch;
  }

  .split-panels {
    flex-direction: column;
  }

  .split-panel {
    border-right: none;
    border-bottom: 1px solid #444;
  }

  .file-navigation {
    flex-direction: column;
    gap: 0.5rem;
  }
}
</style>