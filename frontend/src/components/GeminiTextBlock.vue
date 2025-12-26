<template>
  <div class="text-block" v-html="renderedHtml"></div>
</template>

<script setup>
import { computed } from 'vue';
import MarkdownIt from 'markdown-it';

const props = defineProps({
  text: { type: String, required: true },
});

// Initialize markdown-it. We disable 'fence' because code blocks
// are handled separately by GeminiCodeBlock.vue
const md = new MarkdownIt({
  html: false, // For security, do not allow raw HTML tags
  breaks: true, // Convert '\n' in paragraphs into <br>
  linkify: true, // Autoconvert URL-like text to links
}).disable('fence');

const renderedHtml = computed(() => {
  return md.render(props.text || '');
});
</script>

<style>
/* Styles for v-html must not be scoped */
.text-block {
  line-height: 1.7;
}
.text-block p:first-child {
  margin-top: 0;
}
.text-block p:last-child {
  margin-bottom: 0;
}
.text-block a {
  color: #61afef;
  text-decoration: none;
}
.text-block a:hover {
  text-decoration: underline;
}
.text-block ul,
.text-block ol {
  padding-left: 2em;
}
.text-block code {
  background-color: rgba(128, 128, 128, 0.15);
  padding: 0.2em 0.4em;
  margin: 0;
  font-size: 85%;
  border-radius: 3px;
  font-family: 'Fira Code', 'Courier New', monospace;
}
.text-block blockquote {
  border-left: 3px solid #5c6370;
  padding-left: 1em;
  margin-left: 0;
  color: #9da5b4;
}
</style>