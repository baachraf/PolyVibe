<template>
  <div class="terminal-interface">
    <div class="terminal-header">
      <div class="header-left">
        <button @click="switchToGUI" class="header-btn" title="Switch back to GUI">
          ← Back to GUI
        </button>
        <span class="terminal-title">Terminal - {{ projectRootDisplay }}</span>
        <span v-if="shellInfo" class="shell-badge">{{ shellInfo }}</span>
      </div>
      <div class="terminal-controls">
        <button @click="clearTerminal" class="header-btn" title="Clear Terminal">
          Clear
        </button>
        <button @click="copyTerminalContent" class="header-btn" title="Copy Terminal Content">
          Copy
        </button>
        <button
          v-if="isConnected"
          @click="restartTerminal"
          class="header-btn"
          title="Restart Terminal"
        >
          Restart
        </button>
      </div>
    </div>

    <div ref="terminalContainer" class="terminal-container"></div>

    <div class="terminal-status">
      <div v-if="!isConnected && !connectionError" class="connection-status connecting">
        <span class="status-indicator"></span>
        Connecting to terminal...
      </div>
      <div v-else-if="connectionError" class="connection-status error">
        <span class="status-indicator"></span>
        {{ connectionError }}
        <button @click="retryConnection" class="retry-btn">Retry</button>
      </div>
      <div v-else class="connection-status connected">
        <span class="status-indicator"></span>
        Terminal connected - Working in: {{ projectRootDisplay }}
        <span v-if="messageCount > 0" class="message-count">{{ messageCount }} messages</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed, nextTick, watch } from 'vue';
import { Terminal } from 'xterm';
import { FitAddon } from 'xterm-addon-fit';
import { WebLinksAddon } from 'xterm-addon-web-links';
import 'xterm/css/xterm.css';

const props = defineProps({
  sessionId: { type: [String, Number], required: true },
  projectRoot: { type: String, required: true },
  terminalHistory: { type: Array, default: () => [] },
  shellType: { type: String, default: null } // 'pwsh', 'powershell', 'cmd', 'bash', 'zsh'
});

const emit = defineEmits(['switch-to-gui', 'update-terminal-history']);

// Refs
const terminalContainer = ref(null);
const terminal = ref(null);
const fitAddon = ref(null);
const webLinksAddon = ref(null);
const websocket = ref(null);
const isConnected = ref(false);
const connectionError = ref('');
const isTerminalInitialized = ref(false);
const isMounted = ref(false);
const addonsLoaded = ref(false);
const messageCount = ref(0);
const shellInfo = ref('');
const reconnectAttempts = ref(0);
const maxReconnectAttempts = 3;
const reconnectTimeout = ref(null);
const heartbeatInterval = ref(null);
const resizeObserver = ref(null);
const fitTimeout = ref(null);
const lastActivity = ref(Date.now());
const selectedShell = ref(props.shellType || '');

// Computed
const projectRootDisplay = computed(() => {
  if (!props.projectRoot) return 'No project root';
  const segments = props.projectRoot.split(/[/\\]/).filter(seg => seg);
  return segments.slice(-2).join('/') || props.projectRoot;
});

// Watch for session ID changes
watch(() => props.sessionId, () => {
  if (isConnected.value) {
    restartTerminal();
  }
});

const switchToGUI = () => {
  saveTerminalHistory();
  emit('switch-to-gui');
};

const saveTerminalHistory = () => {
  if (terminal.value && isTerminalInitialized.value) {
    try {
      const currentContent = getTerminalContent();
      if (currentContent.trim()) {
        emit('update-terminal-history', [...props.terminalHistory, currentContent]);
      }
    } catch (error) {
      console.error('Error saving terminal history:', error);
    }
  }
};

const getTerminalContent = () => {
  if (!terminal.value || !isTerminalInitialized.value) return '';

  try {
    const buffer = terminal.value.buffer.active;
    let content = '';

    for (let i = 0; i < buffer.length; i++) {
      const line = buffer.getLine(i);
      if (line) {
        content += line.translateToString(true) || '';
      }
      if (i < buffer.length - 1) {
        content += '\r\n';
      }
    }

    return content;
  } catch (error) {
    console.error('Error getting terminal content:', error);
    return '';
  }
};

