<template>
  <div class="modal-overlay" @click.self="handleOverlayClick" @keydown="handleKeydown">
    <div class="modal-content">
      <div class="modal-header">
        <h4>{{ isEditing ? 'Editing: ' : 'Viewing: ' }}{{ fileName }}</h4>
        <div class="header-actions">
          <div class="search-bar">
            <input
              ref="searchInputRef"
              v-model="searchTerm"
              placeholder="Search..."
              class="search-input"
              @keyup.enter="findNext"
              @keydown.stop
            />
            <div class="search-navigation">
              <button @click="findPrevious" class="nav-btn" title="Previous Match" :disabled="!searchTerm">
                ↑
              </button>
              <button @click="findNext" class="nav-btn" title="Next Match" :disabled="!searchTerm">
                ↓
              </button>
            </div>
            <button @click="findNext" class="search-btn" title="Find Next">🔍</button>
            <span class="search-info" v-if="searchTerm">
              {{ currentMatch + 1 }}/{{ matchCount }}
            </span>
          </div>
          <div class="edit-controls">
            <button
              v-if="!isEditing"
              @click="enableEditing"
              class="edit-button"
              title="Edit File"
            >
              Edit
            </button>
            <template v-else>
              <button
                @click="saveChanges"
                class="save-button"
                :disabled="!hasChanges"
                title="Save Changes"
              >
                Save
              </button>
              <button
                @click="cancelEditing"
                class="cancel-button"
                :disabled="!hasChanges"
                title="Cancel Editing"
              >
                Cancel
              </button>
            </template>
            <button @click="closeModal" class="close-button">&times;</button>
          </div>
        </div>
      </div>
      <div class="content-wrapper">
        <!-- View mode with syntax highlighting -->
        <div
          v-if="!isEditing"
          ref="highlightedContent"
          class="highlighted-content"
        >
          <pre><code class="hljs" v-html="highlightedHtmlWithSearch"></code></pre>
        </div>

        <!-- Edit mode with textarea -->
        <textarea
          v-else
          ref="editorRef"
          v-model="currentContent"
          class="file-editor"
          @input="handleContentChange"
          spellcheck="false"
        ></textarea>
      </div>
      <div v-if="isEditing && hasChanges" class="unsaved-changes">
        ⚠️ Unsaved changes
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue';
import hljs from 'highlight.js';
import 'highlight.js/styles/atom-one-dark.css';

// Import Vue syntax highlighting for highlight.js
import javascript from 'highlight.js/lib/languages/javascript';
import xml from 'highlight.js/lib/languages/xml';
import css from 'highlight.js/lib/languages/css';

// Register languages for better Vue file support
hljs.registerLanguage('javascript', javascript);
hljs.registerLanguage('xml', xml);
hljs.registerLanguage('css', css);

const props = defineProps({
  filePath: String,
  fileContent: String,
});

const emit = defineEmits(['close', 'save']);

const fileName = computed(() => props.filePath?.split(/[\\/]/).pop() ?? '');
const fileExtension = computed(() => {
  const ext = fileName.value.split('.').pop()?.toLowerCase();
  return ext || 'plaintext';
});

// Editor state
const editorRef = ref(null);
const highlightedContent = ref(null);
const searchInputRef = ref(null);
const isEditing = ref(false);
const originalContent = ref('');
const currentContent = ref('');
const hasChanges = ref(false);

// Search state
const searchTerm = ref('');
const matchCount = ref(0);
const currentMatch = ref(0);
const searchMatches = ref([]);

// Get language from file extension with better Vue support
const getLanguage = () => {
  const languageMap = {
    'js': 'javascript',
    'jsx': 'javascript',
    'ts': 'typescript',
    'tsx': 'typescript',
    'py': 'python',
    'html': 'html',
    'css': 'css',
    'scss': 'css',
    'vue': 'vue', // Special handling for Vue files
    'json': 'json',
    'yaml': 'yaml',
    'yml': 'yaml',
    'md': 'markdown',
    'xml': 'xml',
    'java': 'java',
    'kt': 'kotlin',
    'sh': 'bash',
    'bash': 'bash',
    'env': 'bash',
    'txt': 'plaintext',
    'c': 'c',
    'cpp': 'cpp',
    'cs': 'csharp',
    'php': 'php',
    'rb': 'ruby',
    'go': 'go',
    'rs': 'rust',
    'sql': 'sql',
    'dockerfile': 'docker',
    'gitignore': 'git'
  };
  return languageMap[fileExtension.value] || 'plaintext';
};

