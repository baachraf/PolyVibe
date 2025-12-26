<template>
  <div class="chat-footer-container">
    <!-- Main Controls Row -->
    <div class="main-controls-row">
      <!-- Left Side: Token Indicator, Enhance Button, Send Button -->
      <div class="left-controls-group">
        <!-- Token Indicator -->
        <div class="control-item token-indicator">
          Input Tokens: {{ formattedTokenCount }}
        </div>

        <!-- Preset Indicator -->
        <div v-if="activePresets.length > 0" class="control-item preset-indicator">
          {{ activePresets.length }} preset(s) active
        </div>

        <!-- Favorite Presets Bar -->
        <div v-if="favoritePresets.length > 0" class="favorite-presets-bar">
          <div
              v-for="preset in favoritePresets"
              :key="preset.name"
              class="favorite-preset-item"
              :style="{ '--preset-color': preset.color }"
          >
            <input
                type="checkbox"
                :id="'fav-preset-' + preset.name"
                :checked="activePresetNames.includes(preset.name)"
                @change="$emit('toggle-preset', preset.name)"
            />
            <label :for="'fav-preset-' + preset.name" :title="preset.tooltip || preset.name">{{ preset.name }}</label>
          </div>
        </div>

        <!-- Unified Enhance Button Group -->
        <div class="enhance-button-group">
          <button
              @click="handleEnhancePrompt"
              :disabled="isEnhancing || !promptText.trim()"
              title="Enhance prompt with AI"
              class="enhance-button-main"
          >
            ✨ Refine Pr.
          </button>
          <button
              @click.stop="openEnhanceSettings"
              title="Enhancement settings"
              class="enhance-button-settings"
          >
            ⚙️
          </button>
        </div>

        <!-- Send/Stop Button -->
        <button
            v-if="!isLoading"
            @click="$emit('send-prompt')"
            :disabled="isSendDisabled"
            title="Send"
            class="send-button"
        >
          Send
        </button>
        <button v-else @click="$emit('stop-generation')" class="stop-button">
          Stop
        </button>
      </div>

      <!-- Right Side: Context Refiner (conditional) -->
      <div v-if="analyzedFileCount > 0" class="right-controls-group">
        <div class="context-refiner">
          <button @click="$emit('open-refine-modal')" class="refine-context-btn">
            Refine Context ({{ promptContextFilePaths.length }} / {{ analyzedFileCount }} files)
          </button>
          <button @click="$emit('open-suggest-modal')" class="suggest-context-btn">
            Suggest Context
          </button>
          <span v-if="hasAnalysisCache" class="context-info context-suggestion-info">
            <span v-if="suggestedPaths.length > 0" class="suggestions-container">
                <span>Suggested:</span>
                <button
                    v-for="path in suggestedPaths"
                    :key="path"
                    class="suggestion-item"
                    :class="{ 'is-selected': isPathInContext(path) }"
                    @click="toggleSuggestedContext(path)"
                    :title="isPathInContext(path) ? `Remove '${getFileName(path)}' from context` : `Add '${getFileName(path)}' to context`"
                >
                  {{ getFileName(path) }}
                </button>
            </span>
            <span v-else-if="currentPrompt" class="suggestion-status">
                No specific context suggested.
            </span>
            <span v-else class="suggestion-status">
                Type a prompt to get context suggestions from your codebase index.
            </span>
          </span>
          <span v-else class="context-info" title="Only the refined context will be sent. Index your workspace in the File Explorer for context suggestions."></span>
        </div>
      </div>
    </div>

    <!-- Enhance Settings Modal -->
    <EnhancePromptModal
        v-show="isEnhanceSettingsVisible"
        :is-visible="isEnhanceSettingsVisible"
        :current-settings="enhancementSettings"
        @close="closeEnhanceSettings"
        @save-settings="handleSaveSettings"
    ></EnhancePromptModal>
  </div>
</template>

<script setup>
import {ref, watch, computed, onMounted} from 'vue';
import {debounce} from 'lodash-es';
import {countTokens} from '../services/api.js';
import * as api from '../services/api';
import EnhancePromptModal from './EnhancePromptModal.vue';

