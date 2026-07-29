<template>
  <div class="app-layout">
    <Sidebar />
    <div class="panes">
      <div class="chat-container">
        <ChatInterface
          ref="chatInterface"
          @bpmn-xml-received="handleBpmnXml"
          @bpmn-json-received="setBpmnJson"
          @download="downloadBpmnFile"
          :isDownloadReady="!!bpmnXml"
          :process="process"
          :bpmn-xml="bpmnXml"
          :read-only="isReadOnly"
        />
      </div>
      <div class="diagram-pane">
        <div v-if="bpmnXml" class="diagram-toolbar">
          <v-tooltip text="Show graph only" location="bottom">
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="setViewMode('graph')"
                icon="mdi-sitemap"
                variant="text"
                size="default"
                :color="viewMode === 'graph' ? 'primary' : 'grey-darken-1'"
              />
            </template>
          </v-tooltip>
          <v-tooltip text="Show XML only" location="bottom">
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="setViewMode('xml')"
                icon="mdi-code-tags"
                variant="text"
                size="default"
                :color="viewMode === 'xml' ? 'primary' : 'grey-darken-1'"
              />
            </template>
          </v-tooltip>
          <v-tooltip text="Show graph and XML side by side" location="bottom">
            <template v-slot:activator="{ props }">
              <v-btn
                v-bind="props"
                @click="setViewMode('split')"
                icon="mdi-view-split-vertical"
                variant="text"
                size="default"
                :color="viewMode === 'split' ? 'primary' : 'grey-darken-1'"
              />
            </template>
          </v-tooltip>
        </div>
        <div class="diagram-body">
          <div
            id="canvas"
            class="canvas-container"
            :class="`mode-${viewMode}`"
            @dragover.prevent
            @drop="handleDrop"
          ></div>
          <div class="xml-container" :class="`mode-${viewMode}`">
            <pre class="xml-content">{{ bpmnXml }}</pre>
          </div>
        </div>
      </div>
    </div>
    <v-snackbar v-model="snackbar.show" :color="snackbar.color" :timeout="3000">
      {{ snackbar.text }}
    </v-snackbar>
  </div>
</template>

<script>
import BpmnModeler from 'bpmn-js/lib/Modeler';
import ChatInterface from '../components/ChatInterface.vue';
import Sidebar from '../components/Sidebar.vue';
import { bpmnAssistantUrl, bpmnLayoutServerUrl } from '../config';
import { getApiKeys } from '../utils/apiKeys';
import { getDiagram } from '../utils/diagrams';
import { authFetch } from '../utils/http';
import { hasMinRole } from '../utils/auth';
// import initialDiagram from "../assets/initialDiagram.js";
import 'bpmn-js/dist/assets/diagram-js.css';
import 'bpmn-js/dist/assets/bpmn-js.css';
import 'bpmn-js/dist/assets/bpmn-font/css/bpmn-embedded.css';

