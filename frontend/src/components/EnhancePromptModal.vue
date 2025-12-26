<template>
  <Teleport to="body">
    <div v-if="isVisible" class="modal-overlay" @click="close">
    <div class="modal-content enhance-prompt-modal" @click.stop>
      <div class="modal-header">
        <h3>✨ Enhancement Settings</h3>
        <button @click="close" class="close-btn">&times;</button>
      </div>

      <div class="modal-body">
        <!-- Enhancement Level Selection -->
        <div class="settings-section">
          <h4 class="section-title">Enhancement Level</h4>
          <div class="enhancement-levels">
            <label class="enhancement-option" :class="{ 'is-selected': selectedLevel === 'basic' }">
              <input type="radio" v-model="selectedLevel" value="basic" />
              <div class="level-card">
                <div class="level-header">
                  <strong>Basic</strong>
                  <span class="level-icon">📝</span>
                </div>
                <span class="level-description">Fix grammar, spelling, and improve clarity.</span>
              </div>
            </label>

            <label class="enhancement-option" :class="{ 'is-selected': selectedLevel === 'extend' }">
              <input type="radio" v-model="selectedLevel" value="extend" />
              <div class="level-card">
                <div class="level-header">
                  <strong>Extend</strong>
                  <span class="level-icon">🔍</span>
                </div>
                <span class="level-description">Add examples and expand technical details.</span>
              </div>
            </label>

            <label class="enhancement-option" :class="{ 'is-selected': selectedLevel === 'plan' }">
              <input type="radio" v-model="selectedLevel" value="plan" />
              <div class="level-card">
                <div class="level-header">
                  <strong>Plan</strong>
                  <span class="level-icon">📋</span>
                </div>
                <span class="level-description">Create a step-by-step implementation approach.</span>
              </div>
            </label>
          </div>
        </div>

        <!-- Provider/Model Selection -->
        <div class="settings-section">
          <h4 class="section-title">AI Provider & Model</h4>
          <div class="provider-settings-grid">
            <div class="setting-field">
              <label for="enhance-provider">Provider</label>
              <select id="enhance-provider" v-model="selectedProvider" @change="onProviderChange">
                <option v-for="provider in availableProviders" :key="provider" :value="provider">
                  {{ provider.charAt(0).toUpperCase() + provider.slice(1) }}
                </option>
              </select>
            </div>
            <div class="setting-field">
              <label for="enhance-model">Model</label>
              <select id="enhance-model" v-model="selectedModel">
                <option v-for="model in availableModels" :key="model" :value="model">
                  {{ model }}
                </option>
              </select>
            </div>
          </div>
        </div>
      </div>

      <div class="modal-footer">
        <button @click="saveSettings" class="save-btn">
          Save & Close
        </button>
      </div>
    </div>
      </div>
    </Teleport>
  </template>
<script setup>
import { ref, computed, watch } from 'vue';
import * as api from '../services/api.js';

const props = defineProps({
  isVisible: Boolean,
  currentSettings: { type: Object, required: true }
});

const emit = defineEmits(['close', 'save-settings']);

// Local state for the form
const selectedLevel = ref(props.currentSettings.level || 'basic');
const selectedProvider = ref(props.currentSettings.provider || '');
const selectedModel = ref(props.currentSettings.model || '');

// Local state for the configuration fetched from the backend
const enhancementConfig = ref({});

// Computed properties derived from the fetched config
const availableProviders = computed(() => {
  console.log('DEBUG: Recomputing availableProviders. Current config:', enhancementConfig.value);
  return Object.keys(enhancementConfig.value.available_providers || {});
});
const availableModels = computed(() => {
  console.log('DEBUG: Recomputing availableModels. Current provider:', selectedProvider.value, 'Config:', enhancementConfig.value);
  return enhancementConfig.value.available_providers?.[selectedProvider.value] || [];
});

// Function to load the configuration from the backend
const loadEnhancementConfig = async () => {
  console.log('DEBUG: loadEnhancementConfig called');
  try {
    console.log('DEBUG: Calling api.getEnhancementConfig');
    const config = await api.getEnhancementConfig();
    console.log('DEBUG: API call successful. Received config:', config);
    console.log('DEBUG: Specifically, prompt_enhancement part is:', config.prompt_enhancement);
    enhancementConfig.value = config.prompt_enhancement || {};
    console.log('DEBUG: Local enhancementConfig state is now:', enhancementConfig.value);
  } catch (error) {
    console.error('DEBUG: Failed to load enhancement config:', error);
    // Fallback config in case of error
    console.log('DEBUG: Applying fallback config.');
    enhancementConfig.value = {
      available_providers: {
        'deepseek': ['deepseek-chat']
      },
      default_provider: 'deepseek',
      default_model: 'deepseek-chat'
    };
  }
};

// When the provider changes, reset the model to the first available one
const onProviderChange = () => {
  console.log(`DEBUG: Provider changed to ${selectedProvider.value}. Resetting model.`);
  selectedModel.value = availableModels.value.length > 0 ? availableModels.value[0] : '';
};

