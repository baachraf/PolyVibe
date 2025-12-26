<template>
  <div id="app-container">



    <!-- Left Panel -->
    <div ref="leftPanelRef" class="panel left-panel" :class="{ 'visible': isLeftPanelVisible }" :style="{ width: isLeftPanelVisible ? leftPanelWidth : '0px' }">
      <div class="panel-content-wrapper">
        <FileExplorer
          ref="fileExplorerRef"
          :project-root="projectRoot"
          :selected-paths="selectedFilePaths"
          :session-file-sets="activeSession?.fileSets || []"
          :ignore-patterns="activeSession?.ignorePatterns || []"
          @set-root="handleSetRoot"
          @update-selection="handleUpdateSelection"
          @view-file="handleViewFile"
          @load-set-and-root="handleLoadSetAndRoot"
          @update-filesets="handleUpdateFilesets"
          @update-ignore-patterns="handleUpdateIgnorePatterns"
        />
      </div>
    </div>
    <div v-if="isLeftPanelVisible" class="resizer" @mousedown="startResizeLeft" />

    <!-- Main Content -->
    <main class="main-content">
      <!-- YOUR ORIGINAL HEADER IS UNTOUCHED -->
      <div class="main-header">
        <div class="header-left">
          <button class="panel-toggle" @click="toggleLeftPanel">{{ isLeftPanelVisible ? '‹' : '›' }}</button>
          <span class="header-title" :title="activeSession?.name">{{ activeSession?.name || 'PolyVibe' }}</span>
        </div>

<!-- Replace the existing header-center section with this: -->
<div v-if="activeSession?.interfaceMode !== 'terminal'" class="header-center">
  <button @click="handleClearChat" class="header-btn" title="Clear Chat History">Clear Chat</button>
  <!-- Font Size Controls -->
  <div class="font-size-controls">
    <button @click="decreaseFontSize" class="header-btn" title="Decrease Font Size">A-</button>
    <span class="font-size-display">{{ fontSize }}px</span>
    <button @click="increaseFontSize" class="header-btn" title="Increase Font Size">A+</button>
  </div>
  <button @click="handleToggleAllMessages" class="header-btn">
    {{ areAllMessagesCollapsed ? 'Expand All' : 'Collapse All' }}
  </button>
  <button
    @click="openSummarizeModal"
    :disabled="!activeSession || activeSession.messages.length === 0"
    title="Summarize entire chat history"
    class="header-btn summarize-btn"
  >
    📝 Summarize
  </button>
  <div class="scroll-buttons">
    <button @click="scrollToTop" title="Scroll to Top" class="header-btn">▲ Top</button>
    <button @click="scrollToBottom" title="Scroll to Bottom" class="header-btn">▼ Bottom</button>
  </div>
  <button
    @click="handleToggleTerminalMode(activeSession.id)"
    title="Switch to Terminal Mode"
    class="header-btn"
    :disabled="!activeSession"
  >
    🖥️ Terminal
  </button>
</div>
<div class="header-right">
  <button class="panel-toggle" @click="toggleRightPanel">{{ isRightPanelVisible ? '›' : '‹' }}</button>
</div>
</div>

<!-- CONDITIONAL RENDERING: GUI vs Terminal -->
<div v-if="activeSession" style="flex-grow: 1; display: flex; flex-direction: column; overflow: hidden; min-height: 0;">
  <!-- GUI Mode -->
  <div v-show="activeSession.interfaceMode === 'gui'" style="flex-grow: 1; display: flex; flex-direction: column; overflow: visible; min-height: 0;">
    <!-- RESIZABLE CONTENT AREA (CHAT + INPUT) -->
    <div ref="resizableWrapper" class="resizable-content-wrapper">
      <!-- 1. TOP PANE: WRAPPER FOR CHAT HISTORY -->
      <div class="chat-history-wrapper" ref="chatArea" :style="{ height: chatAreaHeightPx + 'px' }">
        <ChatHistory
          ref="chatHistoryRef"
          :messages="activeSession?.messages || []"
          :project-root="projectRoot"
          :font-size="fontSize"
          @delete-message="handleDeleteMessage"
          @rerun-prompt="handleRerunPrompt"
          @save-title="handleSaveTitle"
          @apply-code-to-file="handleApplyCode"
          @branch-from-here="handleBranchFromHere"
          @branch-to-here="handleBranchToHere"
          @accept-solution="handleAcceptSolution"
        />
        <!-- New vertical resize icon inside chat history area -->
        <div class="resize-icon" @mousedown="startResizeChat">⇳</div>
      </div>

      <!-- BOTTOM PANE: PROMPT INPUT (TEXT AREA ONLY) -->
      <div class="input-area">
        <PromptInput
          ref="promptInputRef"
          :is-loading="isLoading"
          :prompt-text="promptText"
          :context-file-paths="promptContextFilePaths"
          @update:promptText="promptText = $event"
          @send-prompt="handleSendPrompt"
        />
      </div>
    </div>

    <!-- SPACER BETWEEN RESIZABLE AREA AND FOOTER -->
    <div class="footer-spacer" />

    <!-- FIXED FOOTER WITH CONTROLS (OUTSIDE RESIZABLE AREA) -->
    <ChatFooter
      :is-loading="isLoading"
      :active-presets="activePresets"
      :favorite-presets="favoritePresets"
      :active-preset-names="activePresetNames"
      :analyzed-file-count="selectedFilePaths.length"
      :prompt-context-file-paths="promptContextFilePaths"
      :project-root="projectRoot"
      :selected-provider="selectedProvider"
      :selected-model="selectedModel"
      :analysis-cache="activeSession?.analysisCache"
      :prompt-text="promptText"
      @update:promptText="promptText = $event"
      @toggle-preset="togglePresetActive"
      @open-refine-modal="isRefineModalVisible = true"
      @open-suggest-modal="handleOpenSuggestModal"
      @add-context-files="handleAddContextFiles"
      @remove-context-files="handleRemoveContextFiles"
      @send-prompt="handleSendPromptFromFooter"
      @stop-generation="stopGeneration"
    />
  </div>

  <!-- Terminal Mode -->
  <div v-show="activeSession.interfaceMode === 'terminal'" class="terminal-fullscreen">
    <TerminalInterface
      :session-id="activeSession.id"
      :project-root="projectRoot"
      :terminal-history="activeSession.terminalHistory || []"
      @switch-to-gui="switchToGUI"
      @update-terminal-history="handleUpdateTerminalHistory"
    />
  </div>
</div>

<!-- No Session Selected -->
<div v-else class="welcome-screen">
  <div class="welcome-message">
    <h2>PolyVibe</h2>
    <p>Create a new session or select an existing one to get started</p>
    <button @click="handleNewSession" class="header-btn" style="margin-top: 1rem; padding: 0.5rem 1rem; font-size: 1rem;">
      Create New Session
    </button>
  </div>
</div>
</main>

