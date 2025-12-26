<template>
  <div class="session-manager">
    <div class="section-header">
      <h4 class="section-title">Sessions</h4>
      <div class="header-actions">

        <button @click="$emit('new-session')" class="header-action-btn" title="New Session">➕</button>
        <button
          v-if="hasDeepSeekSessions"
          @click="refreshBalance"
          class="header-action-btn"
          title="Refresh DeepSeek Balance"
          :disabled="isRefreshingBalance"
        >
          {{ isRefreshingBalance ? '🔄' : '💰' }}
        </button>
      </div>
    </div>

    <!-- Balance Display for DeepSeek -->
    <div v-if="hasDeepSeekSessions" class="balance-info">
      <div class="balance-item" v-if="deepseekBalance">
        <span class="balance-label">Account Total:</span>
        <span class="balance-amount total">${{ formatCurrency(deepseekBalance.total_balance) }}</span>
      </div>

      <!-- Session-specific balance -->
      <div class="balance-item" v-if="activeSession?.provider === 'deepseek' && activeSession.balanceInfo">
        <span class="balance-label">This Session Used:</span>
        <span class="balance-amount used">${{ formatCurrency(activeSession.balanceInfo.used_balance) }}</span>
      </div>

      <div class="balance-item" v-if="activeSession?.provider === 'deepseek' && activeSession.balanceInfo">
        <span class="balance-label">Session Remaining:</span>
        <span class="balance-amount remaining">${{ formatCurrency(activeSession.balanceInfo.remaining_balance) }}</span>
      </div>
    </div>
    
    <div class="session-list">
      <div
        v-for="session in sessions"
        :key="session.id"
        class="session-item"
        :class="{ 
          'active': session.id === activeSessionId, 
          'deepseek-session': session.provider === 'deepseek',
          'terminal-mode': session.interfaceMode === 'terminal'
        }"
      >
        <template v-if="editingSessionId === session.id">
          <input
            v-model="editingName"
            @blur="saveRename"
            @keyup.enter="saveRename"
            @keyup.esc="cancelRename"
            class="rename-input"
            v-focus
          />
        </template>
        
        <template v-else>
          <div class="session-info" @click="$emit('switch-session', session.id)">
            <button @click.stop="startRename(session)" title="Rename" class="inline-edit-btn">✎</button>
            
            <!-- NEW: Terminal Mode Toggle Button -->
            <button 
              @click.stop="toggleTerminalMode(session.id)" 
              class="terminal-toggle-btn"
              :title="session.interfaceMode === 'gui' ? 'Switch to Terminal' : 'Switch to GUI'"
              :class="{ 'terminal-active': session.interfaceMode === 'terminal' }"
            >
              {{ session.interfaceMode === 'gui' ? '🖥️' : '💻' }}
            </button>
            
            <span class="session-name" :title="session.name">
              {{ session.name }}
              <span v-if="session.interfaceMode === 'terminal'" class="terminal-indicator">(Terminal)</span>
            </span>
            <span class="session-token-count" v-if="session.tokenCount !== undefined">
              {{ formatTokens(session.tokenCount) }}
            </span>

            <!-- Session-specific DeepSeek balance -->
            <span v-if="session.provider === 'deepseek' && session.balanceInfo" class="session-balance-info">
              <span class="session-used-balance">Used: ${{ formatCurrency(session.balanceInfo.used_balance) }}</span>
            </span>
            
            <!-- Session settings button -->
            <button 
              @click.stop="openSessionSettings(session)" 
              class="settings-btn inline-edit-btn"
              title="Session Settings"
              style="margin-left: auto;"
            >
              ⚙️
            </button>
            
            <!-- Delete session button -->
            <button 
              @click.stop="deleteSession(session.id)" 
              class="delete-btn inline-edit-btn"
              title="Delete Session"
            >
              🗑️
            </button>
          </div>
        </template>
      </div>
    </div>

    <!-- Session Settings Modal -->
    <SessionSettingsModal
      v-if="showSessionSettings && sessionToEdit"
      :session="sessionToEdit"
      @close="showSessionSettings = false; sessionToEdit = null"
      @save="handleSaveSessionSettings"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import * as api from '../services/api.js';