const initializeTerminal = async () => {
  if (!isMounted.value) return;

  try {
    // Create terminal instance with enhanced configuration
    terminal.value = new Terminal({
      theme: {
        background: '#1e1e1e',
        foreground: '#cccccc',
        cursor: '#ffffff',
        cursorAccent: '#1e1e1e',
        selection: '#3a3a3a',
        black: '#000000',
        red: '#cd3131',
        green: '#0dbc79',
        yellow: '#e5e510',
        blue: '#2472c8',
        magenta: '#bc3fbc',
        cyan: '#11a8cd',
        white: '#e5e5e5',
        brightBlack: '#666666',
        brightRed: '#f14c4c',
        brightGreen: '#23d18b',
        brightYellow: '#f5f543',
        brightBlue: '#3b8eea',
        brightMagenta: '#d670d6',
        brightCyan: '#29b8db',
        brightWhite: '#e5e5e5'
      },
      fontSize: 14,
      fontFamily: '"Cascadia Code", "Fira Code", "Consolas", "Courier New", monospace',
      cursorBlink: true,
      cursorStyle: 'block',
      scrollback: 10000,
      convertEol: true,
      allowProposedApi: true,
      windowsMode: navigator.platform.includes('Win'),
      macOptionIsMeta: true,
      rightClickSelectsWord: true,
      fastScrollModifier: 'shift',
      fastScrollSensitivity: 5,
      scrollSensitivity: 1
    });

    // Create addons
    fitAddon.value = new FitAddon();
    webLinksAddon.value = new WebLinksAddon((event, uri) => {
      if (event.ctrlKey || event.metaKey) {
        window.open(uri, '_blank');
      }
    });

    // Open terminal first
    terminal.value.open(terminalContainer.value);

    // Load addons after terminal is opened
    terminal.value.loadAddon(fitAddon.value);
    terminal.value.loadAddon(webLinksAddon.value);
    addonsLoaded.value = true;

    await nextTick();

    // Fit terminal to container
    fitAddon.value.fit();

    // Setup ResizeObserver to handle container size changes
    if (terminalContainer.value) {
      resizeObserver.value = new ResizeObserver(() => {
        if (fitAddon.value && isTerminalInitialized.value) {
          try {
            fitAddon.value.fit();
          } catch (error) {
            console.error('Error fitting terminal on resize:', error);
          }
        }
      });
      resizeObserver.value.observe(terminalContainer.value);
    }

    // Delayed fit to catch any late layout changes
    if (fitTimeout.value) clearTimeout(fitTimeout.value);
    fitTimeout.value = setTimeout(() => {
      if (fitAddon.value && isTerminalInitialized.value) {
        try {
          fitAddon.value.fit();
        } catch (error) {
          console.error('Error fitting terminal after delay:', error);
        }
      }
    }, 200);

    // Handle terminal input
    terminal.value.onData((data) => {
      if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
        try {
          lastActivity.value = Date.now();
          websocket.value.send(JSON.stringify({ type: 'input', data: data }));
        } catch (error) {
          console.error('Failed to send input to terminal:', error);
          showTerminalError('Failed to send input');
        }
      }
    });

    // Handle terminal resize
    terminal.value.onResize(({ cols, rows }) => {
      if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
        try {
          websocket.value.send(JSON.stringify({ type: 'resize', cols, rows }));
        } catch (error) {
          console.error('Failed to send resize to terminal:', error);
        }
      }
    });

    // Handle paste
    terminal.value.onSelectionChange(() => {
      const selection = terminal.value.getSelection();
      if (selection) {
        // Store selection for copy operation
        terminal.value._lastSelection = selection;
      }
    });

    isTerminalInitialized.value = true;

    // Load terminal history if any
    if (props.terminalHistory && props.terminalHistory.length > 0) {
      terminal.value.write('\x1b[2J\x1b[H'); // Clear screen and move cursor to top
      props.terminalHistory.forEach(historyItem => {
        terminal.value.write(historyItem + '\r\n');
      });
      terminal.value.write('\x1b[90m--- Terminal History Loaded ---\x1b[0m\r\n\r\n');
    }

    connectWebSocket();
  } catch (error) {
    console.error('Failed to initialize terminal:', error);
    connectionError.value = `Terminal initialization failed: ${error.message}`;
  }
};

