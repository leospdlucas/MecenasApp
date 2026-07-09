import React, { useState } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Label } from '../ui/label';
import { Input } from '../ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { toast } from 'sonner';

const RoleSelect = ({ id, role, setRole }) => (
  <select
    id={id}
    value={role}
    onChange={(e) => setRole(e.target.value)}
    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
    data-testid={id}
  >
    <option value="READER">Leitor (Apoiador)</option>
    <option value="SPONSOR">Patrocinador (Doador Frequente)</option>
    <option value="AUTHOR">Autor (Criador de Projetos)</option>
    <option value="PARTNER">Parceiro Comercial (Editora, etc)</option>
  </select>
);

export const LoginDialog = ({ open, onOpenChange, loginOAuth, registerOAuth }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('READER');
  const [loading, setLoading] = useState(false);
  const [authMode, setAuthMode] = useState('login');

  const reset = () => {
    setEmail('');
    setPassword('');
  };

  const handleOAuthLogin = async () => {
    if (!email || !password) {
      toast.error('Por favor, preencha todos os campos');
      return;
    }
    setLoading(true);
    const result = await loginOAuth(email, password);
    setLoading(false);
    if (result.success) {
      onOpenChange(false);
      reset();
      toast.success('Login realizado com sucesso!');
    } else {
      toast.error(result.error || 'Erro ao fazer login');
    }
  };

  const handleRegister = async () => {
    if (!email || !password) {
      toast.error('Por favor, preencha todos os campos');
      return;
    }
    if (password.length < 6) {
      toast.error('A senha deve ter pelo menos 6 caracteres');
      return;
    }
    setLoading(true);
    const result = await registerOAuth(email, password, role);
    setLoading(false);
    if (result.success) {
      onOpenChange(false);
      reset();
      toast.success('Conta criada com sucesso!');
    } else {
      toast.error(result.error || 'Erro ao criar conta');
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md" data-testid="login-dialog">
        <DialogHeader>
          <DialogTitle>Entrar no Mecenas</DialogTitle>
        </DialogHeader>

        <Tabs value={authMode} onValueChange={setAuthMode} className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="login">Login</TabsTrigger>
            <TabsTrigger value="register">Criar Conta</TabsTrigger>
          </TabsList>

          <TabsContent value="login" className="space-y-4 pt-4">
            <div className="space-y-2">
              <Label htmlFor="email-oauth">Email</Label>
              <Input id="email-oauth" type="email" placeholder="seu@email.com" value={email} onChange={(e) => setEmail(e.target.value)} data-testid="email-oauth-input" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Senha</Label>
              <Input id="password" type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} data-testid="password-input" />
            </div>
            <Button onClick={handleOAuthLogin} className="w-full" disabled={loading} data-testid="login-submit-btn">
              {loading ? 'Entrando...' : 'Entrar'}
            </Button>
          </TabsContent>

          <TabsContent value="register" className="space-y-4 pt-4">
            <div className="space-y-2">
              <Label htmlFor="email-register">Email</Label>
              <Input id="email-register" type="email" placeholder="seu@email.com" value={email} onChange={(e) => setEmail(e.target.value)} data-testid="email-register-input" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password-register">Senha</Label>
              <Input id="password-register" type="password" placeholder="Mínimo 6 caracteres" value={password} onChange={(e) => setPassword(e.target.value)} data-testid="password-register-input" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="role-register">Tipo de Conta</Label>
              <RoleSelect id="role-register" role={role} setRole={setRole} />
            </div>
            <Button onClick={handleRegister} className="w-full" disabled={loading} data-testid="register-submit-btn">
              {loading ? 'Criando...' : 'Criar Conta'}
            </Button>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
};
