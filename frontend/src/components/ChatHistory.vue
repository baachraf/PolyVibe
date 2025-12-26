<template>
  <div class="chat-history">
    <div ref="scrollContainerRef" class="scroll-container" :style="{'--chat-font-size': fontSize + 'px'}">
      <div v-if="!messages || messages.length === 0" class="empty-chat">
        <div class="welcome-message">
          <h2>PolyVibe</h2>
          <p>Select files, write a prompt, and let's get building!</p>
        </div>
      </div>
      <div v-else class="messages-container">
        <ChatMessage
          v-for="(message, index) in messages"
          :key="message.id"
          :message="message"
          :font-size="fontSize"
          :project-root="projectRoot"
          :context-files="getContextForMessage(index).files"
          :project-root-for-context="getContextForMessage(index).projectRoot"
          :is-selected="message.id === selectedMessageId"
          @delete-message="$emit('delete-message', $event)"
          @rerun-prompt="$emit('rerun-prompt', $event)"
          @save-title="$emit('save-title', $event)"
          @apply-code-to-file="$emit('apply-code-to-file', $event)"
          @select-message="$emit('message-selected', $event)"
          @branch-from-here="$emit('branch-from-here', $event)"
          @branch-to-here="$emit('branch-to-here', $event)"
          @accept-solution="$emit('accept-solution', $event)"
          @request-refactor-review="$emit('request-refactor-review', $event)"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, defineExpose } from 'vue';
import ChatMessage from './ChatMessage.vue';


const props = defineProps({
  messages: Array,
  projectRoot: String,
  selectedMessageId: [String, Number],
  fontSize: { type: Number, default: 14 }
});
defineEmits([
    'delete-message',
    'rerun-prompt',
    'save-title',
    'apply-code-to-file',
    'message-selected',
    'branch-from-here',
    'branch-to-here',
    'accept-solution',
    'request-refactor-review'
]);

const scrollContainerRef = ref(null);

const getContextForMessage = (index) => {
  const currentMessage = props.messages[index];
  if (currentMessage.role !== 'model') {
    return { files: {}, projectRoot: null };
  }
  for (let i = index - 1; i >= 0; i--) {
    const prevMessage = props.messages[i];
    if (prevMessage.role === 'user') {
      return {
        files: prevMessage.files || {},
        projectRoot: prevMessage.projectRoot
      };
    }
  }
  return { files: {}, projectRoot: null };
};

const scrollToTop = () => {
  scrollContainerRef.value?.scrollTo({ top: 0, behavior: 'smooth' });
};

const scrollToBottom = () => {
  if (scrollContainerRef.value) {
    scrollContainerRef.value.scrollTo({
      top: scrollContainerRef.value.scrollHeight,
      behavior: 'smooth'
    });
  }
};

const isAtBottom = () => {
    if (!scrollContainerRef.value) return false;
    const { scrollTop, scrollHeight, clientHeight } = scrollContainerRef.value;
    return scrollHeight - scrollTop - clientHeight < 1;
};

defineExpose({
  scrollContainerRef,
  scrollToTop,
  scrollToBottom,
  isAtBottom
});
</script>

<style scoped>
.chat-history { flex-grow: 1; background-color: var(--bg-color); display: flex; flex-direction: column; overflow: hidden; }
.scroll-container { flex-grow: 1; overflow-y: auto; padding: 0 0.5rem; }
.messages-container { padding-top: 0.5rem; padding-bottom: 0.5rem; }
.empty-chat { height: 100%; display: flex; justify-content: center; align-items: center; text-align: center; color: #888; }
.welcome-message h2 { font-size: 1.8rem; color: var(--text-color); margin-bottom: 0.5rem; }
.welcome-message p { font-size: 1rem; color: #9e9e9e; }
</style>