<!-- Right Panel -->
<div v-if="isRightPanelVisible" class="resizer" @mousedown="startResizeRight" />
<div ref="rightPanelRef" class="panel right-panel" :class="{ 'visible': isRightPanelVisible }" :style="{ width: isRightPanelVisible ? rightPanelWidth : '0px' }">
  <div class="panel-content-wrapper">
    <div class="right-panel-group model-generation-group">
        <div class="collapsible-header" @click="isModelGenerationCollapsed = !isModelGenerationCollapsed">
          <h4 class="section-title">Model & Generation</h4>
          <span class="collapse-toggle">{{ isModelGenerationCollapsed ? '▶' : '▼' }}</span>
        </div>
        <div v-if="!isModelGenerationCollapsed" class="collapsible-content">
              <div class="setting-row-flex">
                <div class="setting-item-flex provider-item">
                  <label for="provider-select" class="setting-label">Provider</label>
                  <select id="provider-select" v-model="selectedProvider" class="model-select-right-panel" :disabled="isLoading">
                    <option v-if="Object.keys(appConfig).length === 0" value="" disabled>Loading...</option>
                    <option v-for="(provider, key) in appConfig" :key="key" :value="key">
                      {{ provider.displayName }}
                    </option>
                  </select>
                </div>

                <div class="setting-item-flex model-item">
                  <label for="model-select" class="setting-label">Model</label>
                  <select id="model-select" v-model="selectedModel" class="model-select-right-panel" :disabled="isLoading || !isCurrentProviderConfigured">
                    <option v-if="!selectedProvider" value="" disabled>Select Provider...</option>
                    <option v-else-if="!isCurrentProviderConfigured" value="" disabled>API Key Required</option>
                    <option v-else-if="modelsLoadingState === 'loading'" value="" disabled>Loading models...</option>
                    <option v-else-if="modelsLoadingState === 'error'" value="" disabled>Failed to load models</option>
                    <option v-else-if="models.length === 0" value="" disabled>No models available</option>
                    <option v-for="model in models" :key="model.name" :value="model.name">
                      {{ model.name.includes('/') ? model.name.split('/').pop() : model.name }}
                    </option>
                  </select>
                   <button v-if="modelsLoadingState === 'error'" @click="fetchModelsForProvider(selectedProvider, 'main')" class="retry-btn">Retry</button>
                </div>
              </div>

              <!-- START: API Key Input Section -->
              <div class="setting-row-flex api-key-section">
                <div class="setting-item-flex api-key-item">
                  <label :for="`api-key-input-${selectedProvider}`" class="setting-label">
                    {{ appConfig[selectedProvider]?.displayName || 'Selected' }} API Key
                  </label>
                  <div class="api-key-wrapper">
                    <input
                      :id="`api-key-input-${selectedProvider}`"
                      :type="isApiKeyVisible[selectedProvider] ? 'text' : 'password'"
                      class="api-key-input"
                      v-model="userApiKeys[selectedProvider]"
                      :placeholder="isCurrentProviderConfigured ? '•••••••••••••••• (configured)' : 'Enter your API key'"
                      :disabled="isLoading || isSavingKey"
                      @keyup.enter="saveApiKey(selectedProvider)"
                    />
                    <button @click="toggleApiKeyVisibility(selectedProvider)" class="visibility-toggle" :disabled="!selectedProvider" type="button" :title="isApiKeyVisible[selectedProvider] ? 'Hide API key' : 'Show API key'">
                      <span v-if="isApiKeyVisible[selectedProvider]">👁️‍🗨️</span>
                      <span v-else>👁️</span>
                    </button>
                  </div>
                </div>
                 <button @click="saveApiKey(selectedProvider)" class="save-key-btn" :disabled="!userApiKeys[selectedProvider] || isSavingKey || !selectedProvider" type="button">
                    {{ isSavingKey ? 'Saving...' : (isCurrentProviderConfigured ? 'Update Key' : 'Save Key') }}
                  </button>
              </div>
              <!-- END: API Key Input Section -->

              <div v-if="selectedModelDetails" class="model-details">
                  In: {{ formatTokens(selectedModelDetails.input_token_limit) }} /
                  Out: {{ formatTokens(selectedModelDetails.output_token_limit) }}
              </div>

              <label for="system-prompt" class="setting-label" style="margin-top: 0.5rem;">System Prompt</label>
              <textarea
                  v-if="activeSession"
                  id="system-prompt"
                  class="system-prompt-textarea"
                  :value="activeSession.system_prompt"
                  @input="handleSystemPromptChange"
                  placeholder="Define the assistant's role, persona, and instructions..."
                  rows="4"
              ></textarea>

              <div class="generation-settings" v-if="activeSession?.generationConfig && selectedProviderConfig">
                <div v-for="(row, rowIndex) in groupedGenerationSettings" :key="rowIndex" class="setting-row dynamic">
                  <div v-for="setting in row" :key="setting.key" class="setting-item" :class="[setting.type === 'slider' ? 'slider-item' : 'number-item', { 'full-width': row.length === 1 }]">
                    <label :for="`setting-${setting.key}`" :title="setting.info">
                      {{ setting.label }}: {{ typeof activeSession.generationConfig[setting.key] === 'number' ? activeSession.generationConfig[setting.key].toFixed(setting.key === 'max_output_tokens' ? 0 : 2) : activeSession.generationConfig[setting.key] }}
                    </label>
                    <input v-if="setting.type === 'slider'"
                      :id="`setting-${setting.key}`"
                      type="range"
                      :min="setting.min"
                      :max="setting.max"
                      :step="setting.step"
                      :value="activeSession.generationConfig[setting.key]"
                      @input="handleGenerationConfigChange(setting.key, $event.target.value)"
                      :disabled="isLoading"
                    >
                    <input v-if="setting.type === 'number'"
                      :id="`setting-${setting.key}`"
                      type="number"
                      :min="setting.min"
                      :max="setting.max"
                      :step="setting.step || 1"
                      :value="activeSession.generationConfig[setting.key]"
                      @input="handleGenerationConfigChange(setting.key, $event.target.value)"
                      :disabled="isLoading"
                      class="setting-input"
                    >
                  </div>
                </div>
              </div>
            </div>
        </div>

        <div class="right-panel-group codebase-index-group">
            <div class="collapsible-header" @click="isCodebaseIndexCollapsed = !isCodebaseIndexCollapsed">
              <h4 class="section-title">Codebase Index</h4>
              <span class="collapse-toggle">{{ isCodebaseIndexCollapsed ? '▶' : '▼' }}</span>
            </div>
            <div v-if="!isCodebaseIndexCollapsed" class="collapsible-content">
              <CodebaseIndexPanel v-if="projectRoot" :project-root="projectRoot" :active-session="activeSession" />
              <div v-else class="analysis-status-empty">
                Set a project root to enable indexing.
              </div>
            </div>
        </div>


        <div class="right-panel-group session-manager-group">
          <div class="collapsible-header" @click="isSessionManagerCollapsed = !isSessionManagerCollapsed">
            <h4 class="section-title">Session Manager</h4>
            <span class="collapse-toggle">{{ isSessionManagerCollapsed ? '▶' : '▼' }}</span>
          </div>
          <div v-if="!isSessionManagerCollapsed" class="collapsible-content">
            <SessionManager
              :sessions="sessions"
              :active-session-id="activeSession?.id"
              :active-session="activeSession"
              @new-session="handleNewSession"
              @switch-session="switchSessionAsync"
              @delete-session="handleDeleteSession"
              @rename-session="renameSession"
              @duplicate-session="duplicateSession"
              @update-session="updateSession"
              @save-session="handleSaveSession"

              @toggle-terminal-mode="handleToggleTerminalMode"
            />
          </div>
        </div>
        <div class="right-panel-group preset-manager-group">
          <div class="collapsible-header" @click="isPresetManagerCollapsed = !isPresetManagerCollapsed">
            <h4 class="section-title">Preset Manager</h4>
            <span class="collapse-toggle">{{ isPresetManagerCollapsed ? '▶' : '▼' }}</span>
          </div>
          <div v-if="!isPresetManagerCollapsed" class="collapsible-content">
            <PresetManager
                :presets="presets"
                :active-preset-names="activePresetNames"
                @add-preset="addPreset"
                @update-preset="updatePreset"
                @request-delete-preset="handleRequestDeletePreset"
                @toggle-preset="togglePresetActive"
                @toggle-favorite="togglePresetFavorite"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Modals -->
    <SaveSessionModal v-if="saveSessionModal.isVisible" :is-visible="saveSessionModal.isVisible" :default-file-name="saveSessionModal.defaultFileName" :session-name="sessions.find(s => s.id === saveSessionModal.sessionId)?.name || ''" @close="closeSaveSessionModal" @save="executeSaveSession"/>
    <TargetFileModal

    v-if="targetFileModal.isVisible"
    :files="targetFileModal.files"
    :code="targetFileModal.code"
    :project-root="targetFileModal.projectRoot"
    @select="handleTargetFileSelected"
    @close="closeTargetFileModal"
    @file-created="handleFileCreated"
    @update-selection="handleUpdateSelection"

    />
    <FileViewerModal
      v-if="fileViewerModal.isVisible"
      :file-path="fileViewerModal.filePath"
      :file-content="fileViewerModal.fileContent"
      @close="closeFileViewerModal"
      @save="handleSaveFile"
    />
    <RefineContextModal v-if="isRefineModalVisible" :available-file-paths="selectedFilePaths" :selected-file-paths="promptContextFilePaths"
                        :file-token-counts="contextFileTokenCounts" @close="isRefineModalVisible = false"
                        @update-selection="promptContextFilePaths = $event"/>
    <ConfirmationModal v-if="confirmationModal.isVisible" :title="confirmationModal.title" :message="confirmationModal.message" :status="confirmationModal.status" :result-message="confirmationModal.resultMessage" :is-error="confirmationModal.isError" @close="closeConfirmationModal" @confirm="handleConfirmAction"/>
    <SuggestContextModal v-if="isSuggestContextModalVisible" :suggestions="suggestedFiles" :project-root="projectRoot" @close="isSuggestContextModalVisible = false" @select-files="handleSelectSuggestedFiles" />
    <SummarizeChatModal
      v-if="isSummarizeModalVisible"
      :messages="activeSession?.messages || []"
      :current-provider="selectedProvider"
      :current-model="selectedModel"
      @close="isSummarizeModalVisible = false"
      @accept-summary="handleAcceptSummary"
    />

  </div>
</template>
<script setup>

import GitControlModal from './components/GitControlModal.vue';

const isGitModalVisible = ref(false);

const fontSize = ref(14); // Default font size
const minFontSize = 10;
const maxFontSize = 24;

// Font size methods
const increaseFontSize = async () => {
  if (fontSize.value < maxFontSize) {
    fontSize.value += 1;
    await saveFontSize();
  }
};

const decreaseFontSize = async () => {
  if (fontSize.value > minFontSize) {
    fontSize.value -= 1;
    await saveFontSize();
  }
};

const saveFontSize = async () => {
  try {
    const currentSettings = await api.getGeneralSettings();
    await api.saveGeneralSettings({
      ...currentSettings,
      chatFontSize: fontSize.value
    });
  } catch (error) {
    console.warn("Could not save font size to centralized storage:", error.message);
  }
};

const scrollToTop = () => {
  if (chatArea.value) {
    chatArea.value.scrollTo({ top: 0, behavior: 'smooth' });
  }
};

const scrollToBottom = () => {
  if (chatArea.value) {
    chatArea.value.scrollTo({ top: chatArea.value.scrollHeight, behavior: 'smooth' });
  }
};



// Load saved font size from centralized storage on mount
onMounted(async () => {
  try {
    const settings = await api.getGeneralSettings();
    if (settings && settings.chatFontSize) {
      fontSize.value = settings.chatFontSize;
    }
  } catch (error) {
    console.warn("Could not load general settings, using default font size:", error.message);
  }
});
const readAssistantConfig = async (projectRoot) => {
  try {
    return await api.getProjectConfig(projectRoot);
  } catch (error) {
    console.warn("Could not read project config:", error.message);
    return null;
  }
};

import { ref, onMounted, nextTick, computed, reactive, watch } from 'vue';
import { debounce } from 'lodash-es';
import FileExplorer from './components/FileExplorer.vue';
import ChatHistory from './components/ChatHistory.vue';
import PromptInput from './components/PromptInput.vue';
import ChatFooter from './components/ChatFooter.vue';
import SessionManager from './components/SessionManager.vue';
import PresetManager from './components/PresetManager.vue';
import TargetFileModal from './components/TargetFileModal.vue';
import FileViewerModal from './components/FileViewerModal.vue';
import RefineContextModal from './components/RefineContextModal.vue';
import ConfirmationModal from './components/ConfirmationModal.vue';
import SaveSessionModal from './components/SaveSessionModal.vue';
import SummarizeChatModal from './components/SummarizeChatModal.vue';
import { useSessions } from './composables/useSessions.js';
import { usePresets } from './composables/usePresets.js';
import * as api from './services/api.js';
import TerminalInterface from './components/TerminalInterface.vue';
import CodebaseIndexPanel from './components/CodebaseIndexPanel.vue';
import SuggestContextModal from './components/SuggestContextModal.vue';

// Component Refs
const fileExplorerRef = ref(null);
const isNewSessionRequestPending = ref(false);

// Collapsible Panel States
const isModelGenerationCollapsed = ref(false);
const isAnalysisSettingsCollapsed = ref(false);
const isCodebaseIndexCollapsed = ref(false);
const isEnhanceSettingsCollapsed = ref(false);
const isSessionManagerCollapsed = ref(false);
const isPresetManagerCollapsed = ref(false);

const appConfig = ref({});
const selectedProvider = ref('');
const models = ref([]);
const selectedModel = ref('');
const savedFileSets = ref([]);
const modelsLoadingState = ref('idle'); // 'idle', 'loading', 'error'
const enhanceProvider = ref('');
const enhanceModels = ref([]);
const enhanceModel = ref('');
const enhanceModelsLoadingState = ref('idle'); // 'idle', 'loading', 'error'
const promptText = ref('');

// --- START: API Key State ---
const userApiKeys = reactive({});
const isApiKeyVisible = reactive({});
const configuredProviders = ref(new Set());
const isSavingKey = ref(false);
const isCurrentProviderConfigured = computed(() => configuredProviders.value.has(selectedProvider.value));
// --- END: API Key State ---

const chatHistoryRef = ref(null);

const {
  sessions, activeSessionId, activeSession, createNewSession, switchSession, deleteSession, renameSession, addMessageToSession,
  deleteMessageInSession: baseDeleteMessage, updateMessageInSession, loadSessionsFromDisk, updateSession, toggleAllMessagesInSession, clearMessagesInSession,
  acceptSolutionInSession, toggleSessionInterfaceMode, updateTerminalHistory
} = useSessions();
const {
  presets, activePresetNames, activePresets, favoritePresets, loadPresetsFromDisk, addPreset, updatePreset, deletePreset, togglePresetActive, togglePresetFavorite
} = usePresets();

const promptInputRef = ref(null);
const leftPanelRef = ref(null);
const rightPanelRef = ref(null);
const leftPanelWidth = ref('400px');
const rightPanelWidth = ref('480px');
const isLeftPanelVisible = ref(false);
const isRightPanelVisible = ref(false);
const projectRoot = computed(() => activeSession.value?.projectRoot);
const selectedFilePaths = computed(() => activeSession.value?.selectedFilePaths || []);
const isLoading = ref(false);
let abortController = null;
const minLeftPanelWidth = Math.round(250 * 1.005 * 1.5); // 377
const minRightPanelWidth = Math.round(250 * 1.0075 * 1.5 * 1.1); // 416
const maxPanelWidth = 800;
const isRefineModalVisible = ref(false);
const isSuggestContextModalVisible = ref(false);
const isSummarizeModalVisible = ref(false);
const suggestedFiles = ref({});
const promptContextFilePaths = ref([]);
const contextFileTokenCounts = ref({});
const saveSessionModal = reactive({ isVisible: false, sessionId: null, defaultFileName: '' });
const targetFileModal = reactive({ isVisible: false, files: {}, code: '', projectRoot: '', format: 'full' });
const fileViewerModal = reactive({
  isVisible: false,
  filePath: '',
  fileContent: '',
  isEditing: false
});const confirmationModal = reactive({
  isVisible: false, title: '', message: '', onConfirm: () => {},
  status: 'confirm', resultMessage: '', isError: false,
});
const refactorModal = reactive({
  isVisible: false,
  plan: null,
});

const selectedProviderConfig = computed(() => appConfig.value[selectedProvider.value] || null);
const selectedModelDetails = computed(() => models.value.find(m => m.name === selectedModel.value) || null);
const dynamicGenerationSettings = computed(() => {
  if (!selectedProviderConfig.value?.settings) return [];
  const settings = JSON.parse(JSON.stringify(selectedProviderConfig.value.settings));
  const maxTokensSetting = settings.find(s => s.key === 'max_output_tokens' || s.key === 'max_tokens');
  if (maxTokensSetting && selectedModelDetails.value?.output_token_limit > 0) {
    maxTokensSetting.max = selectedModelDetails.value.output_token_limit;
  }
  return settings;
});

