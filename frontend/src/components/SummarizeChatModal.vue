<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h3>{{ step === 'confirm' ? 'Summarize Chat History' : step === 'settings' ? 'Summary Settings' : 'Review Summary' }}</h3>
        <button class="close-btn" @click="$emit('close')">×</button>
      </div>

      <!-- Step 1: Confirmation Warning -->
      <div v-if="step === 'confirm'" class="modal-body">
        <div class="warning-box">
          <div class="warning-icon">⚠️</div>
          <div class="warning-content">
            <h4>Warning: This action will delete your entire chat history!</h4>
            <p>Your current conversation ({{ messageCount }} messages) will be replaced with a single AI-generated summary.</p>
            <p><strong>This cannot be undone.</strong></p>
          </div>
        </div>
        <p class="info-text">The summary will capture:</p>
        <ul class="summary-features">
          <li>✓ What you have done</li>
          <li>✓ What problems were solved</li>
          <li>✓ What was agreed upon</li>
          <li>✓ Key findings and decisions</li>
        </ul>
      </div>

      <!-- Step 2: Settings Selection -->
      <div v-if="step === 'settings'" class="modal-body">
        <div class="setting-group">
          <label class="setting-label">Select LLM Provider:</label>
          <select v-model="selectedProvider" class="setting-select" @change="onProviderChange">
            <option value="">-- Select Provider --</option>
            <option v-for="(config, key) in availableProviders" :key="key" :value="key">
              {{ config.displayName }}
            </option>
          </select>
        </div>

        <div v-if="selectedProvider" class="setting-group">
          <label class="setting-label">Select Model:</label>
          <select v-model="selectedModel" class="setting-select">
            <option value="">-- Select Model --</option>
            <option v-for="model in availableModels" :key="model.name" :value="model.name">
              {{ model.name.includes('/') ? model.name.split('/').pop() : model.name }}
            </option>
          </select>
        </div>

        <div class="setting-group">
          <label class="setting-label">Summary Level:</label>
          <div class="level-options">
            <label class="level-option" :class="{ active: summaryLevel === 'basic' }">
              <input type="radio" v-model="summaryLevel" value="basic" />
              <div class="level-content">
                <strong>Basic</strong>
                <span>Concise overview (1-2 paragraphs)</span>
              </div>
            </label>
            <label class="level-option" :class="{ active: summaryLevel === 'detailed' }">
              <input type="radio" v-model="summaryLevel" value="detailed" />
              <div class="level-content">
                <strong>Detailed</strong>
                <span>Comprehensive summary with key points</span>
              </div>
            </label>
            <label class="level-option" :class="{ active: summaryLevel === 'extended' }">
              <input type="radio" v-model="summaryLevel" value="extended" />
              <div class="level-content">
                <strong>Extended</strong>
                <span>Full breakdown with all decisions and findings</span>
              </div>
            </label>
          </div>
        </div>

        <div v-if="isGenerating" class="generating-status">
          <div class="spinner"></div>
          <p>Generating summary...</p>
        </div>
      </div>

      <!-- Step 3: Review Summary -->
      <div v-if="step === 'review'" class="modal-body">
        <p class="review-instruction">Review and edit the summary below. Click "Accept" to replace your chat history, or "Rerun" to generate a new summary.</p>
        <textarea
          v-model="summaryText"
          class="summary-textarea"
          placeholder="Summary will appear here..."
          rows="15"
        ></textarea>
      </div>

      <!-- Modal Actions -->
      <div class="modal-actions">
        <template v-if="step === 'confirm'">
          <button @click="goToSettings" class="primary-btn">Continue</button>
          <button @click="$emit('close')" class="secondary-btn">Cancel</button>
        </template>
        
        <template v-if="step === 'settings'">
          <button v-if="!isGenerating" @click="generateSummary" :disabled="!canGenerate" class="primary-btn">
            Generate Summary
          </button>
          <button v-if="isGenerating" @click="cancelGeneration" class="cancel-generation-btn">
            ✖ Cancel Generation
          </button>
          <button @click="step = 'confirm'" class="secondary-btn" :disabled="isGenerating">Back</button>
        </template>

        <template v-if="step === 'review'">
          <button @click="acceptSummary" class="accept-btn">Accept & Replace Chat</button>
          <button @click="rerunSummary" class="rerun-btn">🔄 Rerun</button>
          <button @click="$emit('close')" class="secondary-btn">Cancel</button>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import * as api from '../services/api';

