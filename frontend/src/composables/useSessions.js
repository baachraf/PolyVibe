// src/composables/useSessions.js
import { ref, computed, nextTick } from 'vue';

export function useSessions() {
  const sessions = ref([]);
  const activeSessionId = ref(null);

  // Default ignore patterns for new sessions
  const DEFAULT_FILE_TREE_IGNORE_PATTERNS = [
    '.git',
    'node_modules',
    'dist',
    'build',
    '*.log'
  ];
  const DEFAULT_EMBEDDING_IGNORE_PATTERNS = [
    'scripts/large-data-file.js',
    'generated/**',
    '*.min.js',
    'docs/**'
  ];

  const activeSession = computed(() => {
    if (!activeSessionId.value) return null;
    return sessions.value.find(s => s.id === activeSessionId.value);
  });

  const loadSessionsFromDisk = (diskSessions, activeId) => {
    if (diskSessions && Array.isArray(diskSessions)) {
      sessions.value = diskSessions;
      sessions.value.forEach(s => {
        if (!s || typeof s !== 'object') return;
        // FIX: Ensure ID is always a number for consistent comparisons
        if (typeof s.id === 'string') {
          s.id = parseInt(s.id, 10);
        }
        if (!Array.isArray(s.messages)) s.messages = [];
        
        // FIX: Ensure fileSets property exists
        if (!Array.isArray(s.fileSets)) s.fileSets = [];
        
        // Add new workspaceAnalysisCache property if it doesn't exist
        if (s.workspaceAnalysisCache === undefined) {
          s.workspaceAnalysisCache = null;
        }
        
        // NEW: Add terminal mode properties with defaults
        if (s.interfaceMode === undefined) {
          s.interfaceMode = 'gui'; // 'gui' or 'terminal'
        }
        if (s.terminalHistory === undefined) {
          s.terminalHistory = [];
        }
        
        // NEW: Add default ignore patterns for backward compatibility
        if (s.ignorePatterns === undefined) {
          s.ignorePatterns = DEFAULT_FILE_TREE_IGNORE_PATTERNS;
        }
        if (s.embeddingIgnorePatterns === undefined) {
          s.embeddingIgnorePatterns = DEFAULT_EMBEDDING_IGNORE_PATTERNS;
        }

        s.messages.forEach(m => {
          if (!m || typeof m !== 'object') return;
          if (m.customTitle === undefined) m.customTitle = null;
          if (m.isLoading === undefined) m.isLoading = false;
          if (m.duration === undefined) m.duration = null;
          m.isCollapsed = true;
        });
        const messageCount = s.messages.length;
        if (messageCount > 0) s.messages[messageCount - 1].isCollapsed = false;
        if (messageCount > 1) s.messages[messageCount - 2].isCollapsed = false;
      });
    } else {
      sessions.value = [];
    }
    // FIX: Ensure activeId is a number for consistent comparisons
    if (activeId) {
      activeSessionId.value = typeof activeId === 'string' ? parseInt(activeId, 10) : activeId;
    } else {
      activeSessionId.value = null;
    }
  };

const createNewSession = (sessionData = {}) => {
  const { messages, ...restOfSessionData } = sessionData;

  // FIX: Calculate session number based on existing sessions
  const sessionNumber = sessions.value.length + 1;

  const newSession = {
    ...restOfSessionData,
    id: restOfSessionData.id || Date.now(),
    name: restOfSessionData.name || `Session ${sessionNumber}`,
    messages: messages || [],
    tokenCount: restOfSessionData.tokenCount || 0,
    workspaceAnalysisCache: restOfSessionData.workspaceAnalysisCache || null,
    // ENSURE fileSets is included
    fileSets: restOfSessionData.fileSets || [],
    // Session-specific settings
    ignorePatterns: restOfSessionData.ignorePatterns !== undefined ? restOfSessionData.ignorePatterns : DEFAULT_FILE_TREE_IGNORE_PATTERNS,
    embeddingIgnorePatterns: restOfSessionData.embeddingIgnorePatterns !== undefined ? restOfSessionData.embeddingIgnorePatterns : DEFAULT_EMBEDDING_IGNORE_PATTERNS,
    // Terminal mode properties with defaults
    interfaceMode: restOfSessionData.interfaceMode || 'gui',
    terminalHistory: restOfSessionData.terminalHistory || []
  };

  // CRITICAL FIX: Use Vue's reactive array methods
  sessions.value = [newSession, ...sessions.value];

  switchSession(newSession.id);

  // Trigger immediate save after session creation  
  // Note: The actual save will be triggered by the watchers in App.vue

  return newSession;
};
  const switchSession = (id) => {
    if (sessions.value.some(s => s.id === id)) {
      activeSessionId.value = id;
    }
  };

  const deleteSession = (sessionId) => {
    const index = sessions.value.findIndex(s => s.id === sessionId);
    if (index !== -1) {
      sessions.value.splice(index, 1);

      // If we deleted the active session, switch to another one
      if (activeSessionId.value === sessionId) {
        if (sessions.value.length > 0) {
          activeSessionId.value = sessions.value[0].id;
        } else {
          activeSessionId.value = null;
        }
      }

      // Note: The actual save will be triggered by the watchers in App.vue
    }
  };

  const updateSession = (id, updates) => {
    const index = sessions.value.findIndex(s => s.id === id);
    if (index !== -1) {
      // By creating a new object, we ensure Vue's reactivity system detects the change.
      sessions.value[index] = { ...sessions.value[index], ...updates };
    }
  };

  const renameSession = (id, newName) => {
    updateSession(id, { name: newName });
  };
  
  const clearMessagesInSession = (id) => {
    updateSession(id, { messages: [] });
  };

  const acceptSolutionInSession = (sessionId, messageId) => {
    const session = sessions.value.find(s => s.id === sessionId);
    if (!session) return;

    const message = session.messages.find(m => m.id === messageId);
    if (!message || message.role !== 'model') {
      console.warn("Accept solution called on an invalid message");
      return;
    }

    const originalText = message.text;
    const codeStrippedText = originalText.replace(/```[\s\S]*?```/g, '[...code block removed...]').trim();
    const finalText = `✅ **Solution Accepted:** Code blocks have been removed to save tokens.\n\n${codeStrippedText}`;
    
    // Create a new, updated message object
    const updatedMessage = {
      ...message,
      text: finalText,
      customTitle: (!message.customTitle || message.customTitle.toLowerCase().includes('model')) ? 'Solution Summary' : message.customTitle
    };

    // Create a new messages array with the updated message
    const newMessages = session.messages.map(m => m.id === messageId ? updatedMessage : m);
    updateSession(sessionId, { messages: newMessages });
  };

  const addMessageToSession = (id, message) => {
    const session = sessions.value.find(s => s.id === id);
    if (session) {
      session.messages.push({ isLoading: false, ...message, customTitle: null });
      nextTick(() => {
        const chatHistory = document.querySelector('.scroll-container');
        if (chatHistory) {
          chatHistory.scrollTop = chatHistory.scrollHeight;
        }
      });
    }
  };

  const deleteMessageInSession = (messageId) => {
    if (!activeSession.value) return;
    const index = activeSession.value.messages.findIndex(m => m.id === messageId);
    if (index !== -1) {
      activeSession.value.messages.splice(index, 1);
    }
  };

  const updateMessageInSession = (sessionId, messageId, updates) => {
    const session = sessions.value.find(s => s.id === sessionId);
    if (!session) return;
    const message = session.messages.find(m => m.id === messageId);
    if (message) {
      Object.assign(message, updates);
    }
  };

  const toggleAllMessagesInSession = (sessionId) => {
    const session = sessions.value.find(s => s.id === sessionId);
    if (!session || session.messages.length === 0) return;
    const areAllCollapsed = session.messages.every(m => m.isCollapsed);
    session.messages.forEach(m => {
      m.isCollapsed = !areAllCollapsed;
    });
  };

  // NEW: Toggle interface mode between GUI and Terminal
  const toggleSessionInterfaceMode = (sessionId) => {
    const session = sessions.value.find(s => s.id === sessionId);
    if (session) {
      const newMode = session.interfaceMode === 'gui' ? 'terminal' : 'gui';
      updateSession(sessionId, { interfaceMode: newMode });
    }
  };

  // NEW: Update terminal history for a session
  const updateTerminalHistory = (sessionId, history) => {
    updateSession(sessionId, { terminalHistory: history });
  };

  return {
    sessions,
    activeSessionId,
    activeSession,
    loadSessionsFromDisk,
    createNewSession,
    switchSession,
    deleteSession,
    renameSession,
    updateSession,
    addMessageToSession,
    deleteMessageInSession,
    updateMessageInSession,
    toggleAllMessagesInSession,
    clearMessagesInSession,
    acceptSolutionInSession,
    // NEW: Terminal mode methods
    toggleSessionInterfaceMode,
    updateTerminalHistory
  };
}