const groupedGenerationSettings = computed(() => {
  const settings = dynamicGenerationSettings.value;
  if (!settings) return [];
  const result = [];
  for (let i = 0; i < settings.length; i += 2) {
      result.push(settings.slice(i, i + 2));
  }
  return result;
});

const switchToGUI = () => {
  if (activeSession.value) {
    toggleSessionInterfaceMode(activeSession.value.id);
  }
};

const handleToggleTerminalMode = (sessionId) => {
  toggleSessionInterfaceMode(sessionId);
};

const handleUpdateTerminalHistory = (newHistory) => {
  if (activeSession.value) {
    updateTerminalHistory(activeSession.value.id, newHistory);
  }
};

const trackDeepSeekUsage = async (sessionId, promptText, responseText) => {
  const session = sessions.value.find(s => s.id === sessionId);
  if (!session || session.provider !== 'deepseek') return;

  // Initialize balance if not exists
  if (!session.balanceInfo) {
    await initializeSessionBalance(session);
  }

  // Calculate approximate token usage (you can make this more accurate later)
  const promptTokens = Math.ceil(promptText.length / 4); // Rough estimate: 1 token ≈ 4 characters
  const responseTokens = Math.ceil(responseText.length / 4);
  const totalTokens = promptTokens + responseTokens;

  // DeepSeek pricing (adjust based on actual pricing)
  // Example: $1 per 1M tokens = $0.000001 per token
  const costPerToken = 0.000001;
  const cost = totalTokens * costPerToken;

  // Update session balance
  const updatedBalanceInfo = {
    ...session.balanceInfo,
    used_balance: session.balanceInfo.used_balance + cost,
    remaining_balance: session.balanceInfo.session_start_balance - (session.balanceInfo.used_balance + cost),
    transactions: [
      ...session.balanceInfo.transactions,
      {
        timestamp: new Date().toISOString(),
        prompt_tokens: promptTokens,
        response_tokens: responseTokens,
        total_tokens: totalTokens,
        cost: cost,
        prompt_preview: promptText.substring(0, 100) + '...' // Store first 100 chars for reference
      }
    ]
  };
  updateSession(session.id, { balanceInfo: updatedBalanceInfo });

  console.log(`DeepSeek usage tracked: ${totalTokens} tokens, cost: $${cost.toFixed(6)}`);
  console.log(`Session used: $${session.balanceInfo.used_balance.toFixed(6)}, Remaining: $${session.balanceInfo.remaining_balance.toFixed(6)}`);
};

const debouncedSaveProjectState = debounce(async () => {
    if (!activeSessionId.value) return;

    // Deep-serialize the sessions to ensure Vue reactivity doesn't interfere
    const serializedSessions = JSON.parse(JSON.stringify(sessions.value));
    const stateToSave = {
      workspace: {
          activeId: activeSessionId.value,
          selectedProvider: selectedProvider.value,
          selectedModel: selectedModel.value,
          activePresetNames: activePresetNames.value,
          isLeftPanelVisible: isLeftPanelVisible.value,
          isRightPanelVisible: isRightPanelVisible.value,
          leftPanelWidth: leftPanelWidth.value,
          rightPanelWidth: rightPanelWidth.value,
          enhanceProvider: enhanceProvider.value,
          enhanceModel: enhanceModel.value,
          promptContextFilePaths: promptContextFilePaths.value,
      },
        presets: JSON.parse(JSON.stringify(presets.value)),
        sessions: serializedSessions // ← THIS INCLUDES session.fileSets FOR EACH SESSION
    };

    console.log("DEBUG: Saving session with data:", {
      sessionId: activeSessionId.value,
      sessionsCount: serializedSessions.length,
      activeSession: serializedSessions.find(s => s.id === activeSessionId.value),
      messagesCount: serializedSessions.find(s => s.id === activeSessionId.value)?.messages?.length || 0
    });

    try {
        // Save as session data instead of project state
        await api.saveSession(activeSessionId.value, stateToSave);
        console.log("DEBUG: Session state saved to centralized storage for session:", activeSessionId.value);
    } catch (error) {
        console.error("Failed to save session state:", error);
    }
}, 1000);

watch([
    activeSessionId, selectedProvider, selectedModel,
    isLeftPanelVisible, isRightPanelVisible, leftPanelWidth, rightPanelWidth,
    enhanceProvider, enhanceModel, promptContextFilePaths
], debouncedSaveProjectState);

// Watch reactive arrays/objects with deep watching
watch(sessions, debouncedSaveProjectState, { deep: true });
watch(presets, debouncedSaveProjectState, { deep: true });
watch(activePresetNames, debouncedSaveProjectState, { deep: true });

watch(() => fileExplorerRef.value?.isRootModalOpen, (isOpen, wasOpen) => {
    if (wasOpen && !isOpen && isNewSessionRequestPending.value) {
        isNewSessionRequestPending.value = false;
    }
});

// Update the initializeProject function to use the config
const initializeProject = async (rootPath, options = {}) => {
    const { createDefaultSession = true } = options;
    try {
        console.log("DEBUG: Attempting to load project state from disk for:", rootPath);
        const projectState = await api.loadProjectState(rootPath);
        const validSessions = projectState.sessions || [];

        // SINGLE SOURCE OF TRUTH: Get config from backend
        const assistantConfig = await readAssistantConfig(rootPath);

        loadSessionsFromDisk(validSessions, projectState.workspace.activeSessionId);
        loadPresetsFromDisk(projectState.presets, projectState.workspace.activePresetNames, rootPath);

        const ws = projectState.workspace;
        isLeftPanelVisible.value = ws.isLeftPanelVisible ?? true;
        isRightPanelVisible.value = ws.isRightPanelVisible ?? true;
        leftPanelWidth.value = ws.leftPanelWidth || '352px';
        rightPanelWidth.value = ws.rightPanelWidth || '403px';

        // USE BACKEND CONFIG - backend handles defaults
        selectedProvider.value = ws.selectedProvider || assistantConfig.default_provider;
        enhanceProvider.value = ws.enhanceProvider || assistantConfig.default_enhance_provider;

        promptContextFilePaths.value = ws.promptContextFilePaths || [];

        await Promise.all([
          fetchModelsForProvider(selectedProvider.value, 'main'),
          fetchModelsForProvider(enhanceProvider.value, 'enhance')
        ]);

        // USE BACKEND CONFIG - backend handles defaults
        selectedModel.value = ws.selectedModel || assistantConfig.default_model;
        enhanceModel.value = ws.enhanceModel || assistantConfig.default_enhance_model;

        if (sessions.value.length === 0 && createDefaultSession) {
            _createNewSessionWithDefaults(rootPath, assistantConfig);
        } else if (!activeSession.value && sessions.value.length > 0) {
            switchSession(sessions.value[0].id);
        }

    } catch (error) {
        console.warn("Could not load project state from disk. Initializing a fresh project.", error.message);

        // SINGLE SOURCE OF TRUTH: Get config from backend for fresh project too
        const assistantConfig = await readAssistantConfig(rootPath);

        loadSessionsFromDisk([], null);
        loadPresetsFromDisk([], [], rootPath);

        isLeftPanelVisible.value = true;
        isRightPanelVisible.value = true;

        // USE BACKEND CONFIG - backend handles defaults
        selectedProvider.value = assistantConfig.default_provider;
        enhanceProvider.value = assistantConfig.default_enhance_provider;

        await Promise.all([
          fetchModelsForProvider(selectedProvider.value, 'main'),
          fetchModelsForProvider(enhanceProvider.value, 'enhance')
        ]);

        // USE BACKEND CONFIG - backend handles defaults
        selectedModel.value = assistantConfig.default_model;
        enhanceModel.value = assistantConfig.default_enhance_model;

        promptContextFilePaths.value = [];

        if (createDefaultSession) {
            _createNewSessionWithDefaults(rootPath, assistantConfig);
        }
    }
};

function validateAndCorrectGenerationConfig() {
    if (!activeSession.value || !selectedProviderConfig.value) return;
    const defaultConfig = getDefaultGenerationConfig(selectedProvider.value);
    const currentConfig = activeSession.value.generationConfig || {};
    const newConfig = { ...defaultConfig, ...currentConfig };
    const settings = dynamicGenerationSettings.value;
    if (!settings || settings.length === 0) return;
    for (const setting of settings) {
        const key = setting.key;
        if (newConfig[key] === undefined) continue;
        let value = newConfig[key];
        if (setting.max !== undefined && value > setting.max) { value = setting.max; }
        if (setting.min !== undefined && value < setting.min) { value = setting.min; }
        newConfig[key] = value;
    }
    updateSession(activeSession.value.id, { generationConfig: newConfig });
}

function getDefaultGenerationConfig(provider) {
    const config = appConfig.value[provider];
    if (!config) return {};
    const defaultConfig = {};
    for (const setting of config.settings) {
        defaultConfig[setting.key] = setting.default;
    }
    return defaultConfig;
}

const handleNewSession = () => {
    isNewSessionRequestPending.value = true;
    if (fileExplorerRef.value) {
        fileExplorerRef.value.openChangeRootModal();
    } else {
        console.error("FileExplorer component reference is not available.");
        isNewSessionRequestPending.value = false;
    }
};

const handleDeleteSession = async (sessionId) => {
  try {
    // Delete from backend storage first
    await api.deleteSession(sessionId);
    console.log(`DEBUG: Session ${sessionId} deleted from backend storage`);

    // Then delete from local state
    deleteSession(sessionId);

    // Force immediate save after deletion to update other sessions
    debouncedSaveProjectState.flush();

    return true; // Return success for SessionManager
  } catch (error) {
    console.error("Failed to delete session:", error);
    alert(`Failed to delete session: ${error.message}`);
    return false;
  }
};
const _createNewSessionWithDefaults = async (rootPath, assistantConfig) => {
  if (!rootPath) {
    alert("Cannot create a new session without a project root.");
    return;
  }

  const newSession = createNewSession({
    name: `Session ${sessions.value.length + 1}`,
    provider: selectedProvider.value,
    model: selectedModel.value,
    generationConfig: getDefaultGenerationConfig(selectedProvider.value),
    projectRoot: rootPath,
    selectedFilePaths: [],
    system_prompt: "You are an expert software engineer. Write clean, efficient, well-documented code.",
    fileSets: [] // MAKE SURE THIS IS INCLUDED
  });

  // Initialize balance for DeepSeek sessions
  if (selectedProvider.value === 'deepseek') {
    initializeSessionBalance(newSession);
  }

  // Save the last session ID when creating a new session
  try {
    await fetch('http://127.0.0.1:8001/project/session/set-last', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: newSession.id }),
    });
  } catch (error) {
    console.warn("Failed to save last session ID:", error);
  }

  // FIX: Force immediate save and wait for it to complete
  await debouncedSaveProjectState.flush();

  // Double-check by triggering another save after a brief delay
  setTimeout(() => {
    debouncedSaveProjectState();
  }, 100);
};
// Also update the file explorer callback to handle the async function
const handleSetRoot = async (newRootPath) => {
  if (isNewSessionRequestPending.value) {
    await _createNewSessionWithDefaults(newRootPath); // Add await
    isNewSessionRequestPending.value = false;
  } else {
    // If project root is the same, just update the session's project root
    // Don't reload everything from disk
    if (projectRoot.value === newRootPath) {
      console.log("DEBUG: Same project root, skipping re-initialization");
      if (activeSession.value) {
        updateSession(activeSession.value.id, { projectRoot: newRootPath });
      }
      return;
    }

    // Save project root to centralized storage
    try {
      const currentSettings = await api.getGeneralSettings();
      await api.saveGeneralSettings({ ...currentSettings, lastProjectRoot: newRootPath });
    } catch (error) {
      console.warn("Could not save last project root to centralized storage:", error.message);
    }
    await initializeProject(newRootPath);
  }
};