// Special highlighting for Vue files
const highlightVueFile = (content) => {
  // Simple Vue file parser - highlight template as HTML, script as JS, style as CSS
  const templateMatch = content.match(/<template>([\s\S]*?)<\/template>/);
  const scriptMatch = content.match(/<script[^>]*>([\s\S]*?)<\/script>/);
  const styleMatch = content.match(/<style[^>]*>([\s\S]*?)<\/style>/);

  let highlighted = content;

  // Highlight template section as HTML
  if (templateMatch) {
    const templateHtml = hljs.highlight(templateMatch[1], { language: 'html' }).value;
    highlighted = highlighted.replace(templateMatch[0], `<span class="vue-section">&lt;template&gt;${templateHtml}&lt;/template&gt;</span>`);
  }

  // Highlight script section as JavaScript - FIXED: Use HTML entities
  if (scriptMatch) {
    const scriptHtml = hljs.highlight(scriptMatch[1], { language: 'javascript' }).value;
    highlighted = highlighted.replace(scriptMatch[0], `<span class="vue-section">&lt;script&gt;${scriptHtml}&lt;/script&gt;</span>`);
  }

  // Highlight style section as CSS
  if (styleMatch) {
    const styleHtml = hljs.highlight(styleMatch[1], { language: 'css' }).value;
    highlighted = highlighted.replace(styleMatch[0], `<span class="vue-section">&lt;style&gt;${styleHtml}&lt;/style&gt;</span>`);
  }

  return highlighted;
};

// Highlight content with highlight.js
const highlightedHtml = computed(() => {
  if (!currentContent.value) return '';

  const lang = getLanguage().toLowerCase();

  try {
    // Special handling for Vue files
    if (lang === 'vue') {
      return highlightVueFile(currentContent.value);
    }

    if (lang && hljs.getLanguage(lang)) {
      return hljs.highlight(currentContent.value, { language: lang, ignoreIllegals: true }).value;
    }
    return hljs.highlightAuto(currentContent.value).value;
  } catch (e) {
    console.warn('Highlight.js error:', e);
    return hljs.highlightAuto(currentContent.value).value;
  }
});

// Add search highlighting to the highlighted HTML
const highlightedHtmlWithSearch = computed(() => {
  if (!highlightedHtml.value) return '';
  if (!searchTerm.value) return highlightedHtml.value;

  // Escape special regex characters in search term
  const escapedSearchTerm = searchTerm.value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const searchRegex = new RegExp(`(${escapedSearchTerm})`, 'gi');

  // Add search highlighting while preserving existing syntax highlighting
  return highlightedHtml.value.replace(searchRegex, '<mark class="search-highlight">$1</mark>');
});

onMounted(() => {
  // Initialize content
  originalContent.value = props.fileContent || '';
  currentContent.value = props.fileContent || '';
});

const handleContentChange = () => {
  hasChanges.value = currentContent.value !== originalContent.value;
};

const enableEditing = () => {
  isEditing.value = true;
  nextTick(() => {
    if (editorRef.value) {
      editorRef.value.focus();
    }
  });
};

const saveChanges = async () => {
  try {
    emit('save', {
      filePath: props.filePath,
      content: currentContent.value
    });
    originalContent.value = currentContent.value;
    hasChanges.value = false;
    isEditing.value = false;
  } catch (error) {
    console.error('Failed to save file:', error);
    alert(`Failed to save file: ${error.message}`);
  }
};

const cancelEditing = () => {
  if (hasChanges.value && !confirm('You have unsaved changes. Are you sure you want to cancel?')) {
    return;
  }
  isEditing.value = false;
  hasChanges.value = false;
  currentContent.value = originalContent.value;
};

const closeModal = () => {
  if (hasChanges.value && !confirm('You have unsaved changes. Are you sure you want to close?')) {
    return;
  }
  emit('close');
};

const handleOverlayClick = (event) => {
  if (event.target === event.currentTarget) {
    closeModal();
  }
};

