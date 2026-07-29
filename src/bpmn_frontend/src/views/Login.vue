<template>
  <div class="login-page">
    <div class="background-layer">
      <img :src="loginBackground" alt="" class="background-image" />
      <div class="background-overlay" />
    </div>

    <div class="login-card">
      <div class="brand-block">
        <img :src="logo" alt="KiKxxl Communication" class="brand-logo" />
        <h1 class="wordmark-text">
          <span class="wordmark-dark">Process</span><span class="wordmark-accent">Stream</span>
        </h1>
        <div class="wordmark-underline" />
        <p class="tagline">Every process, mapped. Every diagram, ready.</p>
      </div>

      <form @submit.prevent="submit">
        <label class="field-label" for="login-identifier">Email or username</label>
        <input
          id="login-identifier"
          v-model="identifier"
          type="text"
          class="field-input"
          placeholder="you@company.com or username"
          autofocus
        />

        <label class="field-label" for="login-password">Password</label>
        <input
          id="login-password"
          v-model="password"
          type="password"
          class="field-input"
          placeholder="••••••••"
        />

        <p v-if="errorMessage" class="error-text">{{ errorMessage }}</p>

        <button
          type="submit"
          class="submit-button"
          :disabled="isLoading || !identifier.trim() || !password.trim()"
        >
          <i v-if="isLoading" class="mdi mdi-loading mdi-spin" />
          <span>Sign in</span>
        </button>
      </form>
    </div>
  </div>
</template>

<script>
import { login } from '../utils/auth';
import logo from '../assets/kikxxl-logo.png';
import loginBackground from '../assets/login-background.jpg';

export default {
  name: 'Login',
  data() {
    return {
      logo,
      loginBackground,
      identifier: '',
      password: '',
      isLoading: false,
      errorMessage: '',
    };
  },
  methods: {
    async submit() {
      if (!this.identifier.trim() || !this.password.trim()) {
        return;
      }

      this.isLoading = true;
      this.errorMessage = '';

      try {
        await login(this.identifier.trim(), this.password);
        const redirect = this.$route.query.redirect || '/';
        this.$router.push(redirect);
      } catch (error) {
        this.errorMessage = error?.message || 'Failed to log in';
      } finally {
        this.isLoading = false;
      }
    },
  },
};
</script>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  overflow: hidden;
}

.background-layer {
  position: absolute;
  inset: 0;
}

.background-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.background-overlay {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    to bottom,
    rgba(11, 18, 32, 0.8),
    rgba(11, 18, 32, 0.7) 50%,
    rgba(11, 18, 32, 0.85)
  );
}

.login-card {
  position: relative;
  width: 100%;
  max-width: 384px;
  background-color: #ffffff;
  border: 1px solid var(--ps-border);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
  padding: 32px;
}

.brand-block {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 24px;
}

.brand-logo {
  height: 80px;
  width: auto;
  margin-bottom: 12px;
}

.wordmark-text {
  font-family: 'Outfit', sans-serif;
  font-weight: 900;
  font-size: 1.6rem;
  letter-spacing: -0.01em;
  line-height: 1;
  margin: 0;
}

.wordmark-dark {
  color: var(--ps-foreground);
}

.wordmark-accent {
  color: var(--ps-accent);
}

.wordmark-underline {
  height: 3px;
  width: 40px;
  margin: 8px auto 0;
  border-radius: 99px;
  background: linear-gradient(to right, var(--ps-primary), var(--ps-primary-light));
}

.tagline {
  color: #4b5563;
  font-size: 0.85rem;
  font-weight: 500;
  margin: 12px 0 0;
  text-align: center;
  line-height: 1.3;
}

.field-label {
  display: block;
  font-size: 0.76rem;
  font-weight: 600;
  color: #374151;
  margin-bottom: 6px;
  font-family: 'Outfit', sans-serif;
}

.field-input {
  width: 100%;
  height: 36px;
  padding: 0 12px;
  margin-bottom: 16px;
  border-radius: 7px;
  border: 1px solid var(--ps-border);
  background-color: var(--ps-background);
  font-size: 0.87rem;
  color: var(--ps-foreground);
  font-family: 'Outfit', sans-serif;
  transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
}

.field-input::placeholder {
  color: #9ca3af;
}

.field-input:focus {
  outline: none;
  border-color: var(--ps-primary);
  background-color: #ffffff;
  box-shadow: 0 0 0 3px #dbeafe;
}

.error-text {
  font-size: 0.78rem;
  font-weight: 500;
  color: #dc2626;
  margin: -8px 0 12px;
}

.submit-button {
  width: 100%;
  height: 36px;
  border-radius: 7px;
  border: none;
  background-color: var(--ps-primary);
  color: #ffffff;
  font-size: 0.82rem;
  font-weight: 600;
  font-family: 'Outfit', sans-serif;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.submit-button:hover:not(:disabled) {
  background-color: #1e40af;
}

.submit-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
