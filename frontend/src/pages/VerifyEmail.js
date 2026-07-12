import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { MailCheck, MailX, Loader2 } from 'lucide-react';

import { BACKEND_URL } from '../api/mecenas';

const VerifyEmail = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('verifying'); // verifying | success | error
  const [detail, setDetail] = useState('');
  const called = useRef(false);

  useEffect(() => {
    const token = searchParams.get('token');
    if (!token) {
      setStatus('error');
      setDetail('Link inválido: token ausente.');
      return;
    }
    if (called.current) return; // evita chamada dupla (token é de uso único)
    called.current = true;
    // Some com o token da barra de endereço (histórico do navegador não o guarda)
    window.history.replaceState(null, '', '/verificar-email');

    axios
      .post(`${BACKEND_URL}/api/auth/verify-email`, new URLSearchParams({ token }))
      .then((res) => {
        setStatus('success');
        setDetail(res.data?.detail || 'E-mail confirmado com sucesso');
      })
      .catch((err) => {
        setStatus('error');
        setDetail(err.response?.data?.detail || 'Não foi possível confirmar o e-mail.');
      });
  }, [searchParams]);

  return (
    <div className="max-w-md mx-auto text-center py-16 space-y-6" data-testid="verify-email-page">
      {status === 'verifying' && (
        <>
          <Loader2 className="w-16 h-16 mx-auto text-verde-600 dark:text-verde-300 animate-spin" />
          <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Confirmando seu e-mail...</h1>
        </>
      )}
      {status === 'success' && (
        <>
          <MailCheck className="w-16 h-16 mx-auto text-verde-600 dark:text-verde-300" />
          <h1 className="text-2xl font-bold text-verde-700 dark:text-verde-200">E-mail confirmado!</h1>
          <p className="text-gray-600 dark:text-gray-300">{detail}. Sua conta está ativa — bem-vindo ao Mecenas.</p>
          <Button onClick={() => navigate('/')} className="bg-ouro-400 text-ouro-950 hover:bg-ouro-300">
            Explorar projetos
          </Button>
        </>
      )}
      {status === 'error' && (
        <>
          <MailX className="w-16 h-16 mx-auto text-red-500" />
          <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Link inválido ou expirado</h1>
          <p className="text-gray-600 dark:text-gray-300">
            {detail} Se sua conta ainda não está confirmada, entre e use o botão
            &quot;Reenviar e-mail&quot; no aviso do topo da página.
          </p>
          <Button variant="outline" onClick={() => navigate('/')}>Voltar ao início</Button>
        </>
      )}
    </div>
  );
};

export default VerifyEmail;