const fetchModelsForProvider = async (provider, type = 'main') => {
    if (!provider) {
        console.warn(`No provider specified for ${type} models`);
        return;
    }

    let stateRef, modelsRef;

    // Determine which state and models array to use based on type
    if (type === 'main') {
        stateRef = modelsLoadingState;
        modelsRef = models;
    } else if (type === 'analysis') {
        // This case is no longer used but kept to avoid breaking changes if called accidentally
        console.warn("fetchModelsForProvider called with deprecated type 'analysis'");
        return;
    } else if (type === 'enhance') {
        stateRef = enhanceModelsLoadingState;
        modelsRef = enhanceModels;
    } else {
        console.error(`Unknown model type: ${type}`);
        return;
    }

    // Check if provider is configured before trying to fetch
    if (!configuredProviders.value.has(provider)) {
        console.log(`Provider ${provider} not configured, skipping model fetch for ${type}`);
        modelsRef.value = [];
        stateRef.value = 'idle';
        return;
    }

    try {
        stateRef.value = 'loading';
        console.log(`Fetching models for ${provider} (${type})...`);

        const fetchedModels = await api.getModelsForProvider(provider);
        modelsRef.value = fetchedModels || [];
        stateRef.value = 'idle';

        console.log(`Loaded ${modelsRef.value.length} models for ${provider} (${type})`);

        // Auto-select first model if none is selected and we have models
        if (modelsRef.value.length > 0) {
            if (type === 'main' && (!selectedModel.value || !modelsRef.value.some(m => m.name === selectedModel.value))) {
                selectedModel.value = modelsRef.value[0].name;
                console.log(`Auto-selected model: ${selectedModel.value} for main provider`);
            } else if (type === 'enhance' && (!enhanceModel.value || !modelsRef.value.some(m => m.name === enhanceModel.value))) {
                enhanceModel.value = modelsRef.value[0].name;
                console.log(`Auto-selected model: ${enhanceModel.value} for enhance provider`);
            }
        } else {
            console.warn(`No models available for ${provider} (${type})`);

            // Clear selected model no models available
            if (type === 'main') {
                selectedModel.value = '';
            } else if (type === 'enhance') {
                enhanceModel.value = '';
            }
        }
    } catch (error) {
        console.error(`Failed to load models for ${provider} (${type}):`, error);
        modelsRef.value = [];
        stateRef.value = 'error';

        // Clear selected model on error
        if (type === 'main') {
            selectedModel.value = '';
        } else if (type === 'enhance') {
            enhanceModel.value = '';
        }
    }
};

// Add this loading state
const isSwitchingSession = ref(false);

// Create an async wrapper for session switching
// Update session switching to handle balance
// In App.vue, modify the switchSessionAsync function

const switchSessionAsync = async (sessionId) => {
  if (isSwitchingSession.value) return;
  isSwitchingSession.value = true;

  try {
    switchSession(sessionId);
    const session = sessions.value.find(s => s.id === sessionId);

    if (session?.provider === 'deepseek' && !session.balanceInfo) {
      await initializeSessionBalance(session);
    }

    // Save the last session ID when switching sessions
    try {
      await fetch('http://127.0.0.1:8001/project/session/set-last', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      });
    } catch (error) {
      console.warn("Failed to save last session ID:", error);
    }

    // --- ADD THIS: Scroll to bottom after switching ---
    await nextTick();
    scrollToChatBottom();

  } catch (error) {
    console.error('Error during session switch:', error);
  } finally {
    isSwitchingSession.value = false;
  }
};

const resetToWelcomeState = async () => {
    console.warn("Resetting application to a clean state. Please set a new project root.");
    loadSessionsFromDisk([], null);
    loadPresetsFromDisk([], [], 'reset');
    savedFileSets.value = [];
    // Remove last project root from centralized storage
    try {
      const currentSettings = await api.getGeneralSettings();
      delete currentSettings.lastProjectRoot;
      await api.saveGeneralSettings(currentSettings);
    } catch (error) {
      console.warn("Could not clear last project root from centralized storage:", error.message);
    }
};

// In App.vue, inside the onMounted hook

// In App.vue, inside the onMounted hook

onMounted(async () => {
    try {
        const [config, keyStatus] = await Promise.all([api.getAppConfig(), api.getApiKeyStatus()]);
        appConfig.value = config;
        configuredProviders.value = new Set(keyStatus.configured_providers);
    } catch (error) {
        console.error("Failed to load app configuration or key status:", error);
        alert("Fatal Error: Could not load app configuration from the backend.");
        return;
    }

    // Try to get last session from centralized storage
    try {
      console.log("DEBUG: Getting last session...");
      const { last_session_id, session_exists } = await api.getLastSession();
      console.log("DEBUG: Last session result:", { last_session_id, session_exists });
      if (last_session_id && session_exists) {
        console.log("DEBUG: Loading ALL sessions...");
        // Load ALL sessions (not just the last one)
        const sessionState = await api.loadAllSessions();
        console.log("DEBUG: All sessions loaded:", sessionState);
        console.log("DEBUG: Sessions array:", sessionState.sessions);
        console.log("DEBUG: Sessions count:", sessionState.sessions?.length || 0);
        // Initialize project with the last session's data
        if (sessionState) {
          // Load sessions from the loaded state
          console.log("DEBUG: About to call loadSessionsFromDisk with:", sessionState.sessions);
          loadSessionsFromDisk(sessionState.sessions || [], sessionState.workspace?.activeId);
          console.log("DEBUG: After loadSessionsFromDisk, sessions.value:", sessions.value);
          console.log("DEBUG: Active session ID:", activeSessionId.value);
          console.log("DEBUG: Active session object:", activeSession.value);
          console.log("DEBUG: Active session messages:", activeSession.value?.messages);
          console.log("DEBUG: Active session selectedFilePaths:", activeSession.value?.selectedFilePaths);
          // Load presets from the loaded state
          loadPresetsFromDisk(sessionState.presets || [], sessionState.workspace?.activePresetNames || [], null);

          // Restore workspace settings
          const ws = sessionState.workspace || {};
          isLeftPanelVisible.value = ws.isLeftPanelVisible ?? true;
          isRightPanelVisible.value = ws.isRightPanelVisible ?? true;
          leftPanelWidth.value = ws.leftPanelWidth || '352px';
          rightPanelWidth.value = ws.rightPanelWidth || '403px';
          selectedProvider.value = ws.selectedProvider || 'deepseek';
          selectedModel.value = ws.selectedModel || 'deepseek-coder';
          enhanceProvider.value = ws.enhanceProvider || 'deepseek';
          enhanceModel.value = ws.enhanceModel || 'deepseek-chat';
          promptContextFilePaths.value = ws.promptContextFilePaths || [];
          activePresetNames.value = ws.activePresetNames || [];

          // Load models for the providers
          await Promise.all([
            fetchModelsForProvider(selectedProvider.value, 'main'),
            fetchModelsForProvider(enhanceProvider.value, 'enhance')
          ]);

          // If there are sessions and one should be active, switch to it
          if (sessionState.sessions && sessionState.sessions.length > 0) {
            const activeId = sessionState.workspace?.activeId || sessionState.sessions[0].id;
            console.log("DEBUG: About to switch to session:", activeId);
            switchSession(activeId);
            console.log("DEBUG: After switchSession, activeSession:", activeSession.value);
            console.log("DEBUG: After switchSession, messages:", activeSession.value?.messages);

            // --- SCROLL TO THE BOTTOM TO SHOW THE LATEST MESSAGE ---
            await nextTick();
            scrollToChatBottom(); // This function scrolls DOWN
          }

          // Force save after loading to ensure persistence tracking works
          await nextTick();
          debouncedSaveProjectState.flush();
        }
      } else {
        // If there's no last session, we initialize the app without a project root
        // The user will create a new session when they're ready
        console.log("No previous session found. App started without project root.");
        // Initialize with empty state
        loadSessionsFromDisk([], null);
        loadPresetsFromDisk([], [], null);

        // --- NEW: Automatically open the "Create New Session" modal ---
        handleNewSession();
      }
    } catch (error) {
      console.error("Error loading last session. Starting fresh.", error);
      // Initialize with empty state on error
      loadSessionsFromDisk([], null);
      loadPresetsFromDisk([], [], null);

      // --- NEW: Automatically open the "Create New Session" modal ---
      handleNewSession();
    }
});// ADD THIS MIGRATION FUNCTION

watch(() => activeSession.value?.id, (newId, oldId) => {
  if (newId && newId !== oldId) {
    const session = sessions.value.find(s => s.id === newId);
    if (session) {
        selectedProvider.value = session.provider || Object.keys(appConfig.value)[0] || '';
        selectedModel.value = session.model || '';
        validateAndCorrectGenerationConfig();
        promptContextFilePaths.value = [...session.selectedFilePaths];
        nextTick(() => {
            calculateAndUpdateSessionTokens(newId);
            if (resizableWrapper.value) {
                const currentHeight = chatAreaHeightPx.value;
                const wrapperHeight = resizableWrapper.value.clientHeight;
                if (currentHeight === 0 || currentHeight > wrapperHeight) {
                    chatAreaHeightPx.value = wrapperHeight * 0.75;
                }
            }
        });
    }
  }
}, { immediate: true });

watch(selectedProvider, async (newProvider, oldProvider) => {
  if (!newProvider) return;

  if (isCurrentProviderConfigured.value) {
    await fetchModelsForProvider(newProvider, 'main');
  } else {
    models.value = [];
  }

  if (newProvider === oldProvider) return;

  if (activeSession.value) {
    updateSession(activeSession.value.id, { provider: newProvider });
  }
  const sessionModel = activeSession.value?.model;
  const sessionModelIsValid = sessionModel && models.value.some(m => m.name === sessionModel);
  if (sessionModelIsValid) {
    selectedModel.value = sessionModel;
  } else {
    selectedModel.value = models.value[0]?.name || '';
    if (activeSession.value) {
      updateSession(activeSession.value.id, { generationConfig: getDefaultGenerationConfig(newProvider) });
    }
  }
  validateAndCorrectGenerationConfig();
});

watch(selectedModel, (newModel) => {
  if (activeSession.value && newModel) {
    let updatedConfig = { ...activeSession.value.generationConfig };
    const newModelDetails = models.value.find(m => m.name === newModel);
    const providerSettings = selectedProviderConfig.value?.settings;
    if (newModelDetails?.output_token_limit > 0 && providerSettings && updatedConfig) {
      const maxTokensSetting = providerSettings.find(s => s.key === 'max_output_tokens' || s.key === 'max_tokens');
      if (maxTokensSetting) {
        updatedConfig = { ...updatedConfig, [maxTokensSetting.key]: newModelDetails.output_token_limit };
      }
    }
    updateSession(activeSession.value.id, {
      model: newModel,
      generationConfig: updatedConfig
    });
    validateAndCorrectGenerationConfig();
  }
});

watch(enhanceProvider, async (newProvider) => {
    if (newProvider) {
        await fetchModelsForProvider(newProvider, 'enhance');
        enhanceModel.value = enhanceModels.value[0]?.name || '';
    }
});

let tokenUpdateTimeout = null;
const debouncedTokenUpdate = (sessionId) => { clearTimeout(tokenUpdateTimeout); tokenUpdateTimeout = setTimeout(() => { calculateAndUpdateSessionTokens(sessionId); }, 750); };
watch(() => activeSession.value?.system_prompt, () => { if (activeSession.value) debouncedTokenUpdate(activeSession.value.id); });
watch(promptContextFilePaths, () => { if (activeSession.value) debouncedTokenUpdate(activeSession.value.id); }, { deep: true });

