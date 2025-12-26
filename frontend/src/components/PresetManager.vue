<template>
  <div class="preset-manager">
    <div class="section-header">
      <h4 class="section-title">Presets</h4>
      <button @click="toggleAddForm" class="new-session-btn" title="Add Preset">{{ showAddForm ? '–' : '+' }}</button>
    </div>

    <!-- Add Preset Form -->
    <div v-if="showAddForm" class="add-preset-form">
      <input v-model="newPreset.name" placeholder="Preset Name (e.g., 'Code Reviewer')" />
      <textarea v-model="newPreset.content" placeholder="Preset content... (e.g., 'Review the following code for bugs...')"></textarea>
      <div class="form-row">
        <select v-model="newPreset.position">
          <option value="before">Before Prompt</option>
          <option value="after">After Prompt</option>
        </select>
        <div class="form-row-actions">
           <input type="checkbox" v-model="newPreset.isFavorite" id="new-preset-favorite" />
           <label for="new-preset-favorite" title="Show this preset in the prompt input bar">Favorite</label>
           <button @click="addPreset">Add</button>
        </div>
      </div>
    </div>

    <!-- List of Presets -->
    <div class="preset-list">
      <div v-for="preset in presets" :key="preset.name" class="preset-item">

        <div v-if="editingPresetName === preset.name" class="edit-form">
          <input v-model="editingData.name" class="edit-name-input" placeholder="Preset Name"/>
          <textarea v-model="editingData.content" class="edit-textarea"></textarea>
          <div class="edit-controls">
            <select v-model="editingData.position">
              <option value="before">Before Prompt</option>
              <option value="after">After Prompt</option>
            </select>
             <div class="edit-favorite">
                <input type="checkbox" v-model="editingData.isFavorite" :id="'edit-fav-' + preset.name" />
                <label :for="'edit-fav-' + preset.name">Favorite</label>
            </div>
            <div class="edit-actions">
              <button @click="saveEdit" class="save-btn">Save</button>
              <button @click="cancelEdit" class="cancel-btn">Cancel</button>
            </div>
          </div>
        </div>

        <div v-else class="preset-display">
            <div class="preset-info" :title="preset.tooltip || preset.name">
                <input
                  type="checkbox"
                  :checked="activePresetNames.includes(preset.name)"
                  @change="$emit('toggle-preset', preset.name)"
                  class="preset-toggle"
                />
                <button
                  @click="$emit('toggle-favorite', preset.name)"
                  class="favorite-btn"
                  :class="{ 'is-favorite': preset.isFavorite }"
                  :title="preset.isFavorite ? 'Remove from favorites' : 'Add to favorites'">
                    ★
                </button>
                <button @click="startEdit(preset)" title="Edit Preset" class="inline-edit-btn">✎</button>
                <span class="preset-name">{{ preset.name }}</span>
                <span class="preset-position">({{ preset.position }})</span>
            </div>
            <div class="preset-actions">
                <button @click="toggleView(preset.name)" title="View Content">👁️</button>
                <button @click="$emit('request-delete-preset', preset.name)" class="delete-btn" title="Delete Preset">🗑️</button>
            </div>
        </div>
        <!-- Content viewer -->
        <div v-if="viewingPresetName === preset.name" class="preset-content-viewer">
          <pre>{{ preset.content }}</pre>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';

defineProps({
  presets: Array,
  activePresetNames: Array
});

const emit = defineEmits(['add-preset', 'update-preset', 'request-delete-preset', 'toggle-preset', 'toggle-favorite']);

const showAddForm = ref(false);
const newPreset = ref({ name: '', content: '', position: 'before', isFavorite: false });

const editingPresetName = ref(null);
const editingData = ref({ name: '', content: '', position: 'before', isFavorite: false });

const viewingPresetName = ref(null);

const toggleAddForm = () => { showAddForm.value = !showAddForm.value; };

const addPreset = () => {
  if (newPreset.value.name.trim() && newPreset.value.content.trim()) {
    emit('add-preset', { ...newPreset.value });
    newPreset.value = { name: '', content: '', position: 'before', isFavorite: false };
    showAddForm.value = false;
  }
};

const startEdit = (preset) => {
  editingPresetName.value = preset.name;
  editingData.value = {
    name: preset.name,
    content: preset.content,
    position: preset.position,
    isFavorite: preset.isFavorite,
  };
};

