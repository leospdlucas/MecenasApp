import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { KeyRound } from 'lucide-react';
import { toast } from 'sonner';

import { BACKEND_URL } from '../api/mecenas';

const ResetPassword = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get('token');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (password.length < 6) {
      toast.error('A senha deve ter pelo menos 6 caracteres');
      return;
    }
    if (password !== confirm) {
      toast.error('As senhas não coincidem');
      return;
    }
    setLoading(true);
    try {
      const res = await axios.post(`${BACKEND_URL}/api/auth/reset-password`, {
        token,
        new_password: password,
      });
      toast.success(res.data?.detail || 'Senha redefinida com sucesso');
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Não foi possível redefinir a senha');
    } finally {
      setLoading(false);
    }
  };

  if (!token) {
    return (
      <div className="max-w-md mx-auto text-center py-16 space-y-4">
        <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Link inválido</h1>
        <p className="text-gray-600 dark:text-gray-300">O link de redefinição está incompleto. Peça um novo em &quot;Esqueci minha senha&quot;.</p>
        <Button variant="outline" onClick={() => navigate('/')}>Voltar ao início</Button>
      </div>
    );
  }

  return (
    <div className="max-w-md mx-auto py-16" data-testid="reset-password-page">
      <div className="text-center mb-8">
        <KeyRound className="w-12 h-12 mx-auto text-verde-600 dark:text-verde-300 mb-4" />
        <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Escolha uma nova senha</h1>
      </div>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="new-password">Nova senha</Label>
          <Input
            id="new-password"
            type="password"
            placeholder="Mínimo 6 caracteres"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            data-testid="new-password-input"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="confirm-password">Confirmar nova senha</Label>
          <Input
            id="confirm-password"
            type="password"
            placeholder="Repita a senha"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            data-testid="confirm-password-input"
          />
        </div>
        <Button type="submit" className="w-full" disabled={loading} data-testid="reset-password-submit">
          {loading ? 'Salvando...' : 'Redefinir senha'}
        </Button>
      </form>
    </div>
  );
};

export default ResetPassword;