export default {
  name: 'App',
  components: {
    ChatInterface,
    Sidebar,
  },
  data() {
    return {
      bpmnXml: '',
      process: null, // Process in JSON format
      bpmnViewer: null,
      viewMode: 'graph', // 'graph' | 'xml' | 'split'
      snackbar: {
        show: false,
        text: '',
        color: 'success',
      },
    };
  },
  mounted() {
    this.bpmnViewer = new BpmnModeler({
      container: '#canvas',
    });

    if (this.$route.query.diagramId) {
      this.loadSavedDiagram(this.$route.query.diagramId);
    }

    // this.bpmnViewer
    //   .importXML(initialDiagram)
    //   .then((result) => {
    //     const { warnings } = result;
    //     console.log("BPMN diagram imported successfully", warnings);
    //     this.bpmnViewer.get("canvas").zoom("fit-viewport");
    //   })
    //   .catch((err) => {
    //     console.error("Failed to import BPMN diagram:", err);
    //   });
  },
  beforeUnmount() {
    if (this.bpmnViewer) {
      this.bpmnViewer.destroy();
    }
  },
  computed: {
    isReadOnly() {
      return !hasMinRole('editor');
    },
  },
  watch: {
    '$route.query.diagramId'(newId) {
      if (newId) {
        this.loadSavedDiagram(newId);
      }
    },
  },
  methods: {
    showSnackbar(text, color = 'success') {
      this.snackbar.text = text;
      this.snackbar.color = color;
      this.snackbar.show = true;
    },
    async handleDrop(event) {
      event.preventDefault(); // Prevent the browser from default file handling
      if (this.isReadOnly) {
        return;
      }
      if (event.dataTransfer.items) {
        for (let i = 0; i < event.dataTransfer.items.length; i++) {
          if (event.dataTransfer.items[i].kind === 'file') {
            const file = event.dataTransfer.items[i].getAsFile();

            if (file.name.endsWith('.bpmn')) {
              const reader = new FileReader();
              reader.onload = async (e) => {
                const xmlContent = e.target.result;
                try {
                  await this.bpmnViewer.importXML(xmlContent);
                  this.bpmnViewer.get('canvas').zoom('fit-viewport');
                  console.log('BPMN diagram loaded successfully');
                  this.bpmnXml = xmlContent;
                  await this.createBpmnJson();
                } catch (err) {
                  console.error('Failed to import BPMN diagram:', err);
                }
              };
              reader.readAsText(file);
            }
          }
        }
      }
    },
    async createBpmnJson() {
      try {
        const apiKeys = getApiKeys();
        const response = await authFetch(`${bpmnAssistantUrl}/bpmn_to_json`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ bpmn_xml: this.bpmnXml, api_keys: apiKeys }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! Status: ${response.status}`);
        }

        this.process = await response.json();
        console.log('BPMN JSON created successfully:', this.process);
        this.showSnackbar('BPMN successfully uploaded', 'success');
      } catch (error) {
        console.error('Error creating BPMN JSON:', error);
        this.showSnackbar(
          'There was a problem while loading the BPMN file',
          'error'
        );
      }
    },
    async handleBpmnXml(bpmnXmlValue) {
      if (bpmnXmlValue === '') {
        if (this.bpmnViewer) {
          this.bpmnViewer.destroy();
        }

        this.bpmnViewer = new BpmnModeler({
          container: '#canvas',
        });
        this.viewMode = 'graph';
        return;
      }

      try {
        // Auto-layout of the BPMN diagram
        const layoutedXml = await this.processDiagram(bpmnXmlValue);
        if (!layoutedXml) {
          throw new Error('Failed to layout the BPMN diagram');
        }
        this.bpmnXml = layoutedXml;
        if (this.bpmnViewer) {
          this.bpmnViewer
            .importXML(layoutedXml)
            .then((result) => {
              const { warnings } = result;
              console.log('BPMN diagram imported successfully', warnings);
              this.bpmnViewer.get('canvas').zoom('fit-viewport');
            })
            .catch((err) => {
              console.error('Failed to import BPMN diagram:', err);
            });
        }
      } catch (error) {
        console.error('Error handling BPMN XML:', error);
      }
    },
    async processDiagram(bpmnDiagram) {
      try {
        const response = await fetch(`${bpmnLayoutServerUrl}/process-bpmn`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ bpmnXml: bpmnDiagram }),
        });

        if (!response.ok) {
          throw new Error('Network response was not ok');
        }

        const { layoutedXml } = await response.json();

        console.log(layoutedXml);

        return layoutedXml;
      } catch (error) {
        console.error('Failed to process the diagram:', error);
      }
    },
    async downloadBpmnFile() {
      const { xml } = await this.bpmnViewer.saveXML();
      const blob = new Blob([xml], { type: 'text/xml' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'diagram.bpmn';
      a.click();
    },
    setBpmnJson(value) {
      this.process = value;
    },
    setViewMode(mode) {
      this.viewMode = mode;
      if (mode !== 'xml' && this.bpmnViewer) {
        this.$nextTick(() => {
          this.bpmnViewer.get('canvas').zoom('fit-viewport');
        });
      }
    },
    async loadSavedDiagram(id) {
      try {
        const record = await getDiagram(id);
        this.process = record.bpmn_json;
        this.viewMode = 'graph';
        await this.importSavedXml(record.bpmn_xml);
        if (this.$refs.chatInterface) {
          this.$refs.chatInterface.loadMessages(record.message_history);
        }
      } catch (error) {
        console.error('Failed to load saved diagram:', error);
        this.showSnackbar('Failed to load the saved diagram', 'error');
      }
    },
    async importSavedXml(xml) {
      // Bypasses the layout server on purpose: a saved diagram's XML was
      // already laid out at save time, so re-running layout here would only
      // add latency and risk repositioning elements the user didn't touch.
      this.bpmnXml = xml;
      if (this.bpmnViewer) {
        try {
          const result = await this.bpmnViewer.importXML(xml);
          console.log('Saved BPMN diagram imported successfully', result.warnings);
          this.bpmnViewer.get('canvas').zoom('fit-viewport');
        } catch (err) {
          console.error('Failed to import saved BPMN diagram:', err);
          throw err;
        }
      }
    },
  },
};
</script>

<style>
.app-layout {
  display: flex;
  flex-direction: row;
  height: 100vh;
  background-color: var(--ps-background);
  overflow: hidden;
}

.panes {
  flex: 1;
  display: flex;
  flex-direction: row;
  min-width: 0;
  min-height: 0;
}

#canvas {
  margin: 12px;
  border-radius: var(--ps-radius);
  background-color: var(--ps-card);
}

.chat-container {
  flex: 3;
  min-height: 0;
}

.diagram-pane {
  flex: 4;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.diagram-toolbar {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px 0;
  flex-shrink: 0;
}

.diagram-body {
  flex: 1;
  display: flex;
  flex-direction: row;
  min-width: 0;
  min-height: 0;
}

.canvas-container {
  min-height: 0;
  border: 1px solid var(--ps-border);
  box-shadow: var(--ps-shadow-card);
}

.canvas-container.mode-graph {
  flex: 1 1 100%;
}

.canvas-container.mode-split {
  flex: 1 1 50%;
}

.canvas-container.mode-xml {
  flex: 0 0 0%;
  width: 0;
  margin: 0;
  border-width: 0;
  overflow: hidden;
}

.xml-container {
  min-height: 0;
  min-width: 0;
  margin: 12px 12px 12px 0;
  border-radius: var(--ps-radius);
  background-color: var(--ps-card);
  border: 1px solid var(--ps-border);
  box-shadow: var(--ps-shadow-card);
  overflow: auto;
}

.xml-container.mode-graph {
  flex: 0 0 0%;
  width: 0;
  margin: 0;
  border-width: 0;
  overflow: hidden;
}

.xml-container.mode-split {
  flex: 1 1 50%;
}

.xml-container.mode-xml {
  flex: 1 1 100%;
  margin-left: 12px;
}

.xml-content {
  margin: 0;
  padding: 16px;
  font-family: 'Fira Code', 'Courier New', monospace;
  font-size: 0.8rem;
  color: var(--ps-foreground);
  white-space: pre-wrap;
  word-break: break-word;
}

@media (min-width: 1800px) {
  .chat-container {
    flex: 2;
  }
  .diagram-pane {
    flex: 5;
  }
}
</style>