const props = defineProps({
  messages: { type: Array, required: true },
  currentProvider: { type: String, default: '' },
  currentModel: { type: String, default: '' },
});

const emit = defineEmits(['close', 'accept-summary']);

const step = ref('confirm');
const selectedProvider = ref('');
const selectedModel = ref('');
const summaryLevel = ref('detailed');
const summaryText = ref('');
const isGenerating = ref(false);
let abortController = null;

const availableProviders = ref({});
const availableModels = ref([]);

const messageCount = computed(() => props.messages.length);

const canGenerate = computed(() => {
  return selectedProvider.value && selectedModel.value && !isGenerating.value;
});

onMounted(async () => {
  try {
    const config = await api.getAppConfig();
    availableProviders.value = config;
    
    // Pre-select current provider/model if available
    if (props.currentProvider && config[props.currentProvider]) {
      selectedProvider.value = props.currentProvider;
      await loadModels(props.currentProvider);
      if (props.currentModel) {
        selectedModel.value = props.currentModel;
      }
    }
  } catch (error) {
    console.error('Failed to load providers:', error);
  }
});

const onProviderChange = async () => {
  selectedModel.value = '';
  if (selectedProvider.value) {
    await loadModels(selectedProvider.value);
  }
};

const loadModels = async (provider) => {
  try {
    const models = await api.getModelsForProvider(provider);
    availableModels.value = models;
    if (models.length > 0 && !selectedModel.value) {
      selectedModel.value = models[0].name;
    }
  } catch (error) {
    console.error('Failed to load models:', error);
    availableModels.value = [];
  }
};

const goToSettings = () => {
  step.value = 'settings';
};

const getSummaryPrompt = () => {
  const levelPrompts = {
    basic: 'Provide a concise summary (1-2 paragraphs) of this conversation.',
    detailed: 'Provide a detailed summary of this conversation with key points organized clearly.',
    extended: 'Provide an extensive, comprehensive summary with a full breakdown of all topics, decisions, and findings.'
  };

  return `Please summarize the following conversation. Focus on:
1. What was done (tasks, implementations, changes)
2. What problems were solved
3. What was agreed upon (decisions, approaches)
4. Key findings and important information

${levelPrompts[summaryLevel.value]}

Format the summary in a clear, organized manner. Use markdown formatting if helpful.

CONVERSATION HISTORY:
${formatMessagesForSummary()}`;
};

const formatMessagesForSummary = () => {
  return props.messages.map((msg, index) => {
    const role = msg.role === 'user' ? 'USER' : 'ASSISTANT';
    const content = msg.text || '';
    return `[${index + 1}] ${role}: ${content}`;
  }).join('\n\n');
};

const generateSummary = async () => {
  if (!canGenerate.value) return;

  isGenerating.value = true;
  summaryText.value = '';
  abortController = new AbortController();

  try {
    const prompt = getSummaryPrompt();
    
    // Call the LLM to generate summary
    let fullResponse = '';
    
    // Create a user message with the summary request
    const history = [
      {
        role: 'user',
        text: prompt
      }
    ];
    
    await api.generateReply({
      provider: selectedProvider.value,
      model_name: selectedModel.value,
      history: history,
      system_prompt: 'You are a helpful assistant that creates clear, organized summaries of conversations.',
      generationConfig: {
        temperature: 0.3, // Lower temperature for more focused summaries
        max_output_tokens: summaryLevel.value === 'basic' ? 500 : summaryLevel.value === 'detailed' ? 1500 : 3000
      },
      projectRoot: '',
      historyTokenLimit: null,
      contextFilePaths: [],
      signal: abortController.signal,
      onChunk: (chunk, type) => {
        console.log('Received chunk:', chunk, 'type:', type);
        fullResponse += chunk;
        summaryText.value = fullResponse;
      },
      onDone: () => {
        console.log('Summary generation completed');
        isGenerating.value = false;
        abortController = null;
        step.value = 'review';
      },
      onError: (error) => {
        console.error('Summary generation error:', error);
        if (error.name !== 'AbortError') {
          alert('Failed to generate summary: ' + error.message);
        }
        isGenerating.value = false;
        abortController = null;
      }
    });

  } catch (error) {
    console.error('Failed to generate summary:', error);
    if (error.name !== 'AbortError') {
      alert('Failed to generate summary: ' + error.message);
    }
    isGenerating.value = false;
    abortController = null;
  }
};

const cancelGeneration = () => {
  if (abortController) {
    abortController.abort();
    abortController = null;
  }
  isGenerating.value = false;
  summaryText.value = '';
};

