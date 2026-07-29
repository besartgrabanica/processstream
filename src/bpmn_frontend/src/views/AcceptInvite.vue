<template>
  <div class="login-page">
    <v-card class="login-card" elevation="0">
      <div class="login-header">
        <p class="wordmark-text">
          <span class="wordmark-dark">Process</span><span class="wordmark-accent">Stream</span>
        </p>
      </div>

      <v-card-text class="pa-6">
        <div v-if="isLoadingInvite" class="state-container">
          <v-progress-circular indeterminate color="primary" size="32" />
        </div>

        <v-alert v-else-if="loadError" type="error" variant="tonal">
          {{ loadError }}
        </v-alert>

        <template v-else>
          <p class="invite-summary">
            You've been invited as <strong>{{ invite.role }}</strong> with
            <strong>{{ invite.email }}</strong>.
          </p>

          <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">
            {{ errorMessage }}
          </v-alert>

          <v-text-field
            v-model="name"
            label="Full name"
            variant="outlined"
            density="comfortable"
            class="mb-3"
            autofocus
          />
          <v-text-field
            v-model="password"
            label="Password"
            type="password"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />
          <v-text-field
            v-model="passwordConfirm"
            label="Confirm password"
            type="password"
            variant="outlined"
            density="comfortable"
            @keydown.enter="submit"
          />

          <v-btn
            color="primary"
            variant="elevated"
            block
            class="mt-4"
            :loading="isSubmitting"
            :disabled="!canSubmit"
            @click="submit"
          >
            Create account
          </v-btn>
        </template>
      </v-card-text>
    </v-card>
  </div>
</template>

<script>
import { bpmnAssistantUrl } from '../config';

export default {
  name: 'AcceptInvite',
  data() {
    return {
      invite: null,
      isLoadingInvite: true,
      loadError: '',
      name: '',
      password: '',
      passwordConfirm: '',
      isSubmitting: false,
      errorMessage: '',
    };
  },
  computed: {
    canSubmit() {
      return (
        this.name.trim() &&
        this.password.length >= 8 &&
        this.password === this.passwordConfirm
      );
    },
  },
  mounted() {
    this.fetchInvite();
  },
  methods: {
    async fetchInvite() {
      this.isLoadingInvite = true;
      try {
        const response = await fetch(
          `${bpmnAssistantUrl}/invitations/${this.$route.params.token}`
        );

        if (!response.ok) {
          const payload = await response.json().catch(() => null);
          throw new Error(payload?.detail || 'This invitation is invalid or has expired');
        }

        this.invite = await response.json();
      } catch (error) {
        this.loadError = error?.message || 'This invitation is invalid or has expired';
      } finally {
        this.isLoadingInvite = false;
      }
    },
    async submit() {
      if (!this.canSubmit) {
        return;
      }

      this.isSubmitting = true;
      this.errorMessage = '';

      try {
        const response = await fetch(
          `${bpmnAssistantUrl}/invitations/${this.$route.params.token}/accept`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              name: this.name.trim(),
              password: this.password,
              password_confirm: this.passwordConfirm,
            }),
          }
        );

        if (!response.ok) {
          const payload = await response.json().catch(() => null);
          throw new Error(payload?.detail || 'Failed to create your account');
        }

        this.$router.push({ path: '/login' });
      } catch (error) {
        this.errorMessage = error?.message || 'Failed to create your account';
      } finally {
        this.isSubmitting = false;
      }
    },
  },
};
</script>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100vh;
  background-color: var(--ps-background);
}

.login-card {
  width: min(440px, 90vw);
  background-color: var(--ps-card);
  border: 1px solid var(--ps-border);
  border-radius: var(--ps-radius);
  box-shadow: var(--ps-shadow-card);
}

.login-header {
  text-align: center;
  padding: 32px 0 8px;
}

.wordmark-text {
  font-family: 'Outfit', sans-serif;
  font-weight: 900;
  font-size: 1.6rem;
  letter-spacing: -0.01em;
  margin: 0;
}

.wordmark-dark {
  color: var(--ps-foreground);
}

.wordmark-accent {
  color: var(--ps-accent);
}

.invite-summary {
  margin: 0 0 16px;
  font-size: 0.9rem;
  color: var(--ps-muted);
}

.state-container {
  display: flex;
  justify-content: center;
  padding: 24px 0;
}
</style>