const connectWebSocket = () => {
  if (!isMounted.value) return;

  try {
    connectionError.value = '';

    // Build WebSocket URL with optional shell type
    const params = new URLSearchParams({
      session_id: props.sessionId,
      project_root: props.projectRoot
    });

    if (selectedShell.value) {
      params.append('shell_type', selectedShell.value);
    }

    const wsUrl = `ws://localhost:8001/terminal?${params.toString()}`;
    console.log('Connecting to:', wsUrl);

    websocket.value = new WebSocket(wsUrl);

    websocket.value.onopen = () => {
      console.log('Terminal WebSocket connected');
      isConnected.value = true;
      connectionError.value = '';
      reconnectAttempts.value = 0;
      messageCount.value = 0;

      // Send initial resize
      if (terminal.value && fitAddon.value) {
        const { cols, rows } = terminal.value;
        websocket.value.send(JSON.stringify({ type: 'resize', cols, rows }));
      }

      // Start heartbeat
      startHeartbeat();

      // Show connection message
      if (terminal.value && isTerminalInitialized.value) {
        terminal.value.write('\x1b[32m✓ Terminal connected\x1b[0m\r\n');
      }
    };

    websocket.value.onmessage = (event) => {
      lastActivity.value = Date.now();
      messageCount.value++;

      if (terminal.value && isTerminalInitialized.value) {
        try {
          const data = event.data;

          // Try to parse as JSON first (for control messages)
          try {
            const message = JSON.parse(data);

            // Handle control messages (don't display in terminal)
            if (message.type === 'pong') {
              // Heartbeat response - just update activity, don't display
              return;
            } else if (message.type === 'connected') {
              // Connection confirmation
              shellInfo.value = message.shell_type || '';
              return;
            } else if (message.type === 'error') {
              // Error message - display in terminal with formatting
              terminal.value.write(`\r\n\x1b[31m✗ Error: ${message.message}\x1b[0m\r\n`);
              return;
            }
            // If it's a JSON message we don't recognize, fall through to write it
          } catch (e) {
            // Not JSON, it's terminal output - continue to write it
          }

          // Check for shell info (first message might contain shell type)
          if (messageCount.value === 1) {
            detectShellType(data);
          }

          // Write data to terminal
          terminal.value.write(data);
        } catch (error) {
          console.error('Error writing to terminal:', error);
        }
      }
    };

    websocket.value.onclose = (event) => {
      console.log('Terminal WebSocket disconnected:', event.code, event.reason);
      isConnected.value = false;
      stopHeartbeat();

      if (event.code !== 1000 && event.code !== 1005) {
        const reason = event.reason || 'Connection lost';
        connectionError.value = `Terminal disconnected: ${reason}`;

        if (terminal.value && isTerminalInitialized.value) {
          terminal.value.write(`\r\n\x1b[31m✗ Terminal disconnected: ${reason}\x1b[0m\r\n`);
        }

        // Attempt reconnection
        if (reconnectAttempts.value < maxReconnectAttempts && isMounted.value) {
          attemptReconnect();
        }
      }
    };

    websocket.value.onerror = (error) => {
      console.error('Terminal WebSocket error:', error);
      connectionError.value = 'WebSocket connection failed';
      isConnected.value = false;
      stopHeartbeat();
    };

  } catch (error) {
    console.error('Failed to connect to terminal:', error);
    connectionError.value = `Connection error: ${error.message}`;

    if (terminal.value && isTerminalInitialized.value) {
      terminal.value.write(`\r\n\x1b[31m✗ Failed to connect: ${error.message}\x1b[0m\r\n`);
    }
  }
};

const detectShellType = (data) => {
  // Try to detect shell type from initial output
  if (data.includes('PowerShell') || data.includes('PS ')) {
    shellInfo.value = 'PowerShell';
  } else if (data.includes('bash')) {
    shellInfo.value = 'Bash';
  } else if (data.includes('zsh')) {
    shellInfo.value = 'Zsh';
  } else if (data.includes('Microsoft Windows')) {
    shellInfo.value = 'CMD';
  } else if (props.shellType) {
    shellInfo.value = props.shellType.toUpperCase();
  }
};