const props = defineProps({
  isLoading: Boolean,
  activePresets: {type: Array, default: () => []},
  analyzedFileCount: {type: Number, default: 0},
  promptContextFilePaths: {type: Array, default: () => []},
  projectRoot: {type: String, default: ''},
  favoritePresets: {type: Array, default: () => []},
  activePresetNames: {type: Array, default: () => []},
  selectedProvider: {type: String, default: ''},
  selectedModel: {type: String, default: ''},
  analysisCache: {type: Array, default: null},
  // The actual prompt text, to be passed down from App.vue
  promptText: {type: String, default: ''}
});

const emit = defineEmits(['send-prompt', 'stop-generation', 'open-refine-modal', 'open-suggest-modal', 'toggle-preset', 'add-context-files', 'remove-context-files', 'update:promptText']);

const tokenCount = ref(0);
const suggestedPaths = ref([]);

// Enhancement state
const isEnhancing = ref(false);
const isEnhanceSettingsVisible = ref(false);
const enhancementSettings = ref({
  level: 'basic',
  provider: '',
  model: ''
});

const handleEnhancePrompt = async () => {
  if (isEnhancing.value || !props.promptText.trim()) return;

  if (!enhancementSettings.value.provider || !enhancementSettings.value.model) {
    openEnhanceSettings();
    return;
  }

  isEnhancing.value = true;

  try {
    const response = await api.enhancePrompt({
      provider: enhancementSettings.value.provider,
      model_name: enhancementSettings.value.model,
      prompt: props.promptText, // Use promptText prop
      enhancement_level: enhancementSettings.value.level,
      projectRoot: props.projectRoot
    });
    // Assuming you want to update the parent's prompt with the enhanced one
    emit('update:promptText', response?.enhanced_prompt); // New emit for updating promptText
  } catch (error) {
    console.error('Failed to enhance prompt:', error);
    alert(`Error enhancing prompt: ${error.message}`);
  } finally {
    isEnhancing.value = false;
  }
};

const hasAnalysisCache = computed(() => props.analysisCache && props.analysisCache.length > 0);
const currentPrompt = computed(() => props.promptText.trim()); // Use promptText prop here

const isSendDisabled = computed(() => {
  return props.isLoading || isEnhancing.value || (props.promptText.trim().length === 0 && props.activePresets.length === 0);
});

const formattedTokenCount = computed(() => {
  if (tokenCount.value === -1) return 'Err';
  if (tokenCount.value >= 1000) {
    const kValue = tokenCount.value / 1000;
    // If integer, show without decimal, otherwise show one decimal
    if (Math.floor(kValue) === kValue) {
      return kValue.toFixed(0) + 'K';
    }
    return kValue.toFixed(1) + 'K';
  }
  return tokenCount.value.toString();
});


const updateTokenCount = async () => {
  if (!props.projectRoot || !props.selectedProvider || !props.selectedModel) {
    tokenCount.value = 0;
    return;
  }
  const hasContent = props.promptText.trim() || props.activePresets.length > 0 || props.promptContextFilePaths.length > 0;
  if (!hasContent) {
    tokenCount.value = 0;
    return;
  }

  try {
    // We need to reconstruct the final prompt here for token counting
    const beforePresets = props.activePresets.filter(p => p.position === 'before').map(p => p.content).join('\n\n');
    const afterPresets = props.activePresets.filter(p => p.position === 'after').map(p => p.content).join('\n\n');
    let finalPrompt = '';
    if (beforePresets) finalPrompt += beforePresets + '\n\n---\n\n';
    finalPrompt += props.promptText;
    if (afterPresets) finalPrompt += '\n\n---\n\n' + afterPresets;

    const currentTurnHistory = [{role: 'user', text: finalPrompt}];
    const response = await countTokens(
        props.selectedProvider,
        props.selectedModel,
        currentTurnHistory,
        '', // System prompt is managed in App.vue
        props.projectRoot,
        props.promptContextFilePaths
    );
    tokenCount.value = response.total_tokens;
  } catch (error) {
    console.error("Error counting tokens for prompt:", error);
    tokenCount.value = -1;
  }
};

const debouncedUpdateTokenCount = debounce(updateTokenCount, 500);

watch([() => props.promptText, () => props.activePresets, () => props.selectedProvider, () => props.selectedModel, () => props.projectRoot, () => props.promptContextFilePaths], () => {
  debouncedUpdateTokenCount();
}, {deep: true});

