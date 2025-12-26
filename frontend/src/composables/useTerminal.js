
import { ref, onMounted, onUnmounted, computed } from 'vue';
import { v4 as uuidv4 } from 'uuid';
import * as api from '../services/api';

// State
const sessionId = ref(null);
const isConnected = ref(false);
const connectionError = ref('');
const websocket = ref(null);
const shellInfo = ref('');
const messageCount = ref(0);
const lastActivity = ref(Date.now());

// Private state
let reconnectAttempts = 0;
const maxReconnectAttempts = 5;
let reconnectTimeout = null;
let heartbeatInterval = null;

export function useTerminal(projectRoot) {
  const initialize = async () => {
    // Try to get the last terminal session ID from backend storage
    try {
      const settings = await api.getGeneralSettings();
      if (settings && settings.terminalSessionId) {
        sessionId.value = settings.terminalSessionId;
      } else {
        sessionId.value = uuidv4();
        // Save to backend storage
        await api.saveGeneralSettings({
          ...settings,
          terminalSessionId: sessionId.value
        });
      }
    } catch (error) {
      console.warn("Could not get terminal session from backend, generating new one:", error);
      sessionId.value = uuidv4();
    }
    connect();
  };

  const connect = () => {
    if (!sessionId.value || !projectRoot.value) {
      connectionError.value = "Session ID or project root is missing.";
      return;
    }

    const params = new URLSearchParams({
      session_id: sessionId.value,
      project_root: projectRoot.value,
      // shell_type: 'pwsh', // Or make this configurable
      cols: 80, // Default, will be updated on resize
      rows: 24,
    });

    const wsUrl = `ws://localhost:8001/terminal?${params.toString()}`;
    console.log('Connecting terminal to:', wsUrl);

    websocket.value = new WebSocket(wsUrl);

    websocket.value.onopen = () => {
      console.log('Terminal WebSocket connected');
      isConnected.value = true;
      connectionError.value = '';
      reconnectAttempts = 0;
      startHeartbeat();
    };

    websocket.value.onmessage = (event) => {
      lastActivity.value = Date.now();
      messageCount.value++;
      // The message event is handled by the component
    };

    websocket.value.onclose = (event) => {
      console.log('Terminal WebSocket disconnected:', event.code, event.reason);
      isConnected.value = false;
      stopHeartbeat();
      if (event.code !== 1000 && event.code !== 1005) {
        const reason = event.reason || 'Connection lost';
        connectionError.value = `Terminal disconnected: ${reason}`;
        if (reconnectAttempts < maxReconnectAttempts) {
          attemptReconnect();
        }
      }
    };

    websocket.value.onerror = (error) => {
      console.error('Terminal WebSocket error:', error);
      connectionError.value = 'WebSocket connection failed.';
      isConnected.value = false;
      stopHeartbeat();
    };
  };

  const sendMessage = (message) => {
    if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
      try {
        websocket.value.send(JSON.stringify(message));
        lastActivity.value = Date.now();
      } catch (error) {
        console.error('Failed to send terminal message:', error);
      }
    }
  };

  const attemptReconnect = () => {
    if (reconnectTimeout) {
      clearTimeout(reconnectTimeout);
    }
    reconnectAttempts++;
    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts - 1), 10000);
    console.log(`Attempting to reconnect terminal in ${delay}ms...`);
    reconnectTimeout = setTimeout(connect, delay);
  };

  const startHeartbeat = () => {
    stopHeartbeat();
    heartbeatInterval = setInterval(() => {
      if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
        sendMessage({ type: 'ping', timestamp: Date.now() });
      }
    }, 15000);
  };

  const stopHeartbeat = () => {
    if (heartbeatInterval) {
      clearInterval(heartbeatInterval);
      heartbeatInterval = null;
    }
  };

  const closeConnection = () => {
    stopHeartbeat();
    if (websocket.value) {
      websocket.value.close(1000, 'Component unmounted');
    }
  };
  
  const restart = () => {
    closeConnection();
    setTimeout(connect, 500);
  };

  onMounted(() => {
    // The App.vue component will call initialize
  });

  onUnmounted(() => {
    // Don't close the connection here to keep it alive
    // closeConnection();
  });

  return {
    sessionId,
    isConnected,
    connectionError,
    websocket,
    shellInfo,
    messageCount,
    initialize,
    sendMessage,
    restart,
  };
}