let contextTokenUpdateTimeout = null;
const updateContextFileTokenCounts = async () => {
  if (selectedFilePaths.value.length === 0 || !projectRoot.value || !selectedProvider.value || !selectedModel.value) { contextFileTokenCounts.value = {}; return; }
  const currentCounts = { ...contextFileTokenCounts.value };
  const pathsToUpdate = selectedFilePaths.value.filter(p => currentCounts[p] === undefined);
  if (pathsToUpdate.length === 0) return;
  const counts = { ...currentCounts };
  const promises = pathsToUpdate.map(async (filePath) => {
    try {
      const fileData = await api.readFile(filePath, projectRoot.value);
      const fileContextForTokenCount = `--- ${filePath.split(/[/\\]/).pop()} ---\n${fileData.content}\n---`;
      const response = await api.countTokens(selectedProvider.value, selectedModel.value, [], fileContextForTokenCount, projectRoot.value);
      counts[filePath] = response.total_tokens;
    } catch (e) { console.error(`Failed to count tokens for ${filePath}`, e); counts[filePath] = -1; }
  });
  await Promise.all(promises);
  contextFileTokenCounts.value = counts;
};
watch(() => [selectedFilePaths.value,
  selectedProvider.value, selectedModel.value], () =>
{ clearTimeout(contextTokenUpdateTimeout); contextTokenUpdateTimeout = setTimeout(updateContextFileTokenCounts, 300); },
    { deep: true, immediate: true });



// import { ref, reactive, onMounted /* ... other imports ... */ } from 'vue';
// import * as api from './api.js'; // Make sure your api functions are imported

// You probably have your activeSession defined somewhere here, like this:
// const activeSession = ref(null); or const sessions = reactive({...})

/**
 * Builds the final system prompt by combining the base prompt with context from selected files.
 * This is the corrected function for Vue 3's Composition API.
 */
async function buildFinalSystemPrompt() {
  // IMPORTANT: In <script setup>, you don't use `this`.
  // You access your reactive state variables directly.
  // If `activeSession` is a `ref`, you MUST use `.value`.
  const session = activeSession.value;

  if (!session) {
    console.error("buildFinalSystemPrompt called without an active session.");
    return ""; // Return an empty string if there's no session
  }

  let finalSystemPrompt = session.system_prompt || '';
  const contextFiles = session.promptContextFilePaths || [];

  // If there are no context files, just return the base prompt.
  if (contextFiles.length === 0) {
    return finalSystemPrompt;
  }

  try {
    console.log("Building file context from:", contextFiles);
    let fileContextString = "\n\n--- CONTEXT FILES ---\n";

    const fileReadPromises = contextFiles.map(fileOrPath => {
      // The logic to handle both string and object formats
      const relativePath = (typeof fileOrPath === 'object' && fileOrPath?.relativePath)
                            ? fileOrPath.relativePath
                            : fileOrPath;

      if (!relativePath || typeof relativePath !== 'string') {
        console.warn("Skipping invalid item in context:", fileOrPath);
        return Promise.resolve(null);
      }

      // Call the imported api function directly, without `this`.
      return api.readFile(session.project_root, relativePath)
        .then(result => ({
          path: relativePath,
          content: result.content,
          success: true
        }))
        .catch(error => {
          console.error(`Failed to read context file: ${relativePath}`, error);
          return { path: relativePath, success: false, error };
        });
    });

    const fileResults = await Promise.all(fileReadPromises);

    fileResults.forEach(result => {
      if (result && result.success) {
        fileContextString += `--- START OF FILE ${result.path} ---\n`;
        fileContextString += `${result.content}\n`;
        fileContextString += `--- END OF FILE ${result.path} ---\n\n`;
      }
    });

    finalSystemPrompt += fileContextString;

  } catch (error) {
    console.error("Error building file context:", error);
    throw new Error("Failed to build file context. Message not sent.");
  }

  return finalSystemPrompt; // This `return` is now correctly inside a function.
}


const executePrompt = async (finalUserPrompt, systemPromptForAPI, filesForThisTurn, contextFilePaths) => {
  if (!finalUserPrompt.trim() && activePresets.value.length === 0) return;
  if (!selectedProvider.value || !selectedModel.value) {
    alert("Please select a provider and model, and ensure the API key is set.");
    return;
  }

  // Clear the prompt text input now that we're proceeding with sending
  promptText.value = '';
  isLoading.value = true;
  const startTime = performance.now();
  abortController = new AbortController();

  const userMessage = {
    id: Date.now(),
    role: 'user',
    text: finalUserPrompt,
    files: filesForThisTurn,
    timestamp: new Date().toISOString(),
    projectRoot: activeSession.value.projectRoot
  };
  addMessageToSession(activeSession.value.id, userMessage);

  const modelMessageId = Date.now() + 1;
  const modelMessagePlaceholder = {
    id: modelMessageId,
    role: 'model',
    text: '',
    reasoning: '', // NEW: Add reasoning field
    reasoningTokens: 0, // NEW: Track reasoning tokens
    timestamp: new Date().toISOString(),
    isLoading: true,
    duration: null,
    provider: selectedProvider.value,
    modelName: selectedModel.value,
  };
  addMessageToSession(activeSession.value.id, modelMessagePlaceholder);

  await nextTick();
  scrollToChatBottom();

  const historyForAPI = activeSession.value.messages.filter(m => !m.isError && m.id !== modelMessageId).map(m => ({
    role: m.role,
    text: m.text
  }));

  await api.generateReply({
    provider: selectedProvider.value,
    model_name: selectedModel.value,
    history: historyForAPI,
    system_prompt: systemPromptForAPI,
    generationConfig: activeSession.value.generationConfig,
    projectRoot: activeSession.value.projectRoot,
    contextFilePaths: contextFilePaths, // Pass contextFilePaths here
    signal: abortController.signal,

    onChunk: (content, type = 'answer') => {
      const message = activeSession.value?.messages.find(m => m.id === modelMessageId);
      if (message) {
        if (type === 'reasoning') {
          // Add to reasoning section
          message.reasoning += content;
        } else {
          // Add to final answer
          message.text += content;
        }

        if (chatHistoryRef.value?.isAtBottom()) {
          nextTick(scrollToChatBottom);
        }
      }
    },

    onDone: () => {
      const duration = performance.now() - startTime;
      const message = activeSession.value?.messages.find(m => m.id === modelMessageId);
      if (message) {
        message.isLoading = false;
        message.duration = duration;

        // Calculate reasoning tokens if available
        if (message.reasoning && activeSession.value.provider === 'deepseek') {
          message.reasoningTokens = Math.ceil(message.reasoning.length / 4); // Rough estimate
        }

        // Track DeepSeek usage
        if (activeSession.value.provider === 'deepseek' && message.text) {
          trackDeepSeekUsage(
            activeSession.value.id,
            finalUserPrompt,
            message.text
          );
        }
      }
      isLoading.value = false;
      abortController = null;
      calculateAndUpdateSessionTokens(activeSession.value.id);
    },

    onError: (error) => {
      const duration = performance.now() - startTime;
      const message = activeSession.value?.messages.find(m => m.id === modelMessageId);
      if (message) {
        message.text += `\n\n**Error:** ${error.message || 'An unknown error occurred.'}`;
        message.isError = true;
        message.isLoading = false;
        message.duration = duration;
      }
      isLoading.value = false;
      abortController = null;
    }
  });
};
const calculateAndUpdateSessionTokens = async (sessionId) => {
    const session = sessions.value.find(s => s.id === sessionId);
    if (!session || !session.projectRoot || !session.provider || !session.model || !configuredProviders.value.has(session.provider)) { if (session) updateSession(sessionId, { tokenCount: 0 }); return; }
    try {
        const historyForAPI = session.messages.filter(m => !m.isError).map(m => ({ role: m.role, text: m.text }));
        const allFilePathsInHistory = new Set();
        session.messages.forEach(msg => { if (msg.files) { Object.keys(msg.files).forEach(path => allFilePathsInHistory.add(path)); } });
        const systemPrompt = await buildFinalSystemPrompt(Array.from(allFilePathsInHistory));
        if (systemPrompt === null) throw new Error("Failed to build system prompt.");
        const response = await api.countTokens(session.provider, session.model, historyForAPI, systemPrompt, session.projectRoot);
        updateSession(sessionId, { tokenCount: response.total_tokens });
    } catch (error) { console.error(`Token count failed for session ${sessionId}:`, error); updateSession(sessionId, { tokenCount: -1 }); }
};

const initializeSessionBalance = async (session) => {
  if (session.provider === 'deepseek') {
    // Get current account balance
    try {
      const accountBalance = await api.getDeepSeekBalance();
      const totalBalance = parseFloat(accountBalance.total_balance || 0);

      // Initialize session balance tracking
      const newBalanceInfo = {
        session_start_balance: totalBalance,
        used_balance: 0,
        remaining_balance: totalBalance,
        transactions: []
      };
      updateSession(session.id, { balanceInfo: newBalanceInfo });

      console.log(`Session ${session.id} balance initialized: $${totalBalance}`);
    } catch (error) {
      console.error('Failed to initialize session balance:', error);
      // Initialize with zero if we can't get account balance
      const newBalanceInfo = {
        session_start_balance: 0,
        used_balance: 0,
        remaining_balance: 0,
        transactions: []
      };
      updateSession(session.id, { balanceInfo: newBalanceInfo });
    }
  }
};

// NEW, CORRECTED VERSION in App.vue
const handleSendPrompt = async (userPrompt, emittedContextFilePaths) => {
  // 1. Basic Validation
  if (!userPrompt || typeof userPrompt !== 'string' || userPrompt.trim() === '') {
    console.error("handleSendPrompt received an invalid prompt:", userPrompt);
    return;
  }

  // 2. Identify files to include
  // Use the paths currently sitting in the prompt input context
  const pathsToInclude = emittedContextFilePaths ? [...emittedContextFilePaths] : [...promptContextFilePaths.value];
  console.log("DEBUG: App.vue - pathsToInclude before building system prompt:", pathsToInclude);

  // 3. Build the System Prompt (Injects file content for the LLM)
  // This uses your existing helper function.
  isLoading.value = true; // Set loading while reading files
  const finalSystemPrompt = await buildFinalSystemPrompt(pathsToInclude);

  if (finalSystemPrompt === null) {
      // buildFinalSystemPrompt encountered an error reading files.
      isLoading.value = false;
      return;
  }

  // 4. Create a snapshot of files for the UI Chat History
  // We need to read them into an object { "path": "content" }
  const filesSnapshot = {};
  if (pathsToInclude.length > 0) {
      try {
          // We already read them in step 3, but we need them as an object for the message history.
          // A quick re-read ensures the history has the exact state sent.
          const promises = pathsToInclude.map(async (path) => {
             const result = await api.readFile(path, projectRoot.value);
             filesSnapshot[path] = result.content;
          });
          await Promise.all(promises);
      } catch (error) {
          console.error("Error snapshotting files for history:", error);
          alert("Failed to read context files for chat history.");
          isLoading.value = false;
          return;
      }
  }

  // 5. Execute with ALL required arguments
  // Note: executePrompt sets isLoading=true again, which is fine.
  await executePrompt(
      userPrompt,         // arg 1: finalUserPrompt
      finalSystemPrompt,  // arg 2: systemPromptForAPI (User system prompt + Context Files)
      filesSnapshot,      // arg 3: filesForThisTurn (For UI display)
      pathsToInclude      // arg 4: contextFilePaths
  );

  // Optional: Clear context after successful send?
  // promptContextFilePaths.value = [];
};

const buildFinalPromptWithPresets = (basePrompt) => {
  if (!basePrompt || typeof basePrompt !== 'string') {
    return basePrompt || '';
  }
  const beforePresets = activePresets.value.filter(p => p.position === 'before');
  const afterPresets = activePresets.value.filter(p => p.position === 'after');
  let finalPrompt = '';
  if (beforePresets.length > 0) {
    finalPrompt += beforePresets.map(p => p.content).join('\n\n') + '\n\n';
  }
  finalPrompt += basePrompt.trim();
  if (afterPresets.length > 0) {
    finalPrompt += '\n\n' + afterPresets.map(p => p.content).join('\n\n');
  }
  return finalPrompt.trim();
};

const handleSendPromptFromFooter = async () => {
  const finalPrompt = buildFinalPromptWithPresets(promptText.value);
  await handleSendPrompt(finalPrompt, promptContextFilePaths.value);
};