const close = () => {
  console.log('DEBUG: Modal close requested.');
  emit('close');
};

const saveSettings = async () => {
  console.log('DEBUG: Saving settings:', { level: selectedLevel.value, provider: selectedProvider.value, model: selectedModel.value });
  
  try {
    // Save provider/model to general settings
    await api.saveEnhancementConfig(selectedProvider.value, selectedModel.value);
    console.log('DEBUG: Enhancement config saved to backend');
  } catch (error) {
    console.error('DEBUG: Failed to save enhancement config:', error);
  }
  
  // Emit to parent (for level setting which is per-request)
      emit('save-settings', {
        level: selectedLevel.value,
        provider: selectedProvider.value,
        model: selectedModel.value
      });
      close();
  };
// Watch for the modal to become visible, and then load the config
watch(() => props.isVisible, (isVisible) => {
  console.log(`DEBUG: isVisible prop changed to: ${isVisible}`);
  if (isVisible) {
    loadEnhancementConfig();
  }
});

// After the config is loaded, if the provider/model are not set, use the defaults
watch(enhancementConfig, (newConfig) => {
  console.log('DEBUG: enhancementConfig state changed. New value:', newConfig);
  if (!selectedProvider.value && newConfig.default_provider) {
    console.log(`DEBUG: No provider selected, setting to default: ${newConfig.default_provider}`);
    selectedProvider.value = newConfig.default_provider;
  }
  if (!selectedModel.value && newConfig.default_model) {
    console.log(`DEBUG: No model selected, setting to default: ${newConfig.default_model}`);
    selectedModel.value = newConfig.default_model;
  }
}, { immediate: true }); // Run this watcher immediately when enhancementConfig is set

// Reset form fields when the modal opens with new settings from the parent
watch(() => props.currentSettings, (newSettings) => {
  if (props.isVisible) {
    console.log('DEBUG: currentSettings prop changed. Resetting form with:', newSettings);
    selectedLevel.value = newSettings.level || 'basic';
    selectedProvider.value = newSettings.provider || '';
    selectedModel.value = newSettings.model || '';
  }
}, { immediate: true, deep: true });
</script>

<style scoped>
/* --- Modern Modal Styles --- */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(4px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 99999;
}

.modal-content {
  background-color: #2c313a;
  border-radius: 12px;
  width: 550px;
  max-width: 90vw;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4);
  border: 1px solid #444746;
  overflow: hidden;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem 2rem;
  background-color: #25282d;
  border-bottom: 1px solid #444746;
}

.modal-header h3 {
  margin: 0;
  color: #e8eaed;
  font-size: 1.2rem;
  font-weight: 600;
}

.close-btn {
  background: none;
  border: none;
  color: #9aa0a6;
  font-size: 1.8rem;
  cursor: pointer;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: all 0.2s ease;
}

.close-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #e8eaed;
}

.modal-body {
  padding: 2rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.settings-section {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.section-title {
  margin: 0;
  color: #9aa0a6;
  font-size: 0.9rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.enhancement-levels {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.enhancement-option {
  cursor: pointer;
}

.enhancement-option input[type="radio"] {
  display: none;
}

.level-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.25rem;
  border: 2px solid #444746;
  border-radius: 8px;
  background-color: #282a2d;
  transition: all 0.2s ease;
}

.enhancement-option:hover .level-card {
  border-color: #5f6368;
  background-color: #32363d;
}

.enhancement-option.is-selected .level-card {
  border-color: #4a71a3;
  background-color: #2c3a4f;
  box-shadow: 0 0 0 3px rgba(74, 113, 163, 0.2);
}

.level-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.level-header strong {
  color: #e8eaed;
  font-size: 1.1rem;
}

.level-icon {
  font-size: 1.2rem;
}

.level-description {
  color: #9aa0a6;
  font-size: 0.9rem;
}

.provider-settings-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
}

.setting-field {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.setting-field label {
  color: #e8eaed;
  font-size: 0.9rem;
  font-weight: 500;
}

.setting-field select {
  background-color: #3c4043;
  color: #e8eaed;
  border: 1px solid #5f6368;
  border-radius: 6px;
  padding: 0.75rem;
  font-size: 1rem;
  transition: border-color 0.2s ease;
}

.setting-field select:focus {
  outline: none;
  border-color: #4a71a3;
}

.modal-footer {
  padding: 1.5rem 2rem;
  background-color: #25282d;
  border-top: 1px solid #444746;
}

.save-btn {
  background-color: #4a71a3;
  color: white;
  border: 2px solid #5f6368; /* Added border */
  border-radius: 10px; /* Increased border-radius */
  padding: 0.8rem 1.5rem;
  cursor: pointer;
  font-weight: 600;
  font-size: 1rem;
  width: 100%;
  transition: background-color 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease; /* Added transitions */
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2); /* Added box-shadow */
}

.save-btn:hover {
  background-color: #5a81b3;
}
</style>