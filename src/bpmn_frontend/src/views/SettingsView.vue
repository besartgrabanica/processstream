<template>
  <div class="app-layout">
    <Sidebar />
    <div class="settings-content">
      <div class="content-header">
        <h1 class="content-title">AI Model</h1>
      </div>

      <div v-if="hasMinRole('superadmin')" class="settings-card">
        <div class="settings-label">Model used by the Diagram Assistant</div>
        <ModelPicker />
        <p class="settings-hint">
          Applies to diagram creation, editing, and chat responses. Only
          OpenAI models support image uploads (flowcharts, sketches).
        </p>
      </div>
      <v-alert v-else type="error" variant="tonal" class="settings-card">
        Access restricted to superadmins.
      </v-alert>
    </div>
  </div>
</template>

<script>
import Sidebar from '../components/Sidebar.vue';
import ModelPicker from '../components/ModelPicker.vue';
import { hasMinRole } from '../utils/auth';

export default {
  name: 'SettingsView',
  components: {
    Sidebar,
    ModelPicker,
  },
  methods: {
    hasMinRole,
  },
};
</script>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: row;
  height: 100vh;
  background-color: var(--ps-background);
  overflow: hidden;
}

.settings-content {
  flex: 1;
  min-width: 0;
  padding: 32px;
  overflow-y: auto;
}

.content-header {
  margin-bottom: 24px;
}

.content-title {
  font-family: 'Outfit', sans-serif;
  font-weight: 700;
  font-size: 1.5rem;
  color: var(--ps-foreground);
  margin: 0;
}

.settings-card {
  max-width: 420px;
  background-color: var(--ps-card);
  border: 1px solid var(--ps-border);
  border-radius: var(--ps-radius);
  box-shadow: var(--ps-shadow-card);
  padding: 20px;
}

.settings-label {
  font-family: 'Outfit', sans-serif;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ps-muted);
  margin-bottom: 10px;
}

.settings-hint {
  margin: 12px 0 0;
  font-size: 0.8rem;
  color: var(--ps-muted);
}
</style>