const handleAddContextFiles = (filePathsToAdd) => { promptContextFilePaths.value = Array.from(new Set([...promptContextFilePaths.value, ...filePathsToAdd])); };
const handleRemoveContextFiles = (filePathsToRemove) => { const removeSet = new Set(filePathsToRemove); promptContextFilePaths.value = promptContextFilePaths.value.filter(p => !removeSet.has(p)); };
const handleUpdateFilesets = (newFilesets) => {
  // Instead of updating global file sets, update the current session
  if (activeSession.value) {
    updateSession(activeSession.value.id, { fileSets: newFilesets });

    // FIX: Force immediate save after file set changes
    debouncedSaveProjectState();
  }
};

const handleUpdateIgnorePatterns = (patterns) => {
  if (activeSession.value) {
    const newPatterns = [...new Set([...(activeSession.value.ignorePatterns || []), ...patterns])];
    updateSession(activeSession.value.id, { ignorePatterns: newPatterns });
  }
};

// In the function that opens the target file modal:
// In ChatMessage.vue or wherever the Apply button is:
// In App.vue - where handleApplyCode is handled:
// Add this handler for file creation events
const handleFileCreated = async ({ path, content, isFolder = false }) => {
    if (!isFolder) {
        // For new files, add to selected paths and context
        if (!selectedFilePaths.value.includes(path)) {
            const newSelection = [...selectedFilePaths.value, path];
            handleUpdateSelection(newSelection);
        }

        if (!promptContextFilePaths.value.includes(path)) {
            promptContextFilePaths.value = [...promptContextFilePaths.value, path];
        }
    }

    // Refresh the file explorer
    if (fileExplorerRef.value) {
        await fileExplorerRef.value.fetchTree();
    }
};

// Update your existing handleApplyCode function to ensure it opens the modal
const handleApplyCode = async ({ code, contextFiles, projectRoot, format = 'full' }) => {
    const filePaths = Object.keys(contextFiles);
    if (filePaths.length === 0) {
        alert("No context files associated.");
        return;
    }

    targetFileModal.isVisible = true;
    targetFileModal.files = contextFiles;
    targetFileModal.code = code;
    targetFileModal.projectRoot = projectRoot || activeSession.value?.projectRoot;
    targetFileModal.format = format;
};


const closeTargetFileModal = () => { console.log("🚨 DEBUG: Closing target file modal");targetFileModal.isVisible = false; targetFileModal.files = {}; targetFileModal.code = ''; targetFileModal.projectRoot = ''; targetFileModal.format = 'full'; };

const openConfirmationModal = ({ title, message, onConfirm }) => { Object.assign(confirmationModal, { title, message, onConfirm, status: 'confirm', resultMessage: '', isError: false, isVisible: true }); };
const closeConfirmationModal = () => confirmationModal.isVisible = false;

const handleOpenSuggestModal = async () => {
  if (!projectRoot.value || !activeSession.value) {
    alert('Project root or session is not set.');
    return;
  }
  const finalPrompt = buildFinalPromptWithPresets(promptText.value);
  if (!finalPrompt || !finalPrompt.trim()) {
    alert('Please type a prompt to get suggestions.');
    return;
  }

  try {
    isLoading.value = true;
    const sessionId = String(activeSession.value.id);
    const suggestions = await api.getContextSuggestions({
      sessionId: sessionId,
      query: finalPrompt,
      projectRoot: projectRoot.value
    });
    suggestedFiles.value = suggestions; // The data is now categorized, e.g., { "Vue Components": [...], "Functions & Classes": [...] }
    isSuggestContextModalVisible.value = true;
  } catch (error) {
    console.error('Failed to get suggestions:', error);
    alert('Could not fetch context suggestions: ' + error.message);
  } finally {
    isLoading.value = false;
  }
};


const handleSelectSuggestedFiles = (files) => {
  handleAddContextFiles(files);
};

