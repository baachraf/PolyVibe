<template>
  <div class="commit-diff-viewer">
    <div class="file-list">
      <h5>Modified Files</h5>
      <ul>
        <li
          v-for="file in files"
          :key="file.path"
          @click="selectedFile = file"
          :class="{ selected: selectedFile && selectedFile.path === file.path }"
        >
          {{ file.path }}
        </li>
      </ul>
    </div>
    <div class="diff-view">
      <GitDiffViewer
        v-if="selectedFile"
        :project-root="projectRoot"
        :diff-content-prop="selectedFile.diff"
      />
      <div v-else class="no-file-selected">
        Select a file to view its diff.
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import GitDiffViewer from './GitDiffViewer.vue';

const props = defineProps({
  projectRoot: { type: String, required: true },
  files: { type: Array, required: true },
});

const selectedFile = ref(null);

onMounted(() => {
  if (props.files && props.files.length > 0) {
    selectedFile.value = props.files[0];
  }
});
</script>

<style scoped>
.commit-diff-viewer {
  display: flex;
  height: 100%;
}
.file-list {
  width: 30%;
  border-right: 1px solid #444;
  padding: 1rem;
  overflow-y: auto;
}
.file-list h5 {
  margin-top: 0;
}
.file-list ul {
  list-style: none;
  padding: 0;
  margin: 0;
}
.file-list li {
  cursor: pointer;
  padding: 0.5rem;
  border-radius: 4px;
}
.file-list li:hover {
  background-color: #3c4043;
}
.file-list li.selected {
  background-color: #4a71a3;
}
.diff-view {
  width: 70%;
  overflow-y: auto;
}
.no-file-selected {
  padding: 2rem;
  text-align: center;
  color: #9e9e9e;
}
</style>