const saveEdit = () => {
    const newName = editingData.value.name.trim();
    if (newName && editingData.value.content.trim()) {
        const success = emit('update-preset', editingPresetName.value, editingData.value);
        if (success !== false) {
             cancelEdit();
        }
    }
};

const cancelEdit = () => {
    editingPresetName.value = null;
    editingData.value = { name: '', content: '', position: 'before', isFavorite: false };
};

const toggleView = (name) => {
    if (viewingPresetName.value === name) {
        viewingPresetName.value = null;
    } else {
        viewingPresetName.value = name;
    }
};
</script>

<style scoped>
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}
.section-title {
  margin: 0;
  font-weight: 500;
  color: #aeb1b5;
  font-size: 0.9em;
}
.new-session-btn {
  background: #3a5b82;
  border: none;
  color: white;
  padding: 2px 6px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1.1em;
}
.add-preset-form {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  margin-bottom: 0.75rem;
  padding: 0.4rem;
  background-color: #333;
  border-radius: 4px;
}
.add-preset-form input, .add-preset-form textarea, .add-preset-form select {
  width: 100%;
  box-sizing: border-box;
  background-color: #2c313a;
  border: 1px solid #444;
  color: #eee;
  padding: 6px;
  border-radius: 4px;
  font-size: 0.9em;
}
.add-preset-form textarea {
  min-height: 60px;
  resize: vertical;
}
.form-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}
.form-row select {
  flex-grow: 1;
}
.form-row-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.form-row-actions label {
  font-size: 0.9em;
  color: #ccc;
  cursor: pointer;
}
.form-row-actions button {
  background-color: #4a71a3;
  color: white;
  border: none;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
}

.preset-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}
.preset-item {
  background-color: #333;
  border-radius: 4px;
  padding: 0.35rem 0.5rem;
  font-size: 0.9em;
}

.preset-display {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.preset-info {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  overflow: hidden;
}
.preset-name {
  font-weight: bold;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.preset-position {
  font-size: 0.8em;
  color: #999;
}
.preset-toggle {
  flex-shrink: 0;
}

.preset-actions {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.preset-actions button {
  background: none;
  border: none;
  color: #ccc;
  cursor: pointer;
  font-size: 1.0em;
  padding: 2px;
  border-radius: 4px;
  line-height: 1;
  transition: color 0.2s, background-color 0.2s;
}
.preset-actions button:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}
.delete-btn {
  color: #e57373;
}
.delete-btn:hover {
  color: #ff5252;
  background-color: rgba(229, 115, 115, 0.2);
}

.inline-edit-btn {
  background: none;
  border: none;
  color: #ccc;
  cursor: pointer;
  font-size: 1.0em;
  padding: 2px;
  border-radius: 4px;
  line-height: 1;
  transition: color 0.2s, background-color 0.2s;
  flex-shrink: 0;
}
.inline-edit-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.favorite-btn {
    background: none;
    border: none;
    cursor: pointer;
    font-size: 1.1em;
    padding: 0 4px;
    color: #555;
    transition: color 0.2s;
}
.favorite-btn.is-favorite {
  color: #facc15;
}
.favorite-btn:hover {
  color: #fde047;
}


.edit-form {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.edit-name-input {
    width: 100%;
    box-sizing: border-box;
    background-color: #2c313a;
    border: 1px solid #4a71a3;
    color: #eee;
    padding: 6px;
    border-radius: 4px;
    font-weight: bold;
}
.edit-textarea {
  width: 100%;
  box-sizing: border-box;
  background-color: #2c313a;
  border: 1px solid #444;
  color: #eee;
  padding: 6px;
  border-radius: 4px;
  min-height: 60px;
  resize: vertical;
}
.edit-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}
.edit-controls select {
  background-color: #2c313a;
  border: 1px solid #444;
  color: #eee;
  padding: 4px;
  border-radius: 4px;
}
.edit-actions {
  display: flex;
  gap: 0.5rem;
}
.edit-actions button {
  border: none;
  padding: 5px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.9em;
}
.save-btn {
  background-color: #4CAF50;
  color: white;
}
.cancel-btn {
  background-color: #757575;
  color: white;
}
.edit-favorite {
  display: flex;
  align-items: center;
  gap: 0.3rem;
}
.edit-favorite label {
  font-size: 0.9em;
  color: #ccc;
  cursor: pointer;
}

.preset-content-viewer {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background-color: #202124;
  border: 1px solid #444;
  border-radius: 4px;
}
.preset-content-viewer pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: 'Courier New', Courier, monospace;
  font-size: 0.85em;
  color: #d1d5db;
}
</style>
