<template>
  <aside class="sidebar">
    <div class="brand-block">
      <div class="logo-wrap">
        <img :src="logo" alt="KiKxxl Communication" class="brand-logo" />
      </div>
      <div class="wordmark-wrap">
        <p class="wordmark-text">
          <span class="wordmark-dark">Process</span><span class="wordmark-accent">Stream</span>
        </p>
        <div class="wordmark-underline" />
      </div>
    </div>

    <nav class="nav">
      <router-link
        v-for="item in visibleNavItems"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :class="{ 'nav-item-active': $route.path === item.to }"
      >
        <v-icon :icon="item.icon" size="18" class="nav-icon" />
        <span>{{ item.label }}</span>
      </router-link>
    </nav>

    <div v-if="authState.user" class="account-block">
      <div class="account-info">
        <div class="account-email">{{ authState.user.email }}</div>
        <div class="account-role">{{ authState.user.role }}</div>
      </div>
      <v-btn
        icon="mdi-logout"
        variant="text"
        size="small"
        color="grey-darken-1"
        @click="handleLogout"
      />
    </div>
  </aside>
</template>

<script>
import logo from '../assets/kikxxl-logo.png';
import { authState, hasMinRole, logout } from '../utils/auth';

export default {
  name: 'Sidebar',
  data() {
    return {
      logo,
      authState,
      navItems: [
        { label: 'Diagram Assistant', icon: 'mdi-chart-timeline-variant', to: '/', minRole: 'viewer' },
        { label: 'Saved Diagrams', icon: 'mdi-content-save-outline', to: '/saved', minRole: 'viewer' },
        { label: 'Users', icon: 'mdi-account-multiple-outline', to: '/users', minRole: 'admin' },
        { label: 'AI Model', icon: 'mdi-robot-outline', to: '/settings', minRole: 'superadmin' },
      ],
    };
  },
  computed: {
    visibleNavItems() {
      return this.navItems.filter((item) => hasMinRole(item.minRole));
    },
  },
  methods: {
    handleLogout() {
      logout();
      this.$router.push('/login');
    },
  },
};
</script>

<style scoped>
.sidebar {
  width: 256px;
  flex-shrink: 0;
  background-color: var(--ps-card);
  border-right: 1px solid var(--ps-border);
  display: flex;
  flex-direction: column;
}

.brand-block {
  border-bottom: 1px solid var(--ps-border);
}

.logo-wrap {
  padding: 16px 32px 0;
}

.brand-logo {
  width: 100%;
  height: auto;
  display: block;
}

.wordmark-wrap {
  text-align: center;
  padding: 14px 0;
}

.wordmark-text {
  font-family: 'Outfit', sans-serif;
  font-weight: 900;
  font-size: 1.35rem;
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
  width: 36px;
  margin: 8px auto 0;
  border-radius: 99px;
  background: linear-gradient(to right, var(--ps-primary), var(--ps-primary-light));
}

.nav {
  flex: 1;
  padding: 12px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 0.875rem;
  font-family: 'Outfit', sans-serif;
  text-decoration: none;
  color: inherit;
}

.nav-item-active {
  background-color: var(--ps-primary);
  color: #ffffff;
  font-weight: 500;
}

.nav-icon {
  flex-shrink: 0;
}

.account-block {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 12px 16px;
  border-top: 1px solid var(--ps-border);
}

.account-info {
  min-width: 0;
}

.account-email {
  font-family: 'Outfit', sans-serif;
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--ps-foreground);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.account-role {
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--ps-muted);
  margin-top: 2px;
}
</style>
