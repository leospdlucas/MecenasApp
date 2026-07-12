import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Download, Trash2, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';

import { BACKEND_URL } from '../api/mecenas';

/** Privacidade e dados (LGPD): exportação e exclusão de conta. */
const AccountSettings = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [downloading, setDownloading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [showDelete, setShowDelete] = useState(false);
  const [password, setPassword] = useState('');

  const downloadData = async () => {
    setDownloading(true);
    try {
      const res = await axios.get(`${BACKEND_URL}/api/users/me/export`);
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'meus-dados-mecenas.json';
      a.click();
      URL.revokeObjectURL(url);
      toast.success('Exportação concluída — arquivo baixado');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Não foi possível exportar os dados');
    } finally {
      setDownloading(false);
    }
  };

  const deleteAccount = async () => {
    if (!password) {
      toast.error('Digite sua senha para confirmar');
      return;
    }
    setDeleting(true);
    try {
      const res = await axios.delete(`${BACKEND_URL}/api/users/me`, { data: { password } });
      toast.success(res.data?.detail || 'Conta excluída');
      logout();
      navigate('/');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Não foi possível excluir a conta');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6 py-8" data-testid="account-settings-page">
      <div>
        <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Privacidade e dados</h1>
        <p className="text-gray-500 dark:text-gray-400 text-sm mt-1">
          Conta: <strong>{user?.email}</strong> · Seus direitos estão descritos na{' '}
          <Link to="/privacidade" className="text-blue-800 dark:text-blue-200 underline">Política de Privacidade</Link>
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-verde-800 dark:text-verde-100">
            <Download className="w-5 h-5" /> Baixar meus dados
          </CardTitle>
          <CardDescription>
            Um arquivo JSON com tudo que a plataforma guarda sobre você: perfil, obras,
            campanhas, doações, patronagens, seguidores e notificações (LGPD, art. 18).
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={downloadData} disabled={downloading} variant="outline" data-testid="export-data-btn">
            {downloading ? 'Gerando...' : 'Baixar meus dados'}
          </Button>
        </CardContent>
      </Card>

      <Card className="border-red-200">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-red-700 dark:text-red-200">
            <Trash2 className="w-5 h-5" /> Excluir minha conta
          </CardTitle>
          <CardDescription>
            Ação permanente: seus dados pessoais são anonimizados na hora e o login deixa de
            existir. Registros financeiros são retidos apenas pelo prazo de obrigações legais.
            Campanhas ativas com arrecadação ou patronagens ativas precisam ser encerradas antes.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {!showDelete ? (
            <Button variant="outline" className="border-red-300 text-red-700 dark:text-red-200 hover:bg-red-50"
                    onClick={() => setShowDelete(true)} data-testid="delete-account-btn">
              Quero excluir minha conta
            </Button>
          ) : (
            <>
              <div className="space-y-2">
                <Label htmlFor="confirm-pass">Digite sua senha para confirmar</Label>
                <Input id="confirm-pass" type="password" value={password}
                       onChange={(e) => setPassword(e.target.value)} placeholder="••••••••"
                       data-testid="delete-password-input" />
              </div>
              <div className="flex gap-2">
                <Button onClick={deleteAccount} disabled={deleting}
                        className="bg-red-600 hover:bg-red-700 text-white" data-testid="delete-confirm-btn">
                  {deleting ? 'Excluindo...' : 'Excluir permanentemente'}
                </Button>
                <Button variant="outline" onClick={() => { setShowDelete(false); setPassword(''); }}>
                  Cancelar
                </Button>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      <p className="text-xs text-gray-400 flex items-center gap-1">
        <ShieldCheck className="w-4 h-4" /> Senhas com hash BCrypt, links de segurança de uso único, tráfego criptografado.
      </p>
    </div>
  );
};

export default AccountSettings;
