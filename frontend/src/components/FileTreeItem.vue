<template>
  <div class="tree-item">
    <!-- MODIFIED: Directory now has a checkbox -->
    <div v-if="item.type === 'directory'" class="item-row directory">
      <input
        ref="dirCheckboxRef"
        type="checkbox"
        :checked="directorySelectionState === 'all'"
        @change.stop="$emit('select-directory', item)"
        @click.stop
        class="checkbox"
        title="Select/Deselect all files in this folder"
      />
      <div class="directory-info" @click="$emit('toggle-expand', item.path)">
        <span class="icon">{{ isExpanded ? '▼' : '►' }}</span>
        <span class="icon">📁</span>
        <span class="name" :title="item.name">{{ item.name }}</span>
      </div>
    </div>

    <!-- File Item (unchanged logic, but whole row is clickable) -->
    <div v-else class="item-row file" @click="$emit('toggle-file', item.path)">
      <input
        type="checkbox"
        :checked="isSelected"
        @change.stop="$emit('toggle-file', item.path)"
        @click.stop
        class="checkbox"
      />
      <span class="icon">📄</span>
      <span class="name" :title="item.name">{{ item.name }}</span>
    </div>

    <!-- Child Items (Recursive) -->
    <div v-if="isExpanded && item.children && item.children.length" class="children-container">
      <FileTreeItem
        v-for="child in item.children"
        :key="child.path"
        :item="child"
        :selected-paths="selectedPaths"
        :expanded-paths="expandedPaths"
        @toggle-file="$emit('toggle-file', $event)"
        @toggle-expand="$emit('toggle-expand', $event)"
        @select-directory="$emit('select-directory', $event)"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch, onMounted } from 'vue';

const props = defineProps({
  item: { type: Object, required: true },
  selectedPaths: { type: Array, required: true },
  expandedPaths: { type: Array, required: true },
});

defineEmits(['toggle-file', 'toggle-expand', 'select-directory']);

const dirCheckboxRef = ref(null);

const isExpanded = computed(() => props.expandedPaths.includes(props.item.path));
const isSelected = computed(() => props.item.type === 'file' && props.selectedPaths.includes(props.item.path));

// --- NEW: Logic for directory checkbox state (checked, indeterminate, or none) ---

const getAllFilePathsInItem = (directoryItem) => {
  let paths = [];
  if (!directoryItem.children) return [];
  function traverse(item) {
    if (item.type === 'file') {
      paths.push(item.path);
    } else if (item.type === 'directory' && item.children) {
      item.children.forEach(traverse);
    }
  }
  directoryItem.children.forEach(traverse);
  return paths;
};

const directorySelectionState = computed(() => {
  if (props.item.type !== 'directory') return 'none';

  const childFiles = getAllFilePathsInItem(props.item);
  if (childFiles.length === 0) return 'none'; // No files to select

  const selectedChildFilesCount = childFiles.filter(p => props.selectedPaths.includes(p)).length;

  if (selectedChildFilesCount === 0) return 'none';
  if (selectedChildFilesCount === childFiles.length) return 'all';
  return 'some'; // Indeterminate state
});

// The 'indeterminate' property must be set via JS, so we watch our computed state
watch(directorySelectionState, (newState) => {
  if (dirCheckboxRef.value) {
    dirCheckboxRef.value.indeterminate = newState === 'some';
  }
});
// Also set it on mount in case the initial state is indeterminate
onMounted(() => {
    if (dirCheckboxRef.value) {
        dirCheckboxRef.value.indeterminate = directorySelectionState.value === 'some';
    }
});

</script>

<style scoped>
.tree-item {
  padding-left: 1rem;
}
.item-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 4px 0;
  border-radius: 4px;
}
.item-row.directory {
  /* Directories no longer need special justification */
}
.item-row.file:hover,
.directory-info:hover {
  background-color: #3c4043;
}

.checkbox {
  cursor: pointer;
  flex-shrink: 0;
}
.file,
.directory-info {
  cursor: pointer;
}
.icon {
  width: 1.2rem;
  text-align: center;
  flex-shrink: 0;
}
.name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.directory-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-grow: 1;
  overflow: hidden;
}

.children-container {
  border-left: 1px solid #444;
}
</style>
