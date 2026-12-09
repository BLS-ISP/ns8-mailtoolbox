//
// Copyright (C) 2026 BLS-ISP
// SPDX-License-Identifier: GPL-3.0-or-later
//
import Vue from "vue";
import App from "./App.vue";
import router from "./router";
import store from "./store";

import CarbonComponentsVue from "@carbon/vue";
Vue.use(CarbonComponentsVue);

import axios from "axios";
axios.defaults.timeout = 10000;
import VueAxios from "vue-axios";
Vue.use(VueAxios, axios);

import ns8Lib, { Filters } from "@nethserver/ns8-ui-lib";
Vue.use(ns8Lib);

import VueDateFns from "vue-date-fns";
Vue.use(VueDateFns);

import LottieAnimation from "lottie-web-vue";
Vue.use(LottieAnimation);

import vueDebounce from "vue-debounce";
Vue.use(vueDebounce);

for (const f in Filters) {
  Vue.filter(f, Filters[f]);
}

Vue.config.productionTip = false;

import VueI18n from "vue-i18n";
import { bundledMessages, loadLanguage } from "./i18n";

export const COCKPIT_LANG_STORAGE_KEY = "ns8_mail_toolbox_cockpit_lang";

function getInitialLocale() {
  try {
    const saved = window.localStorage.getItem(COCKPIT_LANG_STORAGE_KEY);
    if (saved && /^[a-z]{2}$/.test(saved)) {
      return saved;
    }
  } catch (e) {
    // localStorage may be unavailable in restricted contexts
  }
  return "en";
}

loadI18n();

async function loadI18n() {
  Vue.use(VueI18n);

  const messages = {
    en: bundledMessages.en,
    de: bundledMessages.de,
  };

  let activeLocale = getInitialLocale();
  if (!messages[activeLocale]) {
    const loaded = await loadLanguage(activeLocale);
    activeLocale = (loaded && loaded.locale) || "en";
    if (loaded && loaded.default && !messages[activeLocale]) {
      messages[activeLocale] = loaded.default;
    }
  }

  const i18n = new VueI18n({
    locale: activeLocale,
    fallbackLocale: "en",
    silentFallbackWarn: true,
    messages,
  });

  new Vue({
    router,
    store,
    i18n,
    render: (h) => h(App),
  }).$mount("#ns8-app");
}