// Initial token count on mount
onMounted(() => {
  updateTokenCount();
});

const debouncedSuggestContext = debounce(async (promptText, cache) => {
  if (!promptText.trim() || !cache) {
    suggestedPaths.value = [];
    return;
  }
  try {
    const result = await api.suggestContext({
      promptText: promptText,
      projectRoot: props.projectRoot,
    });
    suggestedPaths.value = result;
  } catch (error) {
    console.error("Failed to get context suggestions:", error);
    suggestedPaths.value = [];
  }
}, 350);

watch([() => props.promptText, () => props.analysisCache], ([newPrompt, newCache]) => {
  if (hasAnalysisCache.value) {
    debouncedSuggestContext(newPrompt, newCache);
  } else {
    suggestedPaths.value = [];
  }
}, {deep: true});


const getFileName = (path) => {
  if (!path) return '';
  return path.split(/[/\\]/).pop();
};

const isPathInContext = (path) => {
  return props.promptContextFilePaths.includes(path);
};

const toggleSuggestedContext = (filePath) => {
  if (isPathInContext(filePath)) {
    emit('remove-context-files', [filePath]);
  } else {
    emit('add-context-files', [filePath]);
  }
};

const openEnhanceSettings = () => {
  isEnhanceSettingsVisible.value = true;
};

const closeEnhanceSettings = () => {
  isEnhanceSettingsVisible.value = false;
};

const handleSaveSettings = (settings) => {
  enhancementSettings.value = settings;
  // Potentially save these settings to local storage or user preferences
  // For now, they just update the local state.
  closeEnhanceSettings();
};
</script>

<style scoped>
.chat-footer-container {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 0.5rem 0.5rem 0.75rem;
  background-color: #2e3136;
  border: 2px solid #8e579e;
  border-radius: 8px;
  position: relative;
  z-index: 10;
  flex: none; /* Don't grow or shrink - maintain natural height */
  overflow-y: auto; /* Allow the whole component to scroll if needed */
  overflow-x: hidden; /* Prevent horizontal overflow */
  margin-top: 0; /* Fixed offset via spacer */
  width: 100%;
  box-sizing: border-box; /* Include padding and border in width */
  max-height: 200px; /* Limit height to prevent excessive expansion */
}

.main-controls-row {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  min-width: 0; /* Allow shrinking below intrinsic width */
  width: 100%; /* Fill footer container */
}

