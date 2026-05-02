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

const GoogleButton = ({ onClick }) => (
  <Button
    onClick={onClick}
    variant="outline"
    className="w-full flex items-center justify-center space-x-2 border-gray-300 hover:bg-gray-50"
    data-testid="google-login-btn"
  >
    <svg className="w-5 h-5" viewBox="0 0 24 24">
      <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
      <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
      <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
    </svg>
    <span>Continuar com Google</span>
  </Button>
);

export const LoginDialog = ({ open, onOpenChange, loginDev, loginOAuth, registerOAuth, loginWithGoogle }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('READER');
  const [loading, setLoading] = useState(false);
  const [authMode, setAuthMode] = useState('login');

  const reset = () => {
    setEmail('');
    setPassword('');
  };

  const handleDevLogin = () => {
    if (!email) {
      toast.error('Por favor, insira um email');
      return;
    }
    loginDev(email, role);
    onOpenChange(false);
    reset();
    toast.success(`Conectado como ${role}`);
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
        <Tabs defaultValue="oauth" className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="oauth">Email/Senha</TabsTrigger>
            <TabsTrigger value="dev">Modo Dev</TabsTrigger>
          </TabsList>

          <TabsContent value="oauth" className="space-y-4 py-4">
            <GoogleButton
              onClick={() => {
                onOpenChange(false);
                loginWithGoogle();
              }}
            />

            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-white px-2 text-gray-500">ou</span>
              </div>
            </div>

            <Tabs value={authMode} onValueChange={setAuthMode}>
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
          </TabsContent>

          <TabsContent value="dev" className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="email-dev">Email</Label>
              <Input id="email-dev" type="email" placeholder="qualquer@email.com" value={email} onChange={(e) => setEmail(e.target.value)} data-testid="email-dev-input" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="role-dev">Tipo de Conta</Label>
              <RoleSelect id="role-dev" role={role} setRole={setRole} />
            </div>
            <p className="text-sm text-gray-500">
              * Este é o modo de desenvolvimento. Use qualquer email para testar.
            </p>
            <Button onClick={handleDevLogin} className="w-full" data-testid="dev-login-btn">
              Entrar (Dev Mode)
            </Button>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  );
};