const handleConfirmAction = async () => { if (typeof confirmationModal.onConfirm !== 'function') return; confirmationModal.status = 'loading'; try { const msg = await confirmationModal.onConfirm(); confirmationModal.resultMessage = msg || 'Action completed.'; confirmationModal.isError = false; } catch (error) { confirmationModal.resultMessage = `Error: ${error.message}`; confirmationModal.isError = true; } finally { confirmationModal.status = 'result'; } };
const handleSaveSession = (sessionId) => { const session = sessions.value.find(s => s.id === sessionId); if (!session || !session.projectRoot) { alert("Set project root before saving."); return; } const name = session.name.replace(/[\\s<>:"/\\\\|?*]+/g, '_'); const ts = new Date().toISOString().split('.')[0].replace(/:/g, '-'); saveSessionModal.defaultFileName = `${name}_${ts}.json`; saveSessionModal.sessionId = sessionId; saveSessionModal.isVisible = true; };
const executeSaveSession = async ({ fileName }) => { const session = sessions.value.find(s => s.id === saveSessionModal.sessionId); if (!session || !fileName) { closeSaveSessionModal(); return; } try { const data = { ...JSON.parse(JSON.stringify(session)), formatVersion: 3, savedAt: new Date().toISOString() }; data.messages.forEach(m => delete m.isLoading); const path = `Saved_Session_Chat/${fileName}`; await api.writeFile(path, JSON.stringify(data, null, 2), session.projectRoot); alert(`Session saved to:\n${session.projectRoot}/${path}`); } catch (error) { alert(`Failed to save session: ${error.message}`); } finally { closeSaveSessionModal(); } };
const closeSaveSessionModal = () => { saveSessionModal.isVisible = false; saveSessionModal.sessionId = null; saveSessionModal.defaultFileName = ''; };


const handleSystemPromptChange = (event) => {
  if (activeSession.value) {
    updateSession(activeSession.value.id, { system_prompt: event.target.value });
  }
};

const handleGenerationConfigChange = (key, value) => {
  if (activeSession.value) {
    const newConfig = { ...activeSession.value.generationConfig, [key]: Number(value) };
    updateSession(activeSession.value.id, { generationConfig: newConfig });
  }
};

const handleUpdateSelection = (newPaths) => { if (activeSession.value) updateSession(activeSession.value.id, { selectedFilePaths: newPaths }); };
const handleBranchFromHere = (messageId) => { if (!activeSession.value) return; const index = activeSession.value.messages.findIndex(m => m.id === messageId); if (index === -1) return; openConfirmationModal({ title: 'Confirm Branch From Here', message: 'Delete this and all previous messages? Cannot be undone.', onConfirm: async () => { const sid = activeSession.value.id; const updatedMessages = [...activeSession.value.messages]; updatedMessages.splice(0, index + 1); updateSession(sid, { messages: updatedMessages }); await nextTick(); calculateAndUpdateSessionTokens(sid); return 'Chat branched.'; } }); };
const handleBranchToHere = (messageId) => { if (!activeSession.value) return; const index = activeSession.value.messages.findIndex(m => m.id === messageId); if (index === -1) return; openConfirmationModal({ title: 'Confirm Branch To Here', message: 'Delete all subsequent messages? Cannot be undone.', onConfirm: async () => { const sid = activeSession.value.id; const updatedMessages = [...activeSession.value.messages]; updatedMessages.splice(index + 1); updateSession(sid, { messages: updatedMessages }); await nextTick(); calculateAndUpdateSessionTokens(sid); return 'Chat branched.'; } }); };
const handleAcceptSolution = (messageId) => { if (!activeSession.value) return; openConfirmationModal({ title: 'Accept Solution', message: 'Permanently remove all code blocks from this response to save context? Cannot be undone.', onConfirm: async () => { const sid = activeSession.value.id; acceptSolutionInSession(sid, messageId); await nextTick(); calculateAndUpdateSessionTokens(sid); return 'Code blocks removed.'; } }); };
const handleLoadSetAndRoot = async ({rootPath, paths}) => {
  // Don't call handleSetRoot if we're already in the same project
  if (projectRoot.value !== rootPath) {
    await handleSetRoot(rootPath);
  }
  handleUpdateSelection(paths);
  promptContextFilePaths.value = [...paths];
};
// --- REPLACE THIS ENTIRE FUNCTION ---
// REPLACE the existing navigateMessageBlock function with this:

const navigateMessageBlock = (direction) => {
  const container = chatHistoryRef.value?.scrollContainerRef?.value;
  if (!container || !activeSession.value?.messages.length) return;

  const messages = Array.from(container.querySelectorAll('.chat-message'));
  if (messages.length === 0) return;

  // Find the currently focused or active message
  // If none, find the first partially visible message
  let currentMessageIndex = -1;

  // Try to find a message that has focus or is being interacted with
  const activeMessage = messages.find(msg =>
    msg.classList.contains('focused') ||
    msg.matches(':focus-within') ||
    msg === document.activeElement ||
    msg.contains(document.activeElement)
  );

  if (activeMessage) {
    currentMessageIndex = messages.indexOf(activeMessage);
  } else {
    // Find the first message that is mostly visible (more than 50% in view)
    const containerRect = container.getBoundingClientRect();
    for (let i = 0; i < messages.length; i++) {
      const msgRect = messages[i].getBoundingClientRect();
      const visibleHeight = Math.max(0,
        Math.min(msgRect.bottom, containerRect.bottom) -
        Math.max(msgRect.top, containerRect.top)
      );
      const totalHeight = msgRect.height;

      if (visibleHeight / totalHeight > 0.5) {
        currentMessageIndex = i;
        break;
      }
    }

    // If no message is mostly visible, use the first fully visible one
    if (currentMessageIndex === -1) {
      for (let i = 0; i < messages.length; i++) {
        const msgRect = messages[i].getBoundingClientRect();
        if (msgRect.top >= containerRect.top && msgRect.bottom <= containerRect.bottom) {
          currentMessageIndex = i;
          break;
        }
      }
    }

    // If still no message found, use the first message that intersects with viewport
    if (currentMessageIndex === -1) {
      for (let i = 0; i < messages.length; i++) {
        const msgRect = messages[i].getBoundingClientRect();
        if (msgRect.bottom > containerRect.top && msgRect.top < containerRect.bottom) {
          currentMessageIndex = i;
          break;
        }
      }
    }
  }

  // If no current message found, default to first or last based on direction
  if (currentMessageIndex === -1) {
    currentMessageIndex = direction === 'up' ? messages.length - 1 : 0;
  }

  let targetIndex;
  if (direction === 'up') {
    targetIndex = Math.max(0, currentMessageIndex - 1);
  } else {
    targetIndex = Math.min(messages.length - 1, currentMessageIndex + 1);
  }

  // Only navigate if we're actually moving to a different message
  if (targetIndex !== currentMessageIndex && messages[targetIndex]) {
    // Scroll the target message to the center of the viewport for better visibility
    messages[targetIndex].scrollIntoView({
      behavior: 'smooth',
      block: 'center',
      inline: 'nearest'
    });

    // Optionally add focus to the message for keyboard navigation
    messages[targetIndex].tabIndex = -1;
    messages[targetIndex].focus({ preventScroll: true });
  }
};

const formatTokens = (num) => { if (!num || num === 0) return 'N/A'; if (num === -1) return 'Error'; if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'; if (num >= 1000) return (num / 1000).toFixed(0) + 'k'; return num; };
function startResize(panelRef, setWidth, direction, minWidth, maxWidth) { return (e) => { e.preventDefault(); const startX = e.clientX; const startW = panelRef.value.offsetWidth; const doDrag = (ev) => { let newW = startW + ((ev.clientX - startX) * direction); newW = Math.max(minWidth, Math.min(newW, maxWidth)); setWidth.value = `${newW}px`; }; const stopDrag = () => window.removeEventListener('mousemove', doDrag); window.addEventListener('mousemove', doDrag); window.addEventListener('mouseup', stopDrag, { once: true }); }; }
const startResizeLeft = startResize(leftPanelRef, leftPanelWidth, 1, minLeftPanelWidth, maxPanelWidth);
const startResizeRight = startResize(rightPanelRef, rightPanelWidth, -1, minRightPanelWidth, maxPanelWidth);
const duplicateSession = (sessionId) => { const source = sessions.value.find(s => s.id === sessionId); if (!source) return; const newSession = { ...JSON.parse(JSON.stringify(source)), id: Date.now(), name: `${source.name} (Copy)` }; sessions.value.unshift(newSession); switchSession(newSession.id); };
const toggleLeftPanel = () => isLeftPanelVisible.value = !isLeftPanelVisible.value;
const toggleRightPanel = () => isRightPanelVisible.value = !isRightPanelVisible.value;
const handleViewFile = async (filePath) => {
  if (!activeSession.value?.projectRoot) return;
  try {
    const result = await api.readFile(filePath, activeSession.value.projectRoot);
    Object.assign(fileViewerModal, {
      filePath,
      fileContent: result.content,
      isVisible: true,
      isEditing: false
    });
  } catch (error) {
    alert(`Could not display file: ${error.message}`);
  }
};

const handleSaveFile = async ({ filePath, content }) => {
  try {
    await api.writeFile(filePath, content, activeSession.value.projectRoot);
    // Update the file viewer modal content
    fileViewerModal.fileContent = content;

    alert(`File ${filePath.split(/[/\\]/).pop()} saved successfully.`);
  } catch (error) {
    alert(`Failed to save file: ${error.message}`);
    throw error; // Re-throw to let the modal handle it
  }
};

const closeFileViewerModal = () => { fileViewerModal.isVisible = false; };
const handleRerunPrompt = async (messageId) => { if (!activeSession.value || isLoading.value) return; const index = activeSession.value.messages.findIndex(m => m.id === messageId); if (index === -1 || activeSession.value.messages[index].role !== 'user') return; const msg = activeSession.value.messages[index]; promptContextFilePaths.value = Object.keys(msg.files || {}).filter(p => selectedFilePaths.value.includes(p)); if (promptInputRef.value) promptInputRef.value.setPrompt(msg.text); const updatedMessages = [...activeSession.value.messages]; updatedMessages.splice(index); updateSession(activeSession.value.id, { messages: updatedMessages }); await nextTick(); if (promptInputRef.value) promptInputRef.value.focusTextarea(); calculateAndUpdateSessionTokens(activeSession.value.id); };
const handleClearChat = async () => { if (!activeSession.value || activeSession.value.messages.length === 0) return; openConfirmationModal({ title: 'Clear Chat History', message: 'Clear all messages in this session? Cannot be undone.', onConfirm: async () => { const sid = activeSession.value.id; const updatedMessages = []; updateSession(sid, { messages: updatedMessages }); promptContextFilePaths.value = [...activeSession.value.selectedFilePaths]; await nextTick(); calculateAndUpdateSessionTokens(sid); return 'Chat history cleared.'; } }); };

const openSummarizeModal = () => {
  if (!activeSession.value || activeSession.value.messages.length === 0) {
    alert('No messages to summarize!');
    return;
  }
  isSummarizeModalVisible.value = true;
};

const handleAcceptSummary = async (summaryText) => {
  if (!activeSession.value) return;

  const summaryMessage = {
    id: Date.now(),
    role: 'assistant',
    text: summaryText,
    timestamp: new Date().toISOString(),
    files: {},
    isCollapsed: false,
    customTitle: '📝 Chat Summary'
  };

  // Replace all messages with just the summary
  updateSession(activeSession.value.id, { messages: [summaryMessage] });

  // Clear context files
  promptContextFilePaths.value = [];

  // Close modal
  isSummarizeModalVisible.value = false;

  // Recalculate tokens
  await nextTick();
  calculateAndUpdateSessionTokens(activeSession.value.id);

  alert('Chat history replaced with summary!');
};

const stopGeneration = () => { if (abortController) abortController.abort(); };
const handleSaveTitle = ({id, newTitle}) => { if (activeSession.value) updateMessageInSession(activeSession.value.id, id, {customTitle: newTitle}); };
const handleDeleteMessage = async (messageId) => { if (activeSession.value) { baseDeleteMessage(messageId); await nextTick(); calculateAndUpdateSessionTokens(activeSession.value.id); } };
const handleRequestDeletePreset = (presetName) => { openConfirmationModal({ title: 'Delete Preset', message: `Permanently delete preset "<b>${presetName}</b>"? Cannot be undone.`, onConfirm: async () => { deletePreset(presetName); return `Preset "${presetName}" deleted.`; } }); };
const handleToggleAllMessages = () => { if (activeSession.value) toggleAllMessagesInSession(activeSession.value.id); };
const areAllMessagesCollapsed = computed(() => !activeSession.value?.messages.some(m => !m.isCollapsed));
const scrollToChatTop = () => chatHistoryRef.value?.scrollToTop();
const scrollToChatBottom = () => chatHistoryRef.value?.scrollToBottom();



// --- START: API Key Methods ---
const toggleApiKeyVisibility = (provider) => {
  if (!provider) return;
  // Initialize if undefined
  if (isApiKeyVisible[provider] === undefined) {
    isApiKeyVisible[provider] = false;
  }
  isApiKeyVisible[provider] = !isApiKeyVisible[provider];
};

const saveApiKey = async (provider) => {
  if (!provider || !userApiKeys[provider] || isSavingKey.value) return;
  isSavingKey.value = true;
  const isUpdate = configuredProviders.value.has(provider);
  try {
    await api.updateApiKey(provider, userApiKeys[provider]);
    configuredProviders.value.add(provider);
    userApiKeys[provider] = ''; // Clear input on success
    const action = isUpdate ? 'updated' : 'saved';
    alert(`API Key for ${appConfig.value[provider]?.displayName || provider} has been ${action}.`);
    await fetchModelsForProvider(provider); // Refresh models list
    if (models.value.length > 0) {
      selectedModel.value = models.value[0].name;
    }
  } catch (error) {
    console.error(`Failed to save API key for ${provider}:`, error);
    alert(`Failed to save API key: ${error.message}`);
  } finally {
    isSavingKey.value = false;
  }
};



const handleTargetFileSelected = async (selectedFilePath) => {
    try {
        // STORE THE CODE IN A LOCAL VARIABLE so it doesn't get lost when modal closes
        const codeToApply = targetFileModal.code;

        console.log("🚨 DEBUG: Code to apply:", codeToApply);
        console.log("🚨 DEBUG: Code length:", codeToApply?.length);

        if (!codeToApply || codeToApply.trim() === '') {
            alert("ERROR: No code content to apply!");
            return;
        }

        // Always use full replacement mode now
        const title = 'Apply Code Changes';

        // Get simple diff stats (comparing new full content vs existing)
        let existingContent = '';
        try {
            const result = await api.readFile(selectedFilePath, targetFileModal.projectRoot);
            existingContent = result.content;
        } catch (error) {
            // File doesn't exist - treat as new file
            if (error.status === 404 || error.message.includes('not found')) {
                existingContent = '';
            } else {
                throw error;
            }
        }

        const diffResult = await api.getFileDiff(
            selectedFilePath,
            codeToApply,
            targetFileModal.projectRoot
        );

        // Build simple message with stats
        let message = `<p>Apply changes to <strong>${selectedFilePath.split(/[/\\]/).pop()}</strong>?</p>`;

        if (diffResult.is_new_file) {
            message += `
                <div style="background: #2a3b52; padding: 10px; border-radius: 4px; margin-top: 10px;">
                    <p><strong>📄 New File</strong></p>
                    <ul style="margin: 5px 0; padding-left: 20px;">
                        <li>Lines: ${diffResult.new_lines}</li>
                        <li>Methods: ${diffResult.new_methods}</li>
                        <li>Classes: ${diffResult.new_classes}</li>
                        <li>Characters: ${diffResult.new_chars}</li>
                    </ul>
                </div>
            `;
        } else {
            message += `
                <div style="background: #2a3b52; padding: 10px; border-radius: 4px; margin-top: 10px;">
                    <p><strong>📊 Change Summary</strong></p>
                    <ul style="margin: 5px 0; padding-left: 20px;">
                        <li>Lines: ${diffResult.current_lines} → ${diffResult.new_lines} (${diffResult.line_change > 0 ? '+' : ''}${diffResult.line_change})</li>
                        <li>Methods: ${diffResult.current_methods} → ${diffResult.new_methods} (${diffResult.method_change > 0 ? '+' : ''}${diffResult.method_change})</li>
                        <li>Classes: ${diffResult.current_classes} → ${diffResult.new_classes} (${diffResult.class_change > 0 ? '+' : ''}${diffResult.class_change})</li>
                        <li>Characters: ${diffResult.current_chars} → ${diffResult.new_chars} (${diffResult.char_change > 0 ? '+' : ''}${diffResult.char_change})</li>
                    </ul>
                </div>
            `;
        }

        // CLOSE THE MODAL FIRST so it doesn't interfere
        closeTargetFileModal();

        // Show confirmation modal with simple stats
        openConfirmationModal({
            title: title,
            message: message,
            status: 'confirm',
            onConfirm: async () => {
                const projectRoot = activeSession.value?.projectRoot || targetFileModal.projectRoot;

                if (!projectRoot) {
                    throw new Error("No project root available for file operation");
                }

                console.log("🚨 DEBUG: Writing file with code:", codeToApply);
                console.log("🚨 DEBUG: Code length:", codeToApply?.length);

                // USE THE LOCAL VARIABLE - NOT targetFileModal.code
                await api.writeFile(selectedFilePath, codeToApply, projectRoot);
                return 'File updated successfully';
            }
        });

    } catch (error) {
        alert(`Error preparing file changes: ${error.message}`);
    }
};
import {onBeforeUnmount } from 'vue';

// --- NEW RESIZING LOGIC (Correct <script setup> syntax) ---

const chatAreaHeightPx = ref(0); // Default height in pixels
const isResizing = ref(false);
const chatArea = ref(null); // This is the ref for the wrapper div
const resizableWrapper = ref(null);

const startResizeChat = (e) => {
  e.preventDefault();
  isResizing.value = true;
  document.body.style.cursor = 'ns-resize';
  document.addEventListener('mousemove', handleResize);
  document.addEventListener('mouseup', stopResize);
};

const handleResize = (e) => {
  if (isResizing.value && resizableWrapper.value) {
    const wrapperRect = resizableWrapper.value.getBoundingClientRect();
    const newHeight = e.clientY - wrapperRect.top;

    // Add constraints
    const INPUT_MIN_HEIGHT = 120; // Minimum height for input area (matches CSS min-height)
    const CHAT_MIN_HEIGHT = 40; // Minimum height for chat area (to keep border visible)
    const availableHeight = wrapperRect.height;

    // Determine feasible minimums based on available space
    let feasibleInputMin = INPUT_MIN_HEIGHT;
    let feasibleChatMin = CHAT_MIN_HEIGHT;

    if (availableHeight < INPUT_MIN_HEIGHT + CHAT_MIN_HEIGHT) {
      // Not enough space for both minimums - prioritize input area but keep it usable
      feasibleInputMin = Math.max(60, availableHeight - 20); // Input area at least 60px, leave some for chat
      feasibleChatMin = Math.max(20, availableHeight - feasibleInputMin);
    }

    // Calculate allowed height range for chat area
    let maxHeight = availableHeight - feasibleInputMin; // Input area gets at least feasibleInputMin
    let minHeight = Math.max(availableHeight * 0.1, feasibleChatMin); // Chat area at least feasibleChatMin

    // Ensure minHeight doesn't exceed maxHeight
    if (minHeight > maxHeight) {
      minHeight = maxHeight;
    }

    // Ensure maxHeight is not negative (shouldn't happen with above logic)
    if (maxHeight < 0) {
      maxHeight = 0;
    }

    // Clamp new height to valid range
    if (newHeight >= minHeight && newHeight <= maxHeight) {
      chatAreaHeightPx.value = newHeight;
    } else if (newHeight < minHeight) {
      chatAreaHeightPx.value = minHeight;
    } else if (newHeight > maxHeight) {
      chatAreaHeightPx.value = maxHeight;
    }
  }
};

const stopResize = () => {
  isResizing.value = false;
  document.body.style.cursor = '';
  document.removeEventListener('mousemove', handleResize);
  document.removeEventListener('mouseup', stopResize);
  scrollToChatBottom(); // Scroll to bottom after resize
};

onBeforeUnmount(() => {
  document.removeEventListener('mousemove', handleResize);
  document.removeEventListener('mouseup', stopResize);
});

</script>

<style>
:root { --bg-color: #202124; --panel-bg: #282a2d; --border-color: #4694ce; --text-color: #e8eaed; --button-bg: #3c4043; --resizer-color: #444746; }
body { margin: 0; font-family: sans-serif; background-color: var(--bg-color); color: var(--text-color); }
#app-container { display: flex; height: 100vh; width: 100vw; overflow: hidden; }
.panel { flex-shrink: 0; background-color: var(--panel-bg); height: 100%; overflow: hidden; transition: width 0.2s ease; }
.panel.visible { border-right: 1px solid var(--border-color); min-width: 377px; }
.right-panel.visible { border-left: 1px solid var(--border-color); min-width: 416px; }
.panel-content-wrapper { height: 100%; padding: 1rem; box-sizing: border-box; overflow-y: auto; display: flex; flex-direction: column; gap: 1rem; }
.right-panel .panel-content-wrapper { gap: 0.5rem; padding: 0.5rem; }
.resizer { flex-shrink: 0; width: 5px; background-color: var(--resizer-color); cursor: col-resize; z-index: 10; }
.main-content { flex-grow: 1; display: flex; flex-direction: column; height: 100%; min-width: 300px; }
.main-header { display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0.5rem 0.25rem; border: 2px solid #4a71a3; border-radius: 8px; background-color: #2e3136; flex-shrink: 0; gap: 0.5rem; margin-bottom: 0.5rem; }
.header-left, .header-center, .header-right { display: flex; align-items: center; gap: 0.25rem; }
.header-left { flex-grow: 1; min-width: 0; }
.header-title { font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.panel-toggle, .header-btn { background-color: var(--button-bg); color: var(--text-color); border: 1px solid var(--border-color); padding: 4px 10px; border-radius: 5px; cursor: pointer; white-space: nowrap; }
.panel-toggle { padding: 5px 10px; }
.header-btn:hover:not(:disabled) { background-color: #4f5255; }
.header-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  background-color: #2e3136;
}
.summarize-btn {
  background-color: #2e4a3e;
  border-color: #38703a;
  color: #a8e6a3;
  font-weight: 500;
}
.summarize-btn:hover:not(:disabled) {
  background-color: #38703a;
  color: #fff;
}
.scroll-buttons { display: flex; gap: 0.25rem; }

.section-title { margin-top: 0; margin-bottom: 0; color: #aeb1b5; font-weight: 500; }
.model-select-right-panel, .system-prompt-textarea { width: 100%; box-sizing: border-box; background-color: #333; color: #eee; border: 1px solid #444; border-radius: 4px; padding: 5px 6px; font-size: 0.85em; }
.system-prompt-textarea { resize: vertical; }
.model-details { font-size: 0.75em; color: #999; margin-top: 0.25rem; text-align: right; }
.right-panel-group { border: 2px solid #444746; border-radius: 8px; padding: 0.5rem; background-color: #2e3136; }
.model-generation-group { border-color: #38703a; }
.session-manager-group { border-color: #4a71a3; }
.preset-manager-group { border-color: #8e579e; }
.workspace-analysis-group { border-color: #a16207; }
.enhance-prompt-group { border-color: #8e579e; }
.section-info { font-size: 0.85em; color: #999; margin-top: -0.5rem; margin-bottom: 1rem; line-height: 1.4;}

.collapsible-header { display: flex; justify-content: space-between; align-items: center; cursor: pointer; margin-bottom: 0.75rem; }
.collapsible-header:hover .section-title { color: #fff; }
.collapse-toggle { font-size: 0.8em; color: #aeb1b5; }
.collapsible-header:hover .collapse-toggle { color: #fff; }
.collapsible-content { display: flex; flex-direction: column; gap: 0.5rem; }
.right-panel-group .collapsible-header { margin-bottom: 0; }
.right-panel-group .collapsible-content { padding-top: 0.5rem; gap: 0.35rem; overflow-y: auto; }


.setting-row-flex { display: flex; gap: 0.5rem; align-items: flex-end; }
.setting-item-flex { flex: 1; min-width: 0; }
.setting-item-flex.model-item { display: flex; align-items: center; gap: 0.25rem; }
.model-item .model-select-right-panel { flex-grow: 1; }
.setting-label { margin-bottom: 0.25rem !important; }
.retry-btn {
    padding: 4px 8px;
    font-size: 0.8em;
    background-color: #555;
    color: #eee;
    border: 1px solid #666;
    border-radius: 4px;
    cursor: pointer;
    flex-shrink: 0;
}
.retry-btn:hover {
    background-color: #666;
}

.generation-settings { margin-top: 0.5rem; display: flex; flex-direction: column; gap: 0.5rem; }
.setting-row.dynamic { display: flex; gap: 0.5rem; }
.setting-item { display: flex; flex-direction: column; gap: 0.25rem; flex: 1; }
.setting-item.full-width { flex-basis: 100%; }

.setting-label, .setting-item label { font-size: 0.75em; color: #c5c7c9; margin-bottom: 0.25rem; }
.setting-item input[type="range"] { width: 100%; margin: 0; }
.setting-input { background-color: #333; color: #eee; border: 1px solid #444; border-radius: 4px; padding: 5px 6px; font-size: 0.85em; width: 100%; box-sizing: border-box; }

.analysis-summary-container { margin-top: 0.5rem; }
.analysis-actions { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; margin-top: 0.5rem; }
.analyze-button-right-panel { flex-grow: 1; padding: 6px 10px; font-size: 0.85em; font-weight: 500; cursor: pointer; border: 1px solid #a16207; color: #fef08a; background-color: #422006; border-radius: 5px; transition: background-color 0.2s, color 0.2s; white-space: nowrap; }
.analyze-button-right-panel:hover:not(:disabled) { background-color: #5f2f0a; color: #fff; }
.analyze-button-right-panel:disabled { opacity: 0.5; cursor: not-allowed; }
.analyze-button-right-panel.stale-analysis { border-color: #ca8a04; color: #fef08a; animation: pulse-border 1.5s infinite; }
.refresh-icon { margin-right: 4px; }
@keyframes pulse-border { 0% { box-shadow: 0 0 0 0 rgba(202, 138, 4, 0.7); } 70% { box-shadow: 0 0 0 4px rgba(202, 138, 4, 0); } 100% { box-shadow: 0 0 0 0 rgba(202, 138, 4, 0); } }
.analysis-summary { border: 1px solid #4a4a4a; background-color: #242629; padding: 0.75rem; border-radius: 6px; font-size: 0.9em; }
.summary-info { margin: 0 0 0.5rem 0; color: #c5c7c9; }
.analysis-status-empty { text-align: center; font-style: italic; padding: 0.5rem; }
.analyzed-files-details summary { cursor: pointer; font-weight: 500; color: #8ab4f8; }
.analyzed-files-details summary:hover { text-decoration: underline; }
.analyzed-files-details ul { list-style: none; padding-left: 1rem; margin-top: 0.5rem; max-height: 150px; overflow-y: auto; font-size: 0.85em; }
.analyzed-files-details li { padding: 2px 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #e0e0e0; }
.analyzed-files-details li span { color: #999; margin-left: 0.5em; }
.analysis-prompt-inclusion { display: flex; align-items: center; gap: 0.5rem; }
.analysis-prompt-inclusion label { font-size: 0.9em; user-select: none; cursor: pointer; color: #c5c7c9; white-space: nowrap; }
.analysis-prompt-inclusion input:disabled + label { cursor: not-allowed; color: #777; }
.analysis-prompt-inclusion input { cursor: pointer; }

/* START: API Key Input Styles */
.api-key-section {
    margin-top: 0.5rem;
    padding-top: 0.5rem;
    border-top: 1px solid #444;
}
.api-key-wrapper {
    display: flex;
    position: relative;
    width: 100%;
}
.api-key-input {
    flex-grow: 1;
    background-color: #202124;
    border: 1px solid #555;
    color: #eee;
    border-radius: 4px;
    padding: 6px 50px 6px 8px; /* Make space for the button */
    font-size: 0.85em;
    font-family: monospace;
}
.api-key-input::placeholder {
    color: #888;
    font-style: italic;
}
.visibility-toggle {
    position: absolute;
    right: 2px;
    top: 2px;
    bottom: 2px;
    background: #4f5255;
    border: none;
    color: #ccc;
    cursor: pointer;
    border-radius: 3px;
    font-size: 1em;
    padding: 0 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.2s ease;
}
.visibility-toggle:hover:not(:disabled) {
    background: #616568;
    transform: scale(1.1);
}
.visibility-toggle:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}
.save-key-btn {
    padding: 6px 10px;
    border: none;
    border-radius: 4px;
    background-color: #4a71a3;
    color: white;
    cursor: pointer;
    font-weight: 500;
    font-size: 0.85em;
    align-self: flex-end; /* Aligns with bottom of input wrapper */
}
.save-key-btn:disabled {
    background-color: #555;
    cursor: not-allowed;
    opacity: 0.6;
}
main.main-content {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  padding: 0.5rem;
  box-sizing: border-box;
}

/* Your header is not part of the resizing, so it has a fixed height */
.main-header {
  flex-shrink: 0;
}
.welcome-message h2 {
  font-size: 2rem;
  margin-bottom: 1rem;
}

.welcome-message p {
  font-size: 1.2rem;
}

/* END: API Key Input Styles */

/* --- START: Resizable Chat Layout --- */
.resizable-content-wrapper {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  overflow: visible; /* Allow borders to be fully visible */
  position: relative;
  min-height: 0; /* Allow shrinking within flex container */
}

.chat-history-wrapper {
  flex-shrink: 0;
  overflow-y: auto; /* Allow scrolling */
  border-radius: 8px;
  border: 2px solid #38703a;
  background-color: #2e3136;
  display: flex; /* Make it a flex container */
  flex-direction: column;
  position: relative;
  padding: 0.5rem;
  margin-bottom: 0.5rem;
  box-sizing: border-box;
  min-height: 40px;
}

.input-area {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  overflow-x: hidden;
  min-height: 120px;
  border-radius: 8px;
  border: 2px solid #4a71a3;
  background-color: #2e3136;
  padding: 0.5rem 0.5rem calc(0.5rem + 6px); /* Extra bottom padding for border visibility */
  box-sizing: border-box;
  box-shadow: inset 0 0 0 1px #4a71a3;
  position: relative;
  margin-bottom: 2px; /* Ensure bottom border is not clipped */
}

.input-area::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 3px;
  background-color: #5a81b3;
  z-index: 1;
  border-radius: 0 0 8px 8px;
}

.resize-handle {
  height: 8px; /* Increased height for better interaction */
  background-color: transparent; /* Make the bar transparent */
  cursor: ns-resize;
  flex-shrink: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  border-top: 1px solid var(--border-color);
  border-bottom: 1px solid var(--border-color);
}

.resize-handle::before {
  content: '⇳'; /* Vertical arrow separator */
  color: var(--border-color);
  font-size: 16px;
  line-height: 0;
}

.resize-handle:hover {
  background-color: #5a81b3; /* A brighter color on hover */
}

.resize-icon {
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 30px;
  height: 20px;
  background-color: var(--border-color);
  border-radius: 4px 4px 0 0;
  cursor: ns-resize;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ccc;
  font-size: 12px;
  z-index: 10;
}

.font-size-controls {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.font-size-display {
  padding: 0 0.25rem;
  font-weight: 500;
}
.terminal-fullscreen {
  height: 100%;
  display: flex;
  flex-direction: column;
}
.footer-spacer {
  height: 0.5rem;
  flex-shrink: 0;
  min-height: 0.5rem;
}
/* --- END: Resizable Chat Layout --- */

</style>
