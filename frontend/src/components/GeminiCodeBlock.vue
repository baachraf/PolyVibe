<template>
  <div class="code-block-container" :class="{ 'is-streaming': isStreaming }">
    <div class="header" @click="toggleCollapse">
      <div class="title-area">
        <span class="collapse-icon">{{ isCollapsed ? '►' : '▼' }}</span>
        <span class="language-name">{{ language || 'code' }}</span>
        <div v-if="isStreaming && isCollapsed" class="streaming-indicator" title="Receiving code..."></div>
      </div>
      <div class="header-buttons">
        <button
          v-if="hasContextFiles"
          @click.stop="applyToFile"
          class="apply-button"
          title="Apply to a local file"
          :disabled="isStreaming"
        >
          Apply
        </button>
        <button @click.stop="copyCode" class="copy-button" :disabled="isStreaming">
          {{ copyButtonText }}
        </button>
      </div>
    </div>
    <!-- Conditionally render code or a loading placeholder -->
    <pre v-if="!isCollapsed && !isStreaming"><code class="hljs" v-html="highlightedCode"></code></pre>
    <div v-if="!isCollapsed && isStreaming" class="streaming-placeholder">
      <div class="spinner"></div>
      <span>Receiving code...</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue';
import hljs from 'highlight.js';
import 'highlight.js/styles/atom-one-dark.css';

const props = defineProps({
  code: { type: String, required: true },
  language: { type: String, default: 'plaintext' },
  isStreaming: { type: Boolean, default: false },
  contextFiles: { type: Object, default: () => ({}) },
  projectRootForContext: { type: String, default: null }
});

const emit = defineEmits(['apply-to-file']);

const copyButtonText = ref('Copy');

// MODIFICATION: Always start collapsed, regardless of streaming state.
// This ensures that both new and historical code blocks are closed by default.
const isCollapsed = ref(true);

const toggleCollapse = () => {
    isCollapsed.value = !isCollapsed.value;
};

const hasContextFiles = computed(() => {
    return (props.contextFiles && Object.keys(props.contextFiles).length > 0);
});

const highlightedCode = computed(() => {
  if (props.isStreaming) return ''; // Don't highlight incomplete code
  const lang = props.language.toLowerCase();
  if (lang && hljs.getLanguage(lang)) {
    try {
      return hljs.highlight(props.code, { language: lang, ignoreIllegals: true }).value;
    } catch (e) { console.error(e); }
  }
  return hljs.highlightAuto(props.code).value;
});

const copyCode = () => {
  navigator.clipboard.writeText(props.code).then(() => {
    copyButtonText.value = 'Copied!';
    setTimeout(() => { copyButtonText.value = 'Copy'; }, 2000);
  }, err => {
    console.error('Failed to copy code: ', err);
    copyButtonText.value = 'Error';
    setTimeout(() => { copyButtonText.value = 'Copy'; }, 2000);
  });
};

const applyToFile = () => {
    emit('apply-to-file', {
        code: props.code,
        contextFiles: props.contextFiles,
        projectRoot: props.projectRootForContext,
        format: 'full'
    });
};
</script>

<style scoped>
.code-block-container { background-color: #282c34; border-radius: 8px; margin: 1em 0; overflow: hidden; border: 1px solid #3e4451; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 0.5em 1em; background-color: #21252b; color: #abb2bf; font-family: sans-serif; font-size: 0.85em; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #3e4451; cursor: pointer; user-select: none; }
.title-area { display: flex; align-items: center; gap: 0.5rem; }
.collapse-icon { font-family: monospace; width: 1em; text-align: center; }
.language-name { text-transform: lowercase; font-weight: bold; }
.header-buttons { display: flex; gap: 0.5rem; }
.copy-button, .apply-button { background-color: #3e4451; color: #abb2bf; border: none; border-radius: 5px; padding: 6px 10px; cursor: pointer; font-size: 0.9em; transition: background-color 0.2s, opacity 0.2s; }
.copy-button:hover, .apply-button:hover { background-color: #4f5663; }
.apply-button { background-color: #38703a; }
.apply-button:hover { background-color: #4a8a4f; }
pre { margin: 0; padding: 1em; overflow-x: auto; }
code.hljs { padding: 0; background-color: transparent; color: #abb2bf; font-family: 'Fira Code', 'Courier New', monospace; font-size: 14px; }
@keyframes spin { to { transform: rotate(360deg); } }
.streaming-indicator { width: 10px; height: 10px; border: 2px solid #9da5b4; border-top-color: transparent; border-radius: 50%; animation: spin 0.8s linear infinite; }
.header-buttons button:disabled { opacity: 0.5; cursor: not-allowed; }
.header-buttons button:disabled:hover { background-color: #3e4451; }
.apply-button:disabled:hover { background-color: #38703a;}
.streaming-placeholder { display: flex; align-items: center; justify-content: center; gap: 0.75rem; padding: 2em 1em; min-height: 50px; color: #9da5b4; font-family: sans-serif; font-size: 0.9em; }
.streaming-placeholder .spinner { width: 16px; height: 16px; border: 2px solid #5c6370; border-top-color: #9da5b4; border-radius: 50%; animation: spin 0.8s linear infinite; }
</style>
