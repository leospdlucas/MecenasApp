import React from 'react';
import * as Sentry from '@sentry/react';

const Fallback = () => (
  <div className="min-h-screen flex items-center justify-center p-6 bg-white dark:bg-gray-950">
    <div className="max-w-md text-center space-y-4">
      <h1 className="text-2xl font-bold text-verde-800 dark:text-verde-200">Algo deu errado nesta página</h1>
      <p className="text-gray-600 dark:text-gray-300">
        O problema já foi registrado. Recarregue a página ou volte para o início.
      </p>
      <div className="flex gap-3 justify-center">
        <button
          onClick={() => window.location.reload()}
          className="px-4 py-2 rounded-md bg-verde-700 text-white hover:bg-verde-800"
        >
          Recarregar
        </button>
        <a href="/" className="px-4 py-2 rounded-md border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200">
          Ir para o início
        </a>
      </div>
    </div>
  </div>
);

/**
 * Barreira de erro do app: uma exceção ao renderizar uma tela mostra o aviso
 * acima em vez de deixar a página em branco, e (com Sentry ligado) é reportada.
 */
const AppErrorBoundary = ({ children }) => (
  <Sentry.ErrorBoundary fallback={<Fallback />}>{children}</Sentry.ErrorBoundary>
);

export default AppErrorBoundary;
