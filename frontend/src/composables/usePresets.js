// src/composables/usePresets.js
import { ref, computed } from 'vue';
import * as api from '../services/api';

const PRESETS_SEEDED_KEY_PREFIX = 'gemini-presets-seeded-v1-'; // A flag to check if we've done the first run for a project

// New: Define a color palette for presets
const PRESET_COLORS = [
  '#8e579e', // Purple
  '#38703a', // Green
  '#a16207', // Yellow/Orange
  '#3a5b82', // Blue
  '#b73a3a', // Red
  '#0d9488', // Teal
  '#6d28d9', // Violet
  '#be185d', // Pink
];

// Hardcoded default presets, now with colors
const DEFAULT_PRESETS = [
  {
    name: "Analyze",
    tooltip: "Initial Project Analysis",
    content: "Initial Project Analysis:\nHere are the files for the project I'm working on. Please perform two tasks:\n\nProvide a brief, one-sentence summary for each file.\nCreate a high-level dependency graph or list explaining how these files relate to each other.\nThis analysis will serve as your long-term memory for our conversation. In my next prompts, I will only provide the files directly relevant to my request. Acknowledge when you are done by saying \"Analysis complete.\"",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[0],
  },
  {
    name: "Full Code",
    tooltip: "Provide Full Code",
    content: "Provide the complete and full code for the file. Do not use placeholders, comments like \"// ... existing code ...\", or diff formats. The output should be the entire file content, ready to be copied and pasted.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[1],
  },
  {
    name: "Review",
    tooltip: "Code Reviewer",
    content: "Act as an expert code reviewer. Analyze the provided code for bugs, style inconsistencies, performance issues, and security vulnerabilities. Provide a detailed summary of your findings with specific code examples and suggestions for improvement.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[2],
  },
  {
    name: "Refactor",
    tooltip: "Refactor Pro",
    content: "Given the following code, refactor it to improve readability, maintainability, and performance. Explain the key changes you made and the reasoning behind them.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[3],
  },
  {
    name: "Docs",
    tooltip: "Doc Writer",
    content: "Generate clear and concise documentation for the provided code. Include a summary of its purpose, explanations for each function or class, and details about its parameters and return values. Format the output in Markdown.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[4],
  },
  {
    name: "Tests",
    tooltip: "Test Case",
    content: "Generate a comprehensive set of unit tests for the following code. Use a popular testing framework relevant to the code's language (e.g., Jest for JS/TS, pytest for Python). Cover edge cases, happy paths, and error conditions.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[5],
  },
  {
    name: "Explain",
    tooltip: "Explain This Code",
    content: "Provide a detailed, line-by-line explanation of the following code. Describe what each part does and how they work together. Explain the overall logic and any complex algorithms or patterns used.",
    position: "before",
    isFavorite: false,
    color: PRESET_COLORS[6],
  },
  {
    name: "Format",
    tooltip: "Format Code",
    content: "Please format the following code according to standard conventions for its language. Ensure proper indentation, spacing, and line breaks. Do not alter the logic.",
    position: "after",
    isFavorite: false,
    color: PRESET_COLORS[7],
  }
];

export function usePresets() {
  const presets = ref([]);
  const activePresetNames = ref([]);

  const activePresets = computed(() => {
    return presets.value.filter(p => activePresetNames.value.includes(p.name));
  });

  const favoritePresets = computed(() => {
    return presets.value.filter(p => p.isFavorite);
  });

  const loadPresetsFromDisk = async (diskPresets, activeNames, projectRoot) => {
    // Global presets are now stored in centralized storage
    try {
        const globalPresets = await api.getGlobalPresets();
        let loadedPresets = [];
        if (!globalPresets || globalPresets.length === 0) {
            // If no global presets, use defaults
            loadedPresets = [...DEFAULT_PRESETS];
            await api.saveGlobalPresets(loadedPresets);
        } else {
            loadedPresets = globalPresets;
            // Remove "Diff Mode" preset if it exists
            const diffModeIndex = loadedPresets.findIndex(p => p.name === "Diff Mode");
            if (diffModeIndex !== -1) {
                loadedPresets.splice(diffModeIndex, 1);
                await api.saveGlobalPresets(loadedPresets);
                console.log("Removed Diff Mode preset");
            }
        }

        presets.value = loadedPresets.map((p, index) => ({
          ...p,
          isFavorite: p.isFavorite === true,
          color: p.color || PRESET_COLORS[index % PRESET_COLORS.length],
        }));
    } catch (error) {
        console.error("Could not load global presets from centralized storage, using defaults:", error.message);
        // Use defaults if loading fails
        presets.value = [...DEFAULT_PRESETS].map((p, index) => ({
          ...p,
          isFavorite: p.isFavorite === true,
          color: p.color || PRESET_COLORS[index % PRESET_COLORS.length],
        }));
    }

    activePresetNames.value = activeNames || [];
};

  const addPreset = async (preset) => {
    if (presets.value.some(p => p.name.trim().toLowerCase() === preset.name.trim().toLowerCase())) {
        alert(`A preset with the name "${preset.name}" already exists.`);
        return;
    }
    const newPreset = {
      ...preset,
      isFavorite: preset.isFavorite === true,
      color: PRESET_COLORS[presets.value.length % PRESET_COLORS.length]
    };
    presets.value.push(newPreset);

    // Save to centralized storage
    try {
      await api.saveGlobalPresets(presets.value);
    } catch (error) {
      console.error("Could not save presets to centralized storage:", error);
    }
  };

  const updatePreset = async (originalName, newData) => {
    const newName = newData.name.trim();
    if (originalName !== newName && presets.value.some(p => p.name.toLowerCase() === newName.toLowerCase())) {
      alert(`A preset with the name "${newName}" already exists.`);
      return false;
    }

    const presetToUpdate = presets.value.find(p => p.name === originalName);

    if (presetToUpdate) {
      Object.assign(presetToUpdate, { ...newData, name: newName, color: presetToUpdate.color });

      if (originalName !== newName) {
        const activeIndex = activePresetNames.value.indexOf(originalName);
        if (activeIndex > -1) {
          activePresetNames.value.splice(activeIndex, 1, newName);
        }
      }

      // Save to centralized storage
      try {
        await api.saveGlobalPresets(presets.value);
      } catch (error) {
        console.error("Could not save presets to centralized storage:", error);
      }

      return true;
    }
    return false;
  };

  const deletePreset = async (presetName) => {
    presets.value = presets.value.filter(p => p.name !== presetName);
    activePresetNames.value = activePresetNames.value.filter(n => n !== presetName);

    // Save to centralized storage
    try {
      await api.saveGlobalPresets(presets.value);
    } catch (error) {
      console.error("Could not save presets to centralized storage:", error);
    }
  };

  const togglePresetActive = (presetName) => {
    const index = activePresetNames.value.indexOf(presetName);
    if (index > -1) {
      activePresetNames.value.splice(index, 1);
    } else {
      activePresetNames.value.push(presetName);
    }
  };

  const togglePresetFavorite = async (presetName) => {
    const preset = presets.value.find(p => p.name === presetName);
    if (preset) {
      preset.isFavorite = !preset.isFavorite;

      // Save to centralized storage
      try {
        await api.saveGlobalPresets(presets.value);
      } catch (error) {
        console.error("Could not save presets to centralized storage:", error);
      }
    }
  };

  return {
    presets,
    activePresetNames,
    activePresets,
    favoritePresets,
    loadPresetsFromDisk,
    addPreset,
    updatePreset,
    deletePreset,
    togglePresetActive,
    togglePresetFavorite,
  };
}
