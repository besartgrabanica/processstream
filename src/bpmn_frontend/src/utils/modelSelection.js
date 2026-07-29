/**
 * Shared model-selection state.
 *
 * The model picker lives in the Sidebar, but the selected model is consumed
 * by ChatInterface, and Sidebar/ChatInterface are siblings (not parent/child)
 * under HomeView. A module-level reactive singleton lets both read/write the
 * same state without prop-drilling through an unrelated ancestor, and it
 * persists across route navigation since ES modules are cached singletons.
 */

import { reactive } from 'vue';

export const modelSelectionState = reactive({
  selectedModel: '',
  hasImages: false,
  hasAvailableProviders: true,
  refreshToken: 0,
});

export function setSelectedModel(model) {
  modelSelectionState.selectedModel = model;
}

export function setHasImages(value) {
  modelSelectionState.hasImages = value;
}

export function setHasAvailableProviders(value) {
  modelSelectionState.hasAvailableProviders = value;
}

export function refreshAvailableProviders() {
  modelSelectionState.refreshToken += 1;
}