const acceptSummary = () => {
  if (!summaryText.value.trim()) {
    alert('Summary is empty!');
    return;
  }
  emit('accept-summary', summaryText.value.trim());
};

const rerunSummary = () => {
  step.value = 'settings';
  summaryText.value = '';
};
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: #282a2d;
  border-radius: 8px;
  border: 1px solid #444;
  width: 90%;
  max-width: 700px;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.25rem;
  border-bottom: 1px solid #444;
}

.modal-header h3 {
  margin: 0;
  color: #e8eaed;
  font-size: 1.25rem;
}

.close-btn {
  background: none;
  border: none;
  color: #999;
  font-size: 1.75rem;
  cursor: pointer;
  padding: 0;
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: all 0.2s;
}

.close-btn:hover {
  background: #3c4043;
  color: #fff;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  flex: 1;
}

.warning-box {
  background: #4d380c;
  border: 2px solid #a16207;
  border-radius: 6px;
  padding: 1rem;
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.warning-icon {
  font-size: 2rem;
  flex-shrink: 0;
}

.warning-content h4 {
  margin: 0 0 0.5rem 0;
  color: #fef08a;
  font-size: 1rem;
}

.warning-content p {
  margin: 0.25rem 0;
  color: #fef08a;
  font-size: 0.9rem;
}

.info-text {
  color: #c5c7c9;
  margin: 1rem 0 0.5rem 0;
  font-weight: 500;
}

.summary-features {
  list-style: none;
  padding: 0;
  margin: 0;
}

.summary-features li {
  padding: 0.5rem;
  color: #8ab4f8;
  font-size: 0.95rem;
}

.setting-group {
  margin-bottom: 1.5rem;
}

.setting-label {
  display: block;
  margin-bottom: 0.5rem;
  color: #c5c7c9;
  font-weight: 500;
  font-size: 0.9rem;
}

.setting-select {
  width: 100%;
  padding: 0.5rem;
  background: #333;
  border: 1px solid #555;
  border-radius: 4px;
  color: #eee;
  font-size: 0.95rem;
}

.level-options {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.level-option {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  background: #333;
  border: 2px solid #555;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.level-option:hover {
  background: #3c4043;
  border-color: #8ab4f8;
}

.level-option.active {
  background: #1e3a5f;
  border-color: #4a71a3;
}

.level-option input[type="radio"] {
  cursor: pointer;
}

.level-content {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.level-content strong {
  color: #e8eaed;
  font-size: 0.95rem;
}

.level-content span {
  color: #999;
  font-size: 0.85rem;
}

.generating-status {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem;
  background: #1e3a5f;
  border-radius: 6px;
  margin-top: 1rem;
}

.spinner {
  width: 24px;
  height: 24px;
  border: 3px solid #444;
  border-top-color: #8ab4f8;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.generating-status p {
  margin: 0;
  color: #8ab4f8;
  font-weight: 500;
}

.review-instruction {
  color: #c5c7c9;
  margin: 0 0 1rem 0;
  font-size: 0.9rem;
}

.summary-textarea {
  width: 100%;
  padding: 0.75rem;
  background: #202124;
  border: 1px solid #555;
  border-radius: 4px;
  color: #eee;
  font-size: 0.95rem;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  resize: vertical;
  line-height: 1.6;
}

.modal-actions {
  display: flex;
  gap: 0.75rem;
  padding: 1.25rem;
  border-top: 1px solid #444;
}

.primary-btn, .accept-btn, .rerun-btn, .secondary-btn {
  padding: 0.6rem 1.25rem;
  border: none;
  border-radius: 5px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.95rem;
}

.primary-btn {
  background: #4a71a3;
  color: white;
  flex: 1;
}

.primary-btn:hover:not(:disabled) {
  background: #5a81b3;
}

.primary-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.accept-btn {
  background: #38703a;
  color: white;
  flex: 1;
}

.accept-btn:hover {
  background: #4a8f4d;
}

.rerun-btn {
  background: #6b4d0f;
  color: #fef08a;
}

.rerun-btn:hover {
  background: #8a6312;
}

.secondary-btn {
  background: #555;
  color: white;
}

.secondary-btn:hover:not(:disabled) {
  background: #666;
}

.secondary-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cancel-generation-btn {
  padding: 0.6rem 1.25rem;
  border: none;
  border-radius: 5px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.95rem;
  background: #7f1d1d;
  color: #fecaca;
  flex: 1;
}

.cancel-generation-btn:hover {
  background: #991b1b;
  color: #fff;
}
</style>
