import React, { createContext, useContext, useEffect, useState } from "react";

export type AppLanguage = "en" | "ur";

interface LanguageContextValue {
  uiLang: AppLanguage;
  aiLang: AppLanguage;
  isRtl: boolean;
  setUiLang: (lang: AppLanguage) => void;
  setAiLang: (lang: AppLanguage) => void;
}

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [uiLang, setUiLangState] = useState<AppLanguage>(() => {
    const saved = localStorage.getItem("asa_ui_lang");
    return saved === "ur" ? "ur" : "en";
  });

  const [aiLang, setAiLangState] = useState<AppLanguage>(() => {
    const saved = localStorage.getItem("asa_ai_lang");
    return saved === "ur" ? "ur" : "en";
  });

  useEffect(() => {
    document.documentElement.dir = uiLang === "ur" ? "rtl" : "ltr";
    document.documentElement.lang = uiLang;
    localStorage.setItem("asa_ui_lang", uiLang);
  }, [uiLang]);

  useEffect(() => {
    localStorage.setItem("asa_ai_lang", aiLang);
  }, [aiLang]);

  return (
    <LanguageContext.Provider
      value={{
        uiLang,
        aiLang,
        isRtl: uiLang === "ur",
        setUiLang: setUiLangState,
        setAiLang: setAiLangState,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLanguage must be used inside LanguageProvider");
  return ctx;
}
