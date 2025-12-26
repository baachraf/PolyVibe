<template>
<div class="chat-message"
     :class="message.role"
     :id="`message-${message.id}`"
     tabindex="-1"
     :style="{'--message-font-size': fontSize + 'px'}">
  <div class="message-header" @click="!isEditingTitle && toggleCollapse()">
    <div class="role-label-wrapper">
    <strong v-if="!isEditingTitle" @click.stop="startTitleEdit" class="role-label" title="Click to rename">
          {{ displayTitle }}
        </strong>
        <input
          v-else
          ref="titleInputRef"
          v-model="editedTitle"
          @keyup.enter="saveTitleEdit"
          @keyup.esc="cancelTitleEdit"
          @blur="saveTitleEdit"
          class="title-edit-input"
        />
      </div>

      <div class="header-actions">
        <!-- Copy Button - Only for model responses -->
        <button
          v-if="message.role === 'model'"
          @click.stop="copyMessageContent"
          class="action-btn copy-btn"
          :title="copyButtonTitle"
          :class="{ 'copy-success': showCopySuccess }"
        >
          {{ copyButtonText }}
        </button>

        <div v-if="message.role === 'model'" class="formatting-toggle" title="Toggle rich formatting">
            <input
                type="checkbox"
                :id="`format-toggle-${message.id}`"
                v-model="isFormattingEnabled"
                @click.stop
            />
            <label :for="`format-toggle-${message.id}`" @click.stop>Format</label>
        </div>

        <button v-if="message.role === 'user'" @click.stop="$emit('rerun-prompt', message.id)" class="action-btn" title="Re-run Prompt">↻</button>

        <span v-if="formattedDuration" class="generation-time" :title="`Generation time: ${message.duration.toFixed(0)} ms`">
            {{ formattedDuration }}
        </span>

        <span class="timestamp">{{ formattedTimestamp }}</span>

        <button v-if="message.role === 'model' && message.text.includes('```')" @click.stop="$emit('accept-solution', message.id)" class="action-btn" title="Accept this solution (summarizes history)">✓</button>

        <button @click.stop="$emit('branch-from-here', message.id)" class="action-btn" title="Branch From Here (Deletes this and all previous messages)">↰</button>

        <button @click.stop="$emit('branch-to-here', message.id)" class="action-btn" title="Branch To Here (Deletes all subsequent messages)">↳</button>

        <button @click.stop="$emit('delete-message', message.id)" class="action-btn delete-btn" title="Delete Message">X</button>

        <button class="action-btn collapse-toggle">{{ message.isCollapsed ? '▼' : '▲' }}</button>
      </div>
    </div>

    <div v-if="!message.isCollapsed" class="message-body">
      <!-- Reasoning Section -->
      <div v-if="hasReasoningContent" class="reasoning-section">
        <div class="reasoning-header" @click="toggleReasoningCollapse">
          <span class="collapse-icon">{{ isReasoningCollapsed ? '►' : '▼' }}</span>
          <strong>🤔 Thinking Process</strong>
          <span class="reasoning-tokens" v-if="message.reasoningTokens">
            ({{ message.reasoningTokens }} tokens)
          </span>
        </div>

        <div v-if="!isReasoningCollapsed" class="reasoning-content">
          <div class="reasoning-text">
            {{ message.reasoning }}
          </div>
        </div>
      </div>

      <!-- Final Answer Section -->
      <div v-if="message.text" class="final-answer-section">
        <div class="answer-header" v-if="hasReasoningContent">
          <strong>✅ Final Answer</strong>
        </div>

        <div class="message-content">
          <template v-if="isFormattingEnabled">
            <template v-for="(part, index) in messageParts" :key="index">
              <GeminiCodeBlock
                v-if="part.type === 'code'"
                :code="part.content"
                :language="part.lang"
                :context-files="contextFiles"
                :project-root-for-context="projectRootForContext"
                @apply-to-file="$emit('apply-code-to-file', $event)"
                :is-streaming="message.isLoading && index === messageParts.length - 1"
              />
              <GeminiTextBlock v-else :text="part.content" />
            </template>
          </template>

          <div v-else class="raw-text-content">
            {{ message.text }}
          </div>

          <div v-if="message.isLoading && message.text.length === 0 && !hasReasoningContent" class="loading-indicator">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { ref, computed, nextTick } from 'vue';
import { parseMessageContent } from '../utils/formatter.js';
import { parseRefactorPlan } from '../utils/refactorParser.js';
import GeminiCodeBlock from './GeminiCodeBlock.vue';
import GeminiTextBlock from './GeminiTextBlock.vue';