const startHeartbeat = () => {
  stopHeartbeat();

  heartbeatInterval.value = setInterval(() => {
    if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
      // Check if connection is still alive
      const timeSinceActivity = Date.now() - lastActivity.value;

      if (timeSinceActivity > 30000) { // 30 seconds
        console.warn('No activity for 30s, connection might be dead');
      }

      // Send ping (some servers expect this)
      try {
        websocket.value.send(JSON.stringify({ type: 'ping' }));
      } catch (error) {
        console.error('Heartbeat failed:', error);
      }
    }
  }, 15000); // Every 15 seconds
};

const stopHeartbeat = () => {
  if (heartbeatInterval.value) {
    clearInterval(heartbeatInterval.value);
    heartbeatInterval.value = null;
  }
};

const attemptReconnect = () => {
  if (reconnectTimeout.value) {
    clearTimeout(reconnectTimeout.value);
  }

  reconnectAttempts.value++;
  const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.value - 1), 10000);

  connectionError.value = `Reconnecting in ${Math.round(delay / 1000)}s... (Attempt ${reconnectAttempts.value}/${maxReconnectAttempts})`;

  if (terminal.value && isTerminalInitialized.value) {
    terminal.value.write(`\r\n\x1b[33m⟳ Reconnecting in ${Math.round(delay / 1000)}s...\x1b[0m\r\n`);
  }

  reconnectTimeout.value = setTimeout(() => {
    if (isMounted.value) {
      console.log(`Reconnection attempt ${reconnectAttempts.value}`);
      connectWebSocket();
    }
  }, delay);
};

const retryConnection = () => {
  reconnectAttempts.value = 0;
  if (websocket.value) {
    websocket.value.close();
  }
  if (reconnectTimeout.value) {
    clearTimeout(reconnectTimeout.value);
  }
  setTimeout(() => {
    connectWebSocket();
  }, 500);
};

const sendSignal = (signal) => {
  if (websocket.value && websocket.value.readyState === WebSocket.OPEN) {
    try {
      websocket.value.send(JSON.stringify({ type: 'signal', signal }));

      if (terminal.value && isTerminalInitialized.value) {
        terminal.value.write(`\x1b[90m[${signal} sent]\x1b[0m\r\n`);
      }
    } catch (error) {
      console.error('Failed to send signal:', error);
      showTerminalError('Failed to send signal');
    }
  }
};

const clearTerminal = () => {
  if (terminal.value && isTerminalInitialized.value) {
    terminal.value.clear();
    terminal.value.write('\x1b[2J\x1b[H'); // Full clear and home
    terminal.value.focus();
  }
};

const copyTerminalContent = async () => {
  if (terminal.value && isTerminalInitialized.value) {
    try {
      const selection = terminal.value.getSelection();
      const contentToCopy = selection || getTerminalContent();

      await navigator.clipboard.writeText(contentToCopy);

      if (terminal.value) {
        terminal.value.write('\r\n\x1b[32m✓ Copied to clipboard\x1b[0m\r\n');
      }
    } catch (error) {
      console.error('Failed to copy terminal content:', error);
      showTerminalError('Failed to copy to clipboard');
    }
  }
};

const restartTerminal = () => {
  messageCount.value = 0;
  shellInfo.value = '';
  reconnectAttempts.value = 0;

  if (websocket.value) {
    websocket.value.close();
  }

  if (terminal.value && isTerminalInitialized.value) {
    terminal.value.write('\r\n\x1b[33m⟳ Restarting terminal...\x1b[0m\r\n');
  }

  setTimeout(() => {
    connectWebSocket();
  }, 500);
};

const changeShell = () => {
  if (isConnected.value) {
    // Restart with new shell
    restartTerminal();
  }
};

const showTerminalError = (message) => {
  if (terminal.value && isTerminalInitialized.value) {
    terminal.value.write(`\r\n\x1b[31m✗ ${message}\x1b[0m\r\n`);
  }
};

const handleResize = () => {
  if (fitAddon.value && isTerminalInitialized.value && isMounted.value && terminal.value) {
    try {
      fitAddon.value.fit();
    } catch (error) {
      console.error('Error handling resize:', error);
    }
  }
};

