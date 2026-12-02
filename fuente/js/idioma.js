/*
  Picks the language for a visitor's first look at the site, and remembers the language they choose.
  Why it exists (Daniel, 2 Dec 2026): the site is in Spanish, English, Portuguese and Chinese (simplified and
  traditional), and each visitor should land in their own language. A static site cannot see the visitor's
  country, so this uses the language their phone or computer is set to.
  What it does, and nothing else (no tracking, no network requests):
    - when someone picks a language in the top bar menu, it remembers the choice in this browser;
    - on the Spanish home page only, on a visit with no remembered choice, it opens the home page in the first
      language of the visitor's browser list that the site has: Spanish or Guaraní stay, Portuguese -> pt,
      Chinese for Taiwan, Hong Kong or Macao -> zh-hant, other Chinese -> zh-hans, English -> en.
      Anyone whose browser lists none of these gets English.
  Search engine robots are never sent elsewhere, so the Spanish pages stay indexed; the hreflang links in every
  page tell search engines where the other languages are.
  Loaded in <head> without defer so a visitor who is sent on never sees the Spanish page flash first.
  Without this script every page still works and the menu still switches language; visitors start in Spanish.
*/
(() => {
  const STORAGE_KEY = 'tecnoagro-idioma';
  const LANGUAGE_FOLDERS = { en: 'en/', pt: 'pt/', 'zh-hans': 'zh-hans/', 'zh-hant': 'zh-hant/' };
  const ROBOT_PATTERN = /bot|crawl|spider|slurp|preview|lighthouse|facebookexternalhit/i;

  function readChoice() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch {
      return null; // storage blocked (private mode, strict settings): behave as a first visit
    }
  }

  function saveChoice(languageCode) {
    try {
      localStorage.setItem(STORAGE_KEY, languageCode);
    } catch {
      // storage blocked: the choice is simply not remembered
    }
  }

  /** The site language for one browser language tag such as "pt-BR" or "zh-TW"; null when the site lacks it. */
  function siteLanguageFor(browserTag) {
    const tag = browserTag.toLowerCase();
    if (tag.startsWith('es') || tag.startsWith('gn')) return 'es';
    if (tag.startsWith('pt')) return 'pt';
    if (tag.startsWith('en')) return 'en';
    if (tag.startsWith('zh')) {
      const isTraditional = /^zh-(hant|tw|hk|mo)\b/.test(tag);
      return isTraditional ? 'zh-hant' : 'zh-hans';
    }
    return null;
  }

  function preferredSiteLanguage() {
    const browserTags = navigator.languages?.length ? navigator.languages : [navigator.language || ''];
    for (const browserTag of browserTags) {
      const siteLanguage = siteLanguageFor(browserTag);
      if (siteLanguage) return siteLanguage;
    }
    return 'en';
  }

  document.addEventListener('click', (event) => {
    const languageLink = event.target.closest?.('[data-idioma]');
    if (languageLink) {
      saveChoice(languageLink.dataset.idioma);
    }
  });

  const isSpanishHomePage =
    document.documentElement.lang === 'es' && /(^|\/)(index\.html)?$/.test(location.pathname);
  const isRobot = ROBOT_PATTERN.test(navigator.userAgent);
  if (!isSpanishHomePage || isRobot || readChoice()) {
    return;
  }

  const targetLanguage = preferredSiteLanguage();
  if (targetLanguage !== 'es') {
    const siteFolder = location.pathname.replace(/index\.html$/, '');
    location.replace(siteFolder + LANGUAGE_FOLDERS[targetLanguage] + location.search + location.hash);
  }
})();