const hasReasoningContent = computed(() =>
  props.message.reasoning && props.message.reasoning.trim().length > 0
);

const isReasoningCollapsed = ref(true);

const toggleReasoningCollapse = () => {
  isReasoningCollapsed.value = !isReasoningCollapsed.value;
};
const props = defineProps({
  message: { type: Object, required: true },
  contextFiles: { type: Object, default: () => ({}) },
  projectRoot: { type: String, default: '' },
  projectRootForContext: { type: String, default: null },
  fontSize: { type: Number, default: 14 }
});

const emit = defineEmits([
    'delete-message',
    'rerun-prompt',
    'save-title',
    'apply-code-to-file',
    'branch-from-here',
    'branch-to-here',
    'accept-solution',
    'request-refactor-review'
]);
// const isReasoningCollapsed = ref(false);
// const hasReasoningContent = computed(() =>
//   props.message.reasoning && props.message.reasoningText.trim().length > 0
// );

// const toggleReasoningCollapse = () => {
//   isReasoningCollapsed.value = !isReasoningCollapsed.value;
// };
// Copy functionality state
const showCopySuccess = ref(false);
const copySuccessTimeout = ref(null);

const isFormattingEnabled = computed({
  get: () => props.message.isFormattingEnabled !== false,
  set: (value) => {
    props.message.isFormattingEnabled = value;
  }
});

const titleInputRef = ref(null);
const isEditingTitle = ref(false);
const editedTitle = ref('');
const areFilesCollapsed = ref(true);

// Copy button text and title
const copyButtonText = computed(() => showCopySuccess.value ? '✓' : '📋');
const copyButtonTitle = computed(() => showCopySuccess.value ? 'Copied!' : 'Copy to clipboard');

const displayFiles = computed(() => {
  const root = props.message.projectRoot || props.projectRoot;
  if (!props.message.files || !root) {
    return [];
  }

  const summaryMap = new Map();
  if (props.message.analysisSnapshot) {
      props.message.analysisSnapshot.forEach(item => {
          summaryMap.set(item.filePath, item.summary);
      });
  }

  return Object.keys(props.message.files).map(path => ({
    originalPath: path,
    displayPath: path.replace(root, '').replace(/^[/\\]/, ''),
    summary: summaryMap.get(path)
  }));
});

const toggleCollapse = () => props.message.isCollapsed = !props.message.isCollapsed;
const formattedTimestamp = computed(() => new Date(props.message.timestamp).toLocaleTimeString());
const messageParts = computed(() => parseMessageContent(props.message.text));

const defaultTitle = computed(() => {
  if (props.message.role === 'user') {
    return 'User';
  }
  if (props.message.role === 'model') {
    if (props.message.provider && props.message.modelName) {
      const providerDisplayName = props.message.provider.charAt(0).toUpperCase() + props.message.provider.slice(1);
      return `${providerDisplayName} (${props.message.modelName})`;
    }
    return props.message.modelName || 'Model';
  }
  return '';
});

const displayTitle = computed(() => props.message.customTitle || defaultTitle.value);
const toggleFilesCollapse = () => areFilesCollapsed.value = !areFilesCollapsed.value;

const formattedDuration = computed(() => {
  if (props.message.role !== 'model' || !props.message.duration || props.message.isLoading) {
    return null;
  }
  const seconds = props.message.duration / 1000;
  return `${seconds.toFixed(2)}s`;
});

const startTitleEdit = () => {
  isEditingTitle.value = true;
  editedTitle.value = displayTitle.value;
  nextTick(() => titleInputRef.value?.focus());
};

const saveTitleEdit = () => {
  if (!isEditingTitle.value) return;
  const trimmedTitle = editedTitle.value.trim();
  isEditingTitle.value = false;
  const finalTitle = (trimmedTitle === '' || trimmedTitle === defaultTitle.value) ? null : trimmedTitle;
  if (finalTitle !== props.message.customTitle) {
    emit('save-title', { id: props.message.id, newTitle: finalTitle });
  }
};
const cancelTitleEdit = () => isEditingTitle.value = false;

const isRefactorPlan = computed(() => {
    if (props.message.role !== 'model' || props.message.isLoading) {
        return false;
    }
    const text = props.message.text.trim();
    return text.startsWith('File:') && text.includes('@@');
});

const parsedPlan = computed(() => {
    if (isRefactorPlan.value) {
        return parseRefactorPlan(props.message.text);
    }
    return null;
});

