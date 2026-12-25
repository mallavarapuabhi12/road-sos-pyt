import { createContext, useContext, useState } from 'react';
import { TRANSLATIONS } from '../lib/i18n';

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(() => localStorage.getItem('roadsos_lang') || 'en');

  const setLang = (next) => {
    const valid = ['en', 'te', 'ta'].includes(next) ? next : 'en';
    setLangState(valid);
    localStorage.setItem('roadsos_lang', valid);
  };

  const t = (key) => {
    const table = TRANSLATIONS[lang] || TRANSLATIONS.en;
    return table[key] ?? TRANSLATIONS.en[key] ?? key;
  };

  return (
    <I18nContext.Provider value={{ lang, setLang, t }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  return useContext(I18nContext);
}
