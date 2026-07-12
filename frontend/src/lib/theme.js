const STORAGE_KEY = 'mecenas_theme';

/** Tema salvo pelo usuário ou, na primeira visita, a preferência do sistema. */
export function getInitialTheme() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === 'light' || saved === 'dark') return saved;
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
    ? 'dark'
    : 'light';
}

export function applyTheme(theme) {
  document.documentElement.classList.toggle('dark', theme === 'dark');
  localStorage.setItem(STORAGE_KEY, theme);
}

/** Chamado uma vez no boot do app, antes do primeiro render. */
export function initTheme() {
  document.documentElement.classList.toggle('dark', getInitialTheme() === 'dark');
}