// Copy message content to clipboard
const copyMessageContent = async () => {
  try {
    // Get the plain text content (without formatting)
    const textToCopy = props.message.text;
    
    // Use the modern Clipboard API
    await navigator.clipboard.writeText(textToCopy);
    
    // Show success feedback
    showCopySuccess.value = true;
    
    // Clear any existing timeout
    if (copySuccessTimeout.value) {
      clearTimeout(copySuccessTimeout.value);
    }
    
    // Reset the success state after 2 seconds
    copySuccessTimeout.value = setTimeout(() => {
      showCopySuccess.value = false;
    }, 2000);
    
  } catch (err) {
    console.error('Failed to copy text: ', err);
    
    // Fallback for older browsers
    try {
      const textArea = document.createElement('textarea');
      textArea.value = props.message.text;
      textArea.style.position = 'fixed';
      textArea.style.left = '-999999px';
      textArea.style.top = '-999999px';
      document.body.appendChild(textArea);
      textArea.focus();
      textArea.select();
      
      const successful = document.execCommand('copy');
      document.body.removeChild(textArea);
      
      if (successful) {
        showCopySuccess.value = true;
        copySuccessTimeout.value = setTimeout(() => {
          showCopySuccess.value = false;
        }, 2000);
      } else {
        alert('Copy failed. Please copy the text manually.');
      }
    } catch (fallbackErr) {
      console.error('Fallback copy method failed: ', fallbackErr);
      alert('Copy failed. Please copy the text manually.');
    }
  }
};

// Cleanup timeout on component unmount
import { onUnmounted } from 'vue';
onUnmounted(() => {
  if (copySuccessTimeout.value) {
    clearTimeout(copySuccessTimeout.value);
  }
});
</script>

<style>
.chat-message { margin-bottom: 1rem; border: 1px solid var(--border-color); border-radius: 8px; }
.chat-message.user { background-color: #2e3136; border-color: #076ef3; }
.chat-message.model { background-color: #363a41; border-color: #0bda35; }
.message-header { display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 1rem; background-color: rgba(0, 0, 0, 0.1); cursor: pointer; }
.role-label-wrapper { flex-grow: 1; margin-right: 1rem; }
.role-label { text-transform: capitalize; cursor: text; padding: 2px 4px; border-radius: 3px; border: 1px solid transparent;
}
.reasoning-section {
  background-color: rgba(30,41, 59, 0.7);
  border: 1px solid #334155;
  border-radius: 6px;
  margin-bottom: 1rem;
  padding: 0.5rem;
}

.reasoning-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 0.25rem 0;
  user-select: none;
  color: #94a3b8;
  font-size: 0.9em;
}

.reasoning-content {
  margin-top: 0.5rem;
  padding: 0.5rem;
  background-color: rgba(15, 23, 42, 0.5);
  border-radius: 4px;
  border-left: 3px solid #3b82f6;
}

.reasoning-text {
  white-space: pre-wrap;
  font-family: 'Fira Code', monospace;
  font-size: 0.9em;
  line-height: 1.5;
  color: #cbd5e1;
}

.reasoning-tokens {
  font-size: 0.8em;
  color: #64748b;
  margin-left: auto;
}

.final-answer-section {
  margin-top: 1rem;
}

.answer-header {
  color: #10b981;
  font-size: 0.9em;
  margin-bottom: 0.5rem;
  padding-bottom: 0.25rem;
  border-bottom: 1px solid #374151;
}
.role-label:hover {
  background-color: rgba(255, 255, 255, 0.05);
  border-color: #555;
}

.title-edit-input {
  background-color: #3e4451;
  border: 1px solid #6d9ce8;
  color: #e0e0e0;
  border-radius: 3px;
  padding: 2px 4px;
  font-weight: bold;
  width: 80%;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
  font-size: 0.8em;
  color: #9e9e9e;
}

.message-body {
  padding: 1rem;
  border-top: 1px solid #444;
}

.message-files {
  background-color: rgba(0, 0, 0, 0.2);
  padding: 0.5rem 1rem;
  border-radius: 4px;
  margin-bottom: 1rem;
  font-size: 0.9em;
}

.files-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 4px 0;
  user-select: none;
}

.collapse-icon {
  width: 1rem;
  font-family: monospace;
}

.message-files ul {
  margin-top: 0.5rem;
  padding-left: 2rem;
  margin-bottom: 0;
  list-style-type: none;
}

.file-entry {
    display: flex;
    flex-direction: column;
    margin-bottom: 0.5rem;
}