import SessionSettingsModal from './SessionSettingsModal.vue';

const props = defineProps({
  sessions: {type: Array, required: true},
  activeSessionId: [String, Number],
  activeSession: {type: Object, default: null}
});

const emit = defineEmits(['new-session', 'switch-session', 'delete-session', 'rename-session', 'duplicate-session', 'save-session', 'toggle-terminal-mode', 'update-session']);

const editingSessionId = ref(null);
const editingName = ref('');
const deepseekBalance = ref(null);
const isRefreshingBalance = ref(false);
const showSessionSettings = ref(false);
const sessionToEdit = ref(null);

// Computed properties
const hasDeepSeekSessions = computed(() => {
  return props.sessions.some(session => session.provider === 'deepseek');
});

const formatTokens = (num) => {
  if (num === -1) return "err";
  if (!num || num === 0) return "0";
  if (num >= 1000) return (num / 1000).toFixed(1) + 'k';
  return num.toString();
};

const refreshBalance = async () => {
  if (isRefreshingBalance.value) return;

  isRefreshingBalance.value = true;
  try {
    const balanceData = await api.getDeepSeekBalance();
    console.log('DEBUG: Account balance:', balanceData);

    // Store account balance for reference
    deepseekBalance.value = {
      total_balance: parseFloat(balanceData.total_balance || 0),
      granted_balance: parseFloat(balanceData.granted_balance || 0),
      topped_up_balance: parseFloat(balanceData.topped_up_balance || 0),
      currency: balanceData.currency || 'USD'
    };

  } catch (error) {
    console.error('Failed to refresh account balance:', error);
  } finally {
    isRefreshingBalance.value = false;
  }
};

const formatCurrency = (amount) => {
  if (amount === null || amount === undefined) return '0.00';
  const num = parseFloat(amount);
  if (isNaN(num)) return '0.00';
  return num.toFixed(2);
};

// NEW: Toggle terminal mode
const toggleTerminalMode = (sessionId) => {
  emit('toggle-terminal-mode', sessionId);
};

// Session settings
const openSessionSettings = (session) => {
  sessionToEdit.value = session;
  showSessionSettings.value = true;
};

const handleSaveSessionSettings = (settings) => {
  if (sessionToEdit.value) {
    emit('update-session', sessionToEdit.value.id, {
      ignorePatterns: settings.ignorePatterns,
      embeddingIgnorePatterns: settings.embeddingIgnorePatterns
    });
    
    // Force immediate save after settings change
    if (typeof window !== 'undefined' && window.debouncedSaveProjectState) {
      window.debouncedSaveProjectState();
    }
  }
  showSessionSettings.value = false;
  sessionToEdit.value = null;
};

onMounted(() => {
  if (hasDeepSeekSessions.value) {
    refreshBalance();
  }
});

watch(hasDeepSeekSessions, (newVal) => {
  if (newVal && !deepseekBalance.value) {
    refreshBalance();
  }
});

const deleteSession = async (id) => {
  const session = props.sessions.find(s => s.id === id);
  const sessionName = session ? session.name : 'this session';
  
  const confirmMessage = `Are you sure you want to delete "${sessionName}"?\n\n` +
    `This will permanently delete:\n` +
    `• All chat messages and history\n` +
    `• Selected files and file sets\n` +
    `• Session settings and configuration\n` +
    `• All data from central storage\n\n` +
    `This action cannot be undone!`;
  
  if (confirm(confirmMessage)) {
    const success = await emit('delete-session', id);
    if (success) {
      // Force immediate save after successful deletion
      if (typeof window !== 'undefined' && window.debouncedSaveProjectState) {
        window.debouncedSaveProjectState();
      }
    }
  }
};

const startRename = (session) => {
  editingSessionId.value = session.id;
  editingName.value = session.name;
};

const saveRename = () => {
  if (editingName.value.trim() && editingSessionId.value) {
    emit('rename-session', editingSessionId.value, editingName.value.trim());
  }
  cancelRename();
};

const cancelRename = () => {
  editingSessionId.value = null;
  editingName.value = '';
};