// Keyboard navigation
const handleKeydown = (event) => {
  // Ctrl+F or Cmd+F to focus search
  if ((event.ctrlKey || event.metaKey) && event.key === 'f') {
    event.preventDefault();
    if (searchInputRef.value) {
      searchInputRef.value.focus();
      searchInputRef.value.select();
    }
  }

  // F3 to find next (when search input is not focused)
  if (event.key === 'F3' && document.activeElement !== searchInputRef.value) {
    event.preventDefault();
    findNext();
  }

  // Enter to find next (when not in search input or editor)
  if (event.key === 'Enter' && document.activeElement !== searchInputRef.value && document.activeElement !== editorRef.value) {
    event.preventDefault();
    findNext();
  }

  // Shift+F3 to find previous
  if (event.key === 'F3' && event.shiftKey) {
    event.preventDefault();
    findPrevious();
  }

  // Shift+Enter to find previous (when not in search input or editor)
  if (event.key === 'Enter' && event.shiftKey && document.activeElement !== searchInputRef.value && document.activeElement !== editorRef.value) {
    event.preventDefault();
    findPrevious();
  }

  // Escape to close modal
  if (event.key === 'Escape') {
    if (searchTerm.value) {
      // Clear search first
      searchTerm.value = '';
    } else {
      closeModal();
    }
  }
};

// Find previous match
const findPrevious = () => {
  if (!searchTerm.value) return;

  const content = currentContent.value;
  const searchRegex = new RegExp(searchTerm.value, 'gi');
  const matches = [...content.matchAll(searchRegex)];

  searchMatches.value = matches;
  matchCount.value = matches.length;

  if (matches.length === 0) {
    currentMatch.value = -1;
    return;
  }

  currentMatch.value = (currentMatch.value - 1 + matches.length) % matches.length;
  navigateToMatch(matches[currentMatch.value]);
};

// Find next match
const findNext = () => {
  if (!searchTerm.value) return;

  const content = currentContent.value;
  const searchRegex = new RegExp(searchTerm.value, 'gi');
  const matches = [...content.matchAll(searchRegex)];

  searchMatches.value = matches;
  matchCount.value = matches.length;

  if (matches.length === 0) {
    currentMatch.value = -1;
    return;
  }

  currentMatch.value = (currentMatch.value + 1) % matches.length;
  navigateToMatch(matches[currentMatch.value]);
};

// Navigate to specific match
const navigateToMatch = (match) => {
  if (!match) return;

  if (isEditing.value) {
    // Edit mode - use textarea
    if (editorRef.value) {
      editorRef.value.focus();

      // Calculate scroll position
      const textBeforeMatch = currentContent.value.substring(0, match.index);
      const linesBefore = textBeforeMatch.split('\n').length - 1;
      const lineHeight = 20;
      editorRef.value.scrollTop = linesBefore * lineHeight;

      // Select the match
      editorRef.value.setSelectionRange(match.index, match.index + match[0].length);
    }
  } else {
    // View mode - scroll only (don't modify highlighted HTML)
    if (highlightedContent.value) {
      // Find the line number of the match
      const textBeforeMatch = currentContent.value.substring(0, match.index);
      const linesBefore = textBeforeMatch.split('\n').length - 1;

      // Scroll to the line
      const lineHeight = 20;
      const scrollTop = linesBefore * lineHeight;
      highlightedContent.value.scrollTop = scrollTop;

      // Highlight current match with a different style
      highlightCurrentMatch();
    }
  }
};

// Highlight current match in view mode
const highlightCurrentMatch = () => {
  // The highlighting is already done in the computed property
  // This function is kept for future enhancements if needed
};

watch(searchTerm, (newVal) => {
  if (!newVal) {
    matchCount.value = 0;
    currentMatch.value = 0;
    searchMatches.value = [];
  } else {
    // Auto-search when term changes
    nextTick(() => {
      findNext();
    });
  }
});

watch(() => props.fileContent, (newContent) => {
  if (!hasChanges.value) {
    currentContent.value = newContent;
    originalContent.value = newContent;
  }
});
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0; left: 0; width: 100%; height: 100%;
  background-color: rgba(0, 0, 0, 0.8);
  display: flex; justify-content: center; align-items: center;
  z-index: 1000;
}

