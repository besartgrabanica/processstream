<template>
  <div>
    <v-select
      class="model-picker"
      placeholder="Select model"
      density="compact"
      :items="availableModels"
      :modelValue="modelSelectionState.selectedModel"
      @update:modelValue="onModelChange"
      :disabled="!hasMinRole('superadmin') || isSaving"
      hide-details
      :list-props="{ density: 'compact' }"
      no-data-text="Please provide API keys"
      variant="outlined"
    ></v-select>
  </div>
</template>

<script>
import { bpmnAssistantUrl, isHostedVersion } from '../config';
import { getApiKeys } from '../utils/apiKeys';
import { authFetch } from '../utils/http';
import { hasMinRole } from '../utils/auth';
import { getActiveModel, setActiveModel } from '../utils/aiSettings';
import {
  modelSelectionState,
  setSelectedModel,
  setHasAvailableProviders,
} from '../utils/modelSelection';

const Models = Object.freeze({
  GPT_5_6_SOL: 'gpt-5.6-sol',
  GPT_5_6_LUNA: 'gpt-5.6-luna',
  OPUS_4_8: 'claude-opus-4-8',
  SONNET_5: 'claude-sonnet-5',
});

const Providers = Object.freeze({
  OPENAI: 'openai',
  ANTHROPIC: 'anthropic',
});

export default {
  name: 'ModelPicker',
  data() {
    return {
      modelSelectionState,
      isSaving: false,
      models: [
        {
          value: Models.GPT_5_6_SOL,
          title: 'GPT-5.6 Sol',
          provider: Providers.OPENAI,
        },
        {
          value: Models.GPT_5_6_LUNA,
          title: 'GPT-5.6 Luna',
          provider: Providers.OPENAI,
        },
        {
          value: Models.OPUS_4_8,
          title: 'Claude Opus 4.8',
          provider: Providers.ANTHROPIC,
        },
        {
          value: Models.SONNET_5,
          title: 'Claude Sonnet 5',
          provider: Providers.ANTHROPIC,
        },
      ],
      availableProviders: [],
    };
  },
  computed: {
    availableModels() {
      return this.models.filter((model) =>
        this.availableProviders.includes(model.provider)
      );
    },
  },
  watch: {
    'modelSelectionState.refreshToken'() {
      this.fetchAvailableProviders();
    },
  },
  methods: {
    hasMinRole,
    async onModelChange(model) {
      this.isSaving = true;
      try {
        await setActiveModel(model);
        setSelectedModel(model);
      } catch (error) {
        console.error('Failed to update the active model:', error);
      } finally {
        this.isSaving = false;
      }
    },
    async fetchActiveModel() {
      try {
        const model = await getActiveModel();
        if (model) {
          setSelectedModel(model);
        }
      } catch (error) {
        console.error('Failed to load the active model:', error);
      }
    },
    async fetchAvailableProviders() {
      try {
        const apiKeys = getApiKeys();

        if (isHostedVersion) {
          // Production mode: determine providers from user-entered keys only
          this.availableProviders = [];
          if (apiKeys.openai_api_key) {
            this.availableProviders.push(Providers.OPENAI);
          }
          if (apiKeys.anthropic_api_key) {
            this.availableProviders.push(Providers.ANTHROPIC);
          }
        } else {
          // Local mode: check backend (which uses .env file)
          const response = await authFetch(
            `${bpmnAssistantUrl}/available_providers`,
            {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ api_keys: apiKeys }),
            }
          );

          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
          }

          const data = await response.json();

          this.availableProviders = Object.keys(data).filter(
            (provider) => data[provider]
          );
        }

        setHasAvailableProviders(this.availableProviders.length > 0);
      } catch (error) {
        console.error('Error fetching available providers', error);
      }
    },
  },
  mounted() {
    this.fetchActiveModel();
    if (hasMinRole('superadmin')) {
      this.fetchAvailableProviders();
    }
  },
};
</script>

<style scoped>
.model-picker {
  width: 100%;
}
</style>
