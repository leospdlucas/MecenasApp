import * as Sentry from '@sentry/react';

// Liga o Sentry só se REACT_APP_SENTRY_DSN existir (configurado na Vercel).
// Sem PII: não envia IP, cookies nem dados de formulários.
export function initMonitoring() {
  const dsn = process.env.REACT_APP_SENTRY_DSN;
  if (!dsn) return;
  Sentry.init({
    dsn,
    environment: process.env.REACT_APP_SENTRY_ENVIRONMENT || 'production',
    sendDefaultPii: false,
  });
}
