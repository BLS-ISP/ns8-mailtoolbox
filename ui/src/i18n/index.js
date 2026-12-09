//
// Copyright (C) 2026 BLS-ISP
// SPDX-License-Identifier: GPL-3.0-or-later
//
import axios from "axios";
import enMessages from "../../public/i18n/en/translation.json";
import deMessages from "../../public/i18n/de/translation.json";

export const bundledMessages = {
  en: enMessages,
  de: deMessages,
};

export async function loadLanguage(lang) {
  const normalized = String(lang || "en")
    .substring(0, 2)
    .toLowerCase();
  if (!/^[a-z]{2}$/.test(normalized)) {
    return { locale: "en", default: enMessages };
  }
  if (bundledMessages[normalized]) {
    return { locale: normalized, default: bundledMessages[normalized] };
  }
  try {
    const messages = await import(
      /* webpackChunkName: "lang-[request]" */ `../../public/i18n/${normalized}/translation.json`
    );
    const resolved = messages && messages.default ? messages.default : messages;
    return { locale: normalized, default: resolved };
  } catch (importError) {
    try {
      const response = await axios.get(`./i18n/${normalized}/translation.json`);
      if (response && response.data && typeof response.data === "object") {
        return { locale: normalized, default: response.data };
      }
    } catch (httpError) {
      // ignore missing runtime catalog and fall back to English
    }
    console.warn(
      `Cannot import ${normalized} language messages, falling back to English.`,
      importError
    );
    return { locale: "en", default: enMessages };
  }
}