const cleanupTerminal = () => {
  window.removeEventListener('resize', handleResize);
  if (resizeObserver.value) {
    resizeObserver.value.disconnect();
    resizeObserver.value = null;
  }
  if (fitTimeout.value) clearTimeout(fitTimeout.value);

  stopHeartbeat();

  if (reconnectTimeout.value) {
    clearTimeout(reconnectTimeout.value);
  }

  if (websocket.value) {
    try {
      websocket.value.close();
    } catch (error) {
      console.error('Error closing WebSocket:', error);
    }
  }

  if (terminal.value) {
    try {
      if (addonsLoaded.value) {
        terminal.value.dispose();
      }
    } catch (error) {
      console.error('Error disposing terminal:', error);
    }
  }

  isTerminalInitialized.value = false;
  addonsLoaded.value = false;
  terminal.value = null;
  fitAddon.value = null;
  webLinksAddon.value = null;
  websocket.value = null;
};

// Handle visibility change to reconnect if needed
const handleVisibilityChange = () => {
  if (!document.hidden && !isConnected.value && isMounted.value) {
    console.log('Page visible again, checking connection...');
    if (websocket.value && websocket.value.readyState !== WebSocket.OPEN) {
      retryConnection();
    }
  }
};

onMounted(() => {
  isMounted.value = true;
  initializeTerminal();
  window.addEventListener('resize', handleResize);
  document.addEventListener('visibilitychange', handleVisibilityChange);
});

onUnmounted(() => {
  isMounted.value = false;
  saveTerminalHistory();
  cleanupTerminal();
  document.removeEventListener('visibilitychange', handleVisibilityChange);
});
</script>

<style scoped>
.terminal-interface {
  height: 100%;
  display: flex;
  flex-direction: column;
  background-color: #1e1e1e;
  font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
}

.terminal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  background-color: #2d2d2d;
  border-bottom: 1px solid #444;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.terminal-title {
  color: #cccccc;
  font-weight: 500;
  font-size: 0.9em;
}

.shell-badge {
  background-color: #3a5b82;
  color: #ffffff;
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 0.75em;
  font-weight: 600;
  text-transform: uppercase;
}

.shell-selector {
  background-color: #2d2d2d;
  color: #cccccc;
  border: 1px solid #444;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.85em;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.2s;
}

.shell-selector:hover:not(:disabled) {
  border-color: #3a5b82;
  background-color: #333;
}

.shell-selector:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.terminal-controls {
  display: flex;
  gap: 0.5rem;
}

.header-btn {
  background-color: #3a5b82;
  border: none;
  color: white;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85em;
  transition: all 0.2s;
  font-family: inherit;
}

.header-btn:hover:not(:disabled) {
  background-color: #4a71a3;
  transform: translateY(-1px);
}

.header-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.terminal-container {
  flex-grow: 1;
  padding: 8px;
  overflow: hidden;
}

/* Custom scrollbar for terminal */
.terminal-container :deep(.xterm-viewport) {
  scrollbar-width: thin;
  scrollbar-color: #4a4a4a #2d2d2d;
}

.terminal-container :deep(.xterm-viewport::-webkit-scrollbar) {
  width: 10px;
}

.terminal-container :deep(.xterm-viewport::-webkit-scrollbar-track) {
  background: #2d2d2d;
}

.terminal-container :deep(.xterm-viewport::-webkit-scrollbar-thumb) {
  background: #4a4a4a;
  border-radius: 5px;
}

.terminal-container :deep(.xterm-viewport::-webkit-scrollbar-thumb:hover) {
  background: #5a5a5a;
}

.terminal-status {
  padding: 8px 16px;
  background-color: #2d2d2d;
  border-top: 1px solid #444;
  flex-shrink: 0;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85em;
  font-weight: 500;
}

.connection-status.connecting {
  color: #ff9800;
}

.connection-status.connected {
  color: #4CAF50;
}

.connection-status.error {
  color: #f44336;
}

.message-count {
  margin-left: auto;
  color: #999;
  font-size: 0.9em;
}

.retry-btn {
  background-color: #ff9800;
  border: none;
  color: white;
  padding: 4px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.8em;
  margin-left: 1rem;
  transition: background-color 0.2s;
}

.retry-btn:hover {
  background-color: #fb8c00;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.connecting .status-indicator {
  background-color: #ff9800;
  animation: pulse 1.5s infinite;
}

.connected .status-indicator {
  background-color: #4CAF50;
}

.error .status-indicator {
  background-color: #f44336;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0% { opacity: 1; }
  50% { opacity: 0.5; }
  100% { opacity: 1; }
}
</style>