.control-item {
  font-size: 0.8em;
  color: #b0b3b8;
  background-color: #262a32;
  padding: 6px 10px;
  border-radius: 4px;
  text-align: center;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.spacer {
  flex-grow: 1;
}

.send-button, .stop-button {
  border: none;
  border-radius: 6px;
  padding: 10px 20px;
  cursor: pointer;
  font-weight: bold;
  white-space: nowrap;
  transition: all 0.2s;
  height: 42px; /* FIXED HEIGHT */
  box-sizing: border-box;
}

.send-button {
  background-color: #4a71a3;
  color: white;
}

.send-button:hover:not(:disabled) {
  background-color: #5a81b3;
}

.send-button:disabled {
  background-color: #555;
  cursor: not-allowed;
  opacity: 0.7;
}

.stop-button {
  background-color: #b73a3a;
  color: white;
}

.stop-button:hover {
  background-color: #c74a4a;
}

.context-refiner {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 8px;
  background-color: #333942;
  border: 1px solid #4a71a3;
  border-radius: 8px;
  width: 100%;
  box-sizing: border-box;
  min-width: 0; /* Allow shrinking below intrinsic width */
}

.refine-context-btn {
  background-color: #38703a;
  border: 1px solid #4a8a4f;
  padding: 8px 12px;
  border-radius: 6px;
  color: white;
  cursor: pointer;
  font-weight: 500;
  flex-shrink: 0;
}

.refine-context-btn:hover {
  background-color: #4a8a4f;
}

.suggest-context-btn {
  background-color: #a16207;
  border: 1px solid #ca8a04;
  padding: 8px 12px;
  border-radius: 6px;
  color: white;
  cursor: pointer;
  font-weight: 500;
  flex-shrink: 0;
}

.suggest-context-btn:hover {
  background-color: #b9791c;
}

.context-info {
  font-size: 0.8em;
  color: #b0b3b8;
  flex-grow: 1;
  min-width: 0;
  cursor: help;
}

.context-info[title] {
  border-bottom: 1px dotted #b0b3b8;
  min-height: 1em; /* Ensure hover area */
}

.context-suggestion-info {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.suggestion-status {
  font-style: italic;
}

.suggestions-container {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  overflow: hidden;
}

.suggestion-item {
  background-color: #3a5373;
  color: #e0e0e0;
  border: 1px solid #4a71a3;
  border-radius: 4px;
  padding: 2px 8px;
  font-size: 0.9em;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.2s, border-color 0.2s, color 0.2s;
  white-space: nowrap;
}

.suggestion-item:hover {
  background-color: #4a71a3;
}

.suggestion-item.is-selected {
  background-color: #16a34a;
  border-color: #22c55e;
  color: #f0fdf4;
}

.suggestion-item.is-selected:hover {
  background-color: #15803d;
  border-color: #16a34a;
}

.favorite-presets-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  padding: 4px;
  min-width: 0; /* Allow shrinking below intrinsic width */
}

.bar-title {
  font-size: 0.8em;
  font-weight: bold;
  color: #b0b3b8;
  margin-right: 0.5rem;
  white-space: nowrap;
}

.favorite-preset-item {
  display: flex;
  align-items: center;
  gap: 0.2rem;
  background-color: #262a32;
  padding: 3px 6px;
  border-radius: 4px;
  border-left: 2px solid var(--preset-color, #555);
  transition: background-color 0.2s;
}

.favorite-preset-item:has(input:checked) {
  background-color: color-mix(in srgb, var(--preset-color, #555) 20%, #262a32);
}

.favorite-preset-item label {
  font-size: 0.8em;
  color: #d1d5db;
  cursor: pointer;
  user-select: none;
  white-space: nowrap;
}

.favorite-preset-item input {
  cursor: pointer;
}


.enhance-button-group {
  display: flex;
  align-items: center;
  border-radius: 0;
  height: 42px;
  box-sizing: border-box;
  gap: 2px;
  margin-right: -0.5rem;
}

.enhance-button-main,
.enhance-button-settings {
  background: none;
  border: none;
  color: white;
  cursor: pointer;
  font-weight: bold;
  height: 100%;
  box-sizing: border-box;
  transition: background-color 0.2s;
}

.enhance-button-main {
  background-color: #4a71a3;
  border: none;
  border-top-left-radius: 10px;
  border-bottom-left-radius: 10px;
  border-top-right-radius: 0;
  border-bottom-right-radius: 0;
  color: white;
  cursor: pointer;
  font-weight: bold;
  height: 100%;
  box-sizing: border-box;
  transition: all 0.2s;
  padding: 0 16px;
  font-size: 0.9rem;
}

.enhance-button-main:hover {
  background-color: #5a81b3;
}

.enhance-button-main:disabled {
  background-color: #555;
  cursor: not-allowed;
  opacity: 0.7;
}

.enhance-button-settings {
  background-color: #4a71a3;
  border: none;
  border-top-left-radius: 0;
  border-bottom-left-radius: 0;
  border-top-right-radius: 10px;
  border-bottom-right-radius: 10px;
  color: white;
  font-size: 1.1em;
  padding: 0 12px;
  height: 100%;
  box-sizing: border-box;
  transition: all 0.2s;
}

.enhance-button-settings:hover {
  background-color: #5a81b3;
}

.enhance-button-group:has(button:disabled) {
  opacity: 0.7;
  cursor: not-allowed;
}

/* New layout styles */
.left-controls-group {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  flex-grow: 1; /* Allow this group to grow */
  min-width: 0;
}

.right-controls-group {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  min-width: 0; /* Allow shrinking below intrinsic width */
}



/* Adjust context-refiner for right side layout */
.right-controls-group .context-refiner {
  width: auto; /* Don't force full width */
  min-width: 0;
  flex-shrink: 1;
}

/* Responsive behavior */
@media (max-width: 1200px) {
  .main-controls-row {
    gap: 0.5rem;
  }

  .left-controls-group {
    gap: 0.5rem;
  }
}

@media (max-width: 768px) {
  .main-controls-row {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .left-controls-group, .right-controls-group {
    width: 100%;
  }

  .right-controls-group .context-refiner {
    width: 100%;
  }


}

</style>
