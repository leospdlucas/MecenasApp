import React, { useState } from 'react';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { MailWarning } from 'lucide-react';
import { toast } from 'sonner';

import { BACKEND_URL } from '../api/mecenas';

/** Faixa fina sob a navbar enquanto o e-mail do usuário não foi confirmado. */
const VerifyEmailBanner = () => {
  const { user } = useAuth();
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  if (!user || user.email_verified !== false) return null;

  const resend = async () => {
    setSending(true);
    try {
      const res = await axios.post(`${BACKEND_URL}/api/auth/verify-email/resend`);
      toast.success(res.data?.detail || 'E-mail de confirmação reenviado');
      setSent(true);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Não foi possível reenviar o e-mail');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="bg-ouro-100 dark:bg-ouro-950 border-b border-ouro-300 dark:border-ouro-800 text-ouro-950 dark:text-ouro-100 text-sm" data-testid="verify-email-banner">
      <div className="container mx-auto px-4 py-2 flex items-center justify-center gap-3 flex-wrap">
        <MailWarning className="w-4 h-4 shrink-0" />
        <span>
          Confirme seu e-mail (<strong>{user.email}</strong>) para criar obras e campanhas.
        </span>
        {!sent && (
          <button
            onClick={resend}
            disabled={sending}
            className="underline font-medium hover:text-ouro-800 dark:hover:text-ouro-300 disabled:opacity-50"
            data-testid="resend-verification-btn"
          >
            {sending ? 'Enviando...' : 'Reenviar e-mail'}
          </button>
        )}
        {sent && <span className="font-medium">Enviado! Confira sua caixa de entrada.</span>}
      </div>
    </div>
  );
};

export default VerifyEmailBanner;
