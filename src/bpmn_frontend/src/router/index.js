import { createRouter, createWebHistory } from "vue-router";
import HomeView from "../views/HomeView.vue";
import SavedDiagramsView from "../views/SavedDiagramsView.vue";
import SettingsView from "../views/SettingsView.vue";
import UsersView from "../views/UsersView.vue";
import Login from "../views/Login.vue";
import AcceptInvite from "../views/AcceptInvite.vue";
import { authState, ensureAuthInitialized, hasMinRole } from "../utils/auth";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/",
      name: "home",
      component: HomeView,
    },
    {
      path: "/saved",
      name: "saved-diagrams",
      component: SavedDiagramsView,
    },
    {
      path: "/settings",
      name: "settings",
      component: SettingsView,
      meta: { minRole: "superadmin" },
    },
    {
      path: "/users",
      name: "users",
      component: UsersView,
      meta: { minRole: "admin" },
    },
    {
      path: "/login",
      name: "login",
      component: Login,
      meta: { public: true },
    },
    {
      path: "/invite/:token",
      name: "accept-invite",
      component: AcceptInvite,
      meta: { public: true },
    },
  ],
});

router.beforeEach(async (to) => {
  await ensureAuthInitialized();

  if (!to.meta.public && !authState.user) {
    return { path: "/login", query: { redirect: to.fullPath } };
  }

  if (to.meta.minRole && !hasMinRole(to.meta.minRole)) {
    return { path: "/" };
  }

  return true;
});

export default router;