const vFocus = {
  mounted: (el) => el.focus()
};
</script>

<style scoped>
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: .5rem;
}

.section-title {
  margin: 0;
  font-weight: 500;
  color: #aeb1b5;
  font-size: 0.9em;
}

.header-actions {
  display: flex;
  gap: 0.5rem;
}

.header-action-btn {
  background: #3a5b82;
  border: none;
  color: white;
  padding: 2px 6px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1.1em;
  line-height: 1.2;
}

.header-action-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.balance-info {
  background: #2a3b52;
  border: 1px solid #3a5b82;
  border-radius: 4px;
  padding: 0.5rem;
  margin-bottom: 0.5rem;
  display: flex;
  gap: 1rem;
  justify-content: space-around;
  font-size: 0.8em;
}

.balance-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.2rem;
}

.balance-label {
  color: #aeb1b5;
  font-size: 0.9em;
}

.balance-amount {
  font-weight: bold;
  font-size: 1.1em;
}

.balance-amount.remaining {
  color: #4CAF50;
}

.balance-amount.used {
  color: #ff9800;
}

.balance-amount.total {
  color: #2196F3;
}

.session-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  max-height: 30vh;
  overflow-y: auto;
}

.session-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.35rem 0.5rem;
  border-radius: 4px;
  background-color: #333;
  font-size: 0.9em;
}

.session-item.active {
  background-color: #4a71a3;
}

.session-item.deepseek-session {
  border-left: 3px solid #3a5b82;
}

.session-item.terminal-mode {
  border-left: 3px solid #8e579e;
}

.session-item.active.deepseek-session {
  border-left: 3px solid #5a7ba2;
}

.session-item.active.terminal-mode {
  border-left: 3px solid #a069b0;
}

.session-item.active .session-name {
  font-weight: bold;
}

.session-info {
  flex-grow: 1;
  display: flex;
  align-items: center;
  gap: 0.4rem;
  cursor: pointer;
  overflow: hidden;
}

.session-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.terminal-indicator {
  font-size: 0.8em;
  color: #a069b0;
  font-style: italic;
  margin-left: 0.3rem;
}

.session-token-count {
  font-size: 0.8em;
  color: #bbb;
  background-color: #222529;
  padding: 1px 6px;
  border-radius: 10px;
  flex-shrink: 0;
}

.session-balance-info {
  font-size: 0.8em;
  margin-left: auto;
  padding: 1px 6px;
  border-radius: 10px;
  flex-shrink: 0;
}

.session-used-balance {
  color: #ff9800;
  background-color: #332900;
  padding: 1px 6px;
  border-radius: 10px;
}

.session-item.active .session-token-count {
  background-color: #335a8f;
  color: #fff;
}

.session-item.active .session-used-balance {
  background-color: #664d00;
  color: #ffb74d;
}

.session-item-actions {
  display: flex;
  gap: 0.3rem;
  flex-shrink: 0;
}

.session-item-actions button {
  background: none;
  border: none;
  color: #ccc;
  cursor: pointer;
  font-size: 1em;
}

.delete-btn {
  color: #e57373;
}

.rename-input {
  width: 100%;
  background: #222;
  border: 1px solid #555;
  color: #eee;
  padding: 4px;
  border-radius: 3px;
}

.inline-edit-btn {
  background: none;
  border: none;
  color: #ccc;
  cursor: pointer;
  font-size: 1em;
  padding: 2px;
  line-height: 1;
  border-radius: 4px;
}

.inline-edit-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}

/* NEW: Terminal toggle button styles */
.terminal-toggle-btn {
  background: none;
  border: none;
  color: #ccc;
  cursor: pointer;
  font-size: 1em;
  padding: 2px;
  line-height: 1;
  border-radius: 4px;
  transition: all 0.2s ease;
}

.terminal-toggle-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
  transform: scale(1.1);
}

.terminal-toggle-btn.terminal-active {
  color: #a069b0;
  background-color: rgba(158, 87, 158, 0.2);
}

.terminal-toggle-btn.terminal-active:hover {
  color: #b57dc5;
  background-color: rgba(158, 87, 158, 0.3);
}
</style>