.file-path {
    font-weight: 500;
}

.file-summary {
    margin: 2px 0 0 0;
    padding-left: 1rem;
    font-size: 0.9em;
    color: #b0bec5;
    font-style: italic;
}

.message-content {
  line-height: 1.6;
}

.action-btn {
  background: none;
  border: none;
  color: #9e9e9e;
  cursor: pointer;
  padding: 2px 4px;
  font-size: 1.2em;
  border-radius: 3px;
  transition: all 0.2s ease;
  min-width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.action-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.delete-btn:hover {
  color: #e57373;
}

/* Copy button specific styles */
.copy-btn {
  font-size: 1.1em;
  position: relative;
}

.copy-btn.copy-success {
  color: #4caf50;
  background-color: rgba(76, 175, 80, 0.1);
  transform: scale(1.1);
}

.copy-btn:hover:not(.copy-success) {
  color: #64b5f6;
  background-color: rgba(100, 181, 246, 0.1);
}

/* Tooltip for copy button */
.copy-btn::after {
  content: attr(title);
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  background-color: #333;
  color: white;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.8em;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s;
  z-index: 1000;
}

.copy-btn:hover::after {
  opacity: 1;
}

.formatting-toggle {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.9em;
}

.formatting-toggle label {
  cursor: pointer;
  user-select: none;
  color: #9e9e9e;
}

.formatting-toggle input {
  cursor: pointer;
}

.formatting-toggle:hover label {
  color: #fff;
}

.summary-indicator {
  font-size: 0.8em;
  color: #a0f0c0;
  font-style: italic;
  margin-left: 0.5rem;
}

.raw-text-content {
  white-space: pre-wrap;
  word-break: break-word;
  font-family: 'Fira Code', 'Courier New', monospace;
  font-size: 0.95em;
}

.generation-time {
  background-color: rgba(0, 0, 0, 0.2);
  padding: 2px 6px;
  border-radius: 4px;
  color: #a0f0c0;
  font-family: monospace;
}

.loading-indicator {
  display: inline-block;
}

.loading-indicator .dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #9e9e9e;
  animation: loading-blink 1.4s infinite both;
  margin: 0 2px;
}

.loading-indicator .dot:nth-child(2) {
  animation-delay: 0.2s;
}

.loading-indicator .dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes loading-blink {
  0%, 100% {
    opacity: 0.2;
  }
  20% {
    opacity: 1;
  }
}

/* Responsive adjustments */
@media (max-width: 768px) {
  .header-actions {
    gap: 0.5rem;
  }
  
  .action-btn {
    font-size: 1em;
    min-width: 20px;
    height: 20px;
  }
  
  .copy-btn::after {
    font-size: 0.7em;
    padding: 3px 6px;
  }
}
.reasoning-section {
  background-color: rgba(30, 41, 59, 0.7);
  border: 1px solid #334155;
  border-radius: 6px;
  margin-bottom: 1rem;
}

.reasoning-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 0.75rem;
  user-select: none;
}

.collapse-icon {
  width: 1rem;
  font-family: monospace;
}

.reasoning-content {
  padding: 0.75rem;
  background-color: rgba(15, 23, 42, 0.5);
  border-top: 1px solid #334155;
}

.reasoning-text {
  white-space: pre-wrap;
  font-family: 'Fira Code', monospace;
  font-size: 0.9em;
  line-height: 1.5;
}

.reasoning-tokens {
  font-size: 0.8em;
  color: #64748b;
  margin-left: auto;
}

.final-answer-section {
  margin-top: 1rem;
}

.answer-header {
  color: #10b981;
  font-size: 0.9em;
  margin-bottom: 0.5rem;
}
.chat-message.user .message-body,
.chat-message.model .message-body {
  font-size: var(--message-font-size, 14px);
}

/* Ensure code blocks maintain their own font size */
.chat-message.user .code-block-container,
.chat-message.model .code-block-container {
  font-size: 13px; /* Keep code blocks at fixed size */
}
.chat-message:focus {
  outline: 2px solid #4a90e2;
  outline-offset: -2px;
  background-color: rgba(74, 144, 226, 0.1);
}
/* Adjust raw text content font size */
.raw-text-content {
  font-size: var(--message-font-size, 14px);
  line-height: 1.4; /* Adjust line height for better readability */
}

/* Adjust reasoning text */
.reasoning-text {
  font-size: calc(var(--message-font-size, 14px) - 1px);
  line-height: 1.4;
}
</style>