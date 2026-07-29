import "./assets/main.css";
import "@mdi/font/css/materialdesignicons.css";

import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";
import { setUnauthorizedHandler } from "./utils/http";

// Vuetify
import "vuetify/styles";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import * as directives from "vuetify/directives";

const vuetify = createVuetify({
  icons: {
    defaultSet: "mdi",
  },
  components,
  directives,
  theme: {
    defaultTheme: "light",
    themes: {
      light: {
        colors: {
          primary: "#1d4ed8",
          secondary: "#1396d4",
          background: "#f0f4ff",
          surface: "#ffffff",
        },
      },
    },
  },
  defaults: {
    global: {
      style: "font-family: 'Outfit', sans-serif;",
    },
  },
});

const app = createApp(App);

app.use(router);
app.use(vuetify);

setUnauthorizedHandler(() => router.push("/login"));

app.mount("#app");