.modal-content {
  background-color: #1e1e1e;
  border: 1px solid #4a71a3;
  padding: 1rem;
  border-radius: 8px;
  width: 90%;
  max-width: 95vw;
  height: 90%;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #444;
  padding-bottom: 0.5rem;
  margin-bottom: 0.75rem;
  flex-shrink: 0;
}

.modal-header h4 {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #e8eaed;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.search-bar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: #2d2d2d;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  border: 1px solid #555;
}

.search-input {
  background: transparent;
  border: none;
  color: #e8eaed;
  outline: none;
  width: 150px;
}

.search-input::placeholder {
  color: #888;
}

.search-navigation {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.nav-btn {
  background: #3a3a3a;
  border: none;
  color: #e8eaed;
  cursor: pointer;
  padding: 0.1rem 0.3rem;
  font-size: 0.7em;
  line-height: 1;
  border-radius: 2px;
}

.nav-btn:hover:not(:disabled) {
  background: #4a4a4a;
}

.nav-btn:disabled {
  background: #2a2a2a;
  color: #666;
  cursor: not-allowed;
}

.search-btn {
  background: none;
  border: none;
  color: #e8eaed;
  cursor: pointer;
  padding: 0.25rem;
}

.search-info {
  font-size: 0.8em;
  color: #888;
  min-width: 40px;
  text-align: center;
}

.edit-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.edit-button, .save-button, .cancel-button {
  padding: 0.4rem 0.8rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
  font-weight: 500;
}

.edit-button {
  background-color: #4a71a3;
  color: white;
}

.edit-button:hover {
  background-color: #5a81b3;
}

.save-button {
  background-color: #38703a;
  color: white;
}

.save-button:hover:not(:disabled) {
  background-color: #4a8a4f;
}

.save-button:disabled {
  background-color: #555;
  cursor: not-allowed;
  opacity: 0.6;
}

.cancel-button {
  background-color: #a44;
  color: white;
}

.cancel-button:hover:not(:disabled) {
  background-color: #c66;
}

.cancel-button:disabled {
  background-color: #555;
  cursor: not-allowed;
  opacity: 0.6;
}

.close-button {
  background: none;
  border: none;
  color: #ccc;
  font-size: 1.8rem;
  cursor: pointer;
  line-height: 1;
  padding: 0 0.5rem;
}

.close-button:hover {
  color: #fff;
}

.content-wrapper {
  flex-grow: 1;
  overflow: hidden;
  background: #1e1e1e;
  border-radius: 4px;
  position: relative;
}

.highlighted-content {
  width: 100%;
  height: 100%;
  overflow: auto;
  padding: 1rem;
  box-sizing: border-box;
}

.file-editor {
  width: 100%;
  height: 100%;
  background-color: #1e1e1e;
  color: #e8eaed;
  border: none;
  padding: 1rem;
  font-family: 'Fira Code', 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.5;
  resize: none;
  outline: none;
  box-sizing: border-box;
  white-space: pre;
  overflow-wrap: normal;
  overflow-x: auto;
}

.unsaved-changes {
  background-color: #a16207;
  color: #fef08a;
  padding: 0.5rem;
  border-radius: 4px;
  margin-top: 0.5rem;
  text-align: center;
  font-size: 0.9em;
  font-weight: 500;
}

/* Highlight.js styles */
:deep(pre) {
  margin: 0;
  padding: 0;
  border: none;
  border-radius: 0;
  background: transparent !important;
  white-space: pre;
  overflow-x: auto;
}

:deep(code) {
  background: transparent !important;
  padding: 0 !important;
  display: block;
}

:deep(.hljs) {
  background: transparent !important;
  color: #abb2bf;
  font-family: 'Fira Code', 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.5;
  display: block;
  white-space: pre;
}

/* Vue file specific styling */
:deep(.vue-section) {
  display: block;
  margin-bottom: 1rem;
}

:deep(.vue-section template),
:deep(.vue-section script),
:deep(.vue-section style) {
  color: #569cd6;
  font-weight: bold;
}

/* Search highlight styling - VERY VISIBLE */
:deep(.search-highlight) {
  background-color: #ffeb3b !important;
  color: #000 !important;
  padding: 2px 4px;
  border-radius: 3px;
  border: 1px solid #ff9800;
  box-shadow: 0 0 4px rgba(255, 152, 0, 0.8);
  font-weight: bold;
}
</style>