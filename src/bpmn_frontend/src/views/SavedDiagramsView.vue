<template>
  <div class="app-layout">
    <Sidebar />
    <div class="saved-diagrams-content">
      <div class="content-header">
        <h1 class="content-title">Saved Diagrams</h1>
      </div>

      <div v-if="isLoading" class="state-container">
        <v-progress-circular indeterminate color="primary" size="40" />
      </div>

      <div v-else-if="diagrams.length === 0" class="state-container">
        <v-icon icon="mdi-folder-open-outline" size="48" color="grey" />
        <p class="empty-text">
          No saved diagrams yet — save one from the Diagram Assistant.
        </p>
      </div>

      <div v-else class="diagram-list">
        <div v-for="diagram in diagrams" :key="diagram.id" class="diagram-card">
          <div class="diagram-info">
            <div class="diagram-name">{{ diagram.name }}</div>
            <div class="diagram-date">{{ formatDate(diagram.created_at) }}</div>
          </div>
          <div class="diagram-actions">
            <v-tooltip text="Open" location="bottom">
              <template v-slot:activator="{ props }">
                <v-btn
                  v-bind="props"
                  @click="openDiagram(diagram.id)"
                  icon="mdi-open-in-new"
                  variant="text"
                  size="small"
                  color="primary"
                />
              </template>
            </v-tooltip>
            <v-tooltip text="Download" location="bottom">
              <template v-slot:activator="{ props }">
                <v-btn
                  v-bind="props"
                  @click="downloadDiagram(diagram)"
                  :loading="downloadingId === diagram.id"
                  icon="mdi-download"
                  variant="text"
                  size="small"
                  color="primary"
                />
              </template>
            </v-tooltip>
            <v-tooltip v-if="hasMinRole('editor')" text="Delete" location="bottom">
              <template v-slot:activator="{ props }">
                <v-btn
                  v-bind="props"
                  @click="confirmDelete(diagram)"
                  icon="mdi-delete"
                  variant="text"
                  size="small"
                  color="error"
                />
              </template>
            </v-tooltip>
          </div>
        </div>
      </div>
    </div>

    <v-dialog v-model="showDeleteDialog" max-width="400">
      <v-card>
        <v-card-title class="text-h6 pa-4">Delete diagram</v-card-title>
        <v-card-text class="pa-4">
          Are you sure you want to delete "{{ deleteTarget?.name }}"? This cannot
          be undone.
        </v-card-text>
        <v-card-actions class="pa-4">
          <v-spacer />
          <v-btn variant="text" @click="showDeleteDialog = false">Cancel</v-btn>
          <v-btn
            color="error"
            variant="elevated"
            :loading="isDeleting"
            @click="performDelete"
          >
            Delete
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-snackbar v-model="snackbar.show" :color="snackbar.color" :timeout="3000">
      {{ snackbar.text }}
    </v-snackbar>
  </div>
</template>

<script>
import Sidebar from '../components/Sidebar.vue';
import { listDiagrams, getDiagram, deleteDiagram } from '../utils/diagrams';
import { hasMinRole } from '../utils/auth';

export default {
  name: 'SavedDiagramsView',
  components: {
    Sidebar,
  },
  data() {
    return {
      diagrams: [],
      isLoading: true,
      downloadingId: null,
      deleteTarget: null,
      showDeleteDialog: false,
      isDeleting: false,
      snackbar: {
        show: false,
        text: '',
        color: 'success',
      },
    };
  },
  mounted() {
    this.fetchDiagrams();
  },
  methods: {
    hasMinRole,
    showSnackbar(text, color = 'success') {
      this.snackbar.text = text;
      this.snackbar.color = color;
      this.snackbar.show = true;
    },
    async fetchDiagrams() {
      this.isLoading = true;
      try {
        this.diagrams = await listDiagrams();
      } catch (error) {
        console.error('Failed to load saved diagrams:', error);
        this.showSnackbar('Failed to load saved diagrams', 'error');
      } finally {
        this.isLoading = false;
      }
    },
    formatDate(isoString) {
      return new Date(isoString).toLocaleString();
    },
    openDiagram(id) {
      this.$router.push({ path: '/', query: { diagramId: id } });
    },
    async downloadDiagram(diagram) {
      this.downloadingId = diagram.id;
      try {
        const record = await getDiagram(diagram.id);
        const blob = new Blob([record.bpmn_xml], { type: 'text/xml' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${diagram.name || 'diagram'}.bpmn`;
        a.click();
        window.URL.revokeObjectURL(url);
      } catch (error) {
        console.error('Failed to download diagram:', error);
        this.showSnackbar('Failed to download the diagram', 'error');
      } finally {
        this.downloadingId = null;
      }
    },
    confirmDelete(diagram) {
      this.deleteTarget = diagram;
      this.showDeleteDialog = true;
    },
    async performDelete() {
      this.isDeleting = true;
      try {
        await deleteDiagram(this.deleteTarget.id);
        this.diagrams = this.diagrams.filter(
          (d) => d.id !== this.deleteTarget.id
        );
        this.showSnackbar('Diagram deleted');
      } catch (error) {
        console.error('Failed to delete diagram:', error);
        this.showSnackbar('Failed to delete the diagram', 'error');
      } finally {
        this.isDeleting = false;
        this.showDeleteDialog = false;
        this.deleteTarget = null;
      }
    },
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

.saved-diagrams-content {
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

.state-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 64px 0;
}

.empty-text {
  color: var(--ps-muted);
  font-size: 0.95rem;
}

.diagram-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 720px;
}

.diagram-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background-color: var(--ps-card);
  border: 1px solid var(--ps-border);
  border-radius: var(--ps-radius);
  box-shadow: var(--ps-shadow-card);
  padding: 12px 16px;
}

.diagram-info {
  min-width: 0;
}

.diagram-name {
  font-family: 'Outfit', sans-serif;
  font-weight: 600;
  font-size: 1rem;
  color: var(--ps-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.diagram-date {
  font-size: 0.8rem;
  color: var(--ps-muted);
  margin-top: 2px;
}

.diagram-actions {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}
</style>
