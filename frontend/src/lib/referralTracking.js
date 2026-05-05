/**
 * Captura ?ref=<code> da URL e armazena em localStorage para uso no signup/pledge.
 * Chame uma vez no App.js (componente root).
 */
export const REFERRAL_STORAGE_KEY = 'mecenas_referral_code';
export const REFERRAL_SOURCE_KEY = 'mecenas_referral_source';

export const captureReferralFromUrl = () => {
  try {
    const params = new URLSearchParams(window.location.search);
    const ref = params.get('ref');
    if (ref && ref.trim()) {
      localStorage.setItem(REFERRAL_STORAGE_KEY, ref.trim().toLowerCase());
      // Guarda source (handle) se estiver em /@handle
      const match = window.location.pathname.match(/^\/@([a-z0-9_.-]+)/i);
      if (match) {
        localStorage.setItem(REFERRAL_SOURCE_KEY, match[1]);
      }
    }
  } catch {
    // localStorage indisponível — ignora silenciosamente
  }
};

export const getStoredReferral = () => {
  try {
    const code = localStorage.getItem(REFERRAL_STORAGE_KEY);
    const source = localStorage.getItem(REFERRAL_SOURCE_KEY);
    return code ? { code, source } : null;
  } catch {
    return null;
  }
};

export const clearStoredReferral = () => {
  try {
    localStorage.removeItem(REFERRAL_STORAGE_KEY);
    localStorage.removeItem(REFERRAL_SOURCE_KEY);
  } catch {
    // ignore
  }
};
