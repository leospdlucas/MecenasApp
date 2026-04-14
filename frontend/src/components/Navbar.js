import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './ui/dropdown-menu';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Label } from './ui/label';
import { Input } from './ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { User, LogOut, LayoutDashboard, PlusCircle, MessageCircle, Video, Sparkles, Shield, Search, Trophy, Building2 } from 'lucide-react';
import { toast } from 'sonner';
import NotificationBell from './NotificationBell';

const Navbar = () => {
  const { user, loginDev, loginOAuth, registerOAuth, loginWithGoogle, logout, isAuthor, isPartner, isSponsor, isAdmin, useOAuth } = useAuth();
  const navigate = useNavigate();
  const [showLoginDialog, setShowLoginDialog] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('READER');
  const [loading, setLoading] = useState(false);
  const [authMode, setAuthMode] = useState('login');

  const handleDevLogin = async () => {
    if (!email) {
      toast.error('Por favor, insira um email');
      return;
    }
    loginDev(email, role);
    setShowLoginDialog(false);
    setEmail('');
    setPassword('');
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
      setShowLoginDialog(false);
      setEmail('');
      setPassword('');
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
      setShowLoginDialog(false);
      setEmail('');
      setPassword('');
      toast.success('Conta criada com sucesso!');
    } else {
      toast.error(result.error || 'Erro ao criar conta');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
    toast.info('Desconectado');
  };

  return (
    <>
      <nav className="bg-white shadow-md border-b border-purple-100">
        <div className="container mx-auto px-4">
          <div className="flex justify-between items-center h-16">
            <Link to="/" className="flex items-center space-x-2">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-600 to-blue-600 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-xl">M</span>
              </div>
              <span className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                Mecenas
              </span>
            </Link>

            {/* Navigation Links */}
            <div className="hidden md:flex items-center space-x-4">
              <Link to="/explore" className="text-gray-600 hover:text-purple-600 flex items-center space-x-1">
                <Search className="w-4 h-4" />
                <span>Explorar</span>
              </Link>
              <Link to="/lives" className="text-gray-600 hover:text-purple-600 flex items-center space-x-1">
                <Video className="w-4 h-4" />
                <span>Lives</span>
              </Link>
              <Link to="/galleries" className="text-gray-600 hover:text-purple-600 flex items-center space-x-1">
                <Building2 className="w-4 h-4" />
                <span>Galerias</span>
              </Link>
              <Link to="/matching" className="text-gray-600 hover:text-purple-600 flex items-center space-x-1">
                <Sparkles className="w-4 h-4" />
                <span>Matching</span>
              </Link>
              <Link to="/achievements" className="text-gray-600 hover:text-purple-600 flex items-center space-x-1">
                <Trophy className="w-4 h-4" />
                <span>Conquistas</span>
              </Link>
            </div>

            <div className="flex items-center space-x-4">
              {user ? (
                <>
                  {isAuthor && isAuthor() && (
                    <Button
                      variant="outline"
                      onClick={() => navigate('/create-work')}
                      className="hidden md:flex items-center space-x-2"
                    >
                      <PlusCircle className="w-4 h-4" />
                      <span>Nova Obra</span>
                    </Button>
                  )}

                  {/* Chat Button */}
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => navigate('/chat')}
                    className="hidden md:flex"
                  >
                    <MessageCircle className="w-5 h-5" />
                  </Button>

                  {/* Notifications */}
                  <NotificationBell />

                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" className="flex items-center space-x-2">
                        <User className="w-5 h-5" />
                        <span className="hidden md:inline max-w-32 truncate">{user.email}</span>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="w-56">
                      <DropdownMenuLabel>Minha Conta</DropdownMenuLabel>
                      <DropdownMenuSeparator />
                      {isAuthor && isAuthor() && (
                        <DropdownMenuItem onClick={() => navigate('/author/dashboard')}>
                          <LayoutDashboard className="w-4 h-4 mr-2" />
                          Dashboard Autor
                        </DropdownMenuItem>
                      )}
                      {isPartner && isPartner() && (
                        <DropdownMenuItem onClick={() => navigate('/partner/dashboard')}>
                          <LayoutDashboard className="w-4 h-4 mr-2" />
                          Dashboard Parceiro
                        </DropdownMenuItem>
                      )}
                      {/* Dashboard Patrocinador - disponível para todos */}
                      <DropdownMenuItem onClick={() => navigate('/sponsor/dashboard')}>
                        <LayoutDashboard className="w-4 h-4 mr-2" />
                        Dashboard Patrocinador
                      </DropdownMenuItem>
                      {isAdmin && isAdmin() && (
                        <DropdownMenuItem onClick={() => navigate('/admin/dashboard')} className="text-red-600">
                          <Shield className="w-4 h-4 mr-2" />
                          Admin Dashboard
                        </DropdownMenuItem>
                      )}
                      <DropdownMenuItem onClick={() => navigate('/chat')} className="md:hidden">
                        <MessageCircle className="w-4 h-4 mr-2" />
                        Mensagens
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => navigate('/matching')}>
                        <Sparkles className="w-4 h-4 mr-2" />
                        Matching
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => navigate('/reputation')}>
                        <Trophy className="w-4 h-4 mr-2" />
                        Minha Reputação
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => navigate('/kyc')}>
                        <Shield className="w-4 h-4 mr-2" />
                        Verificação KYC
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem onClick={handleLogout} className="text-red-600">
                        <LogOut className="w-4 h-4 mr-2" />
                        Sair
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </>
              ) : (
                <Button onClick={() => setShowLoginDialog(true)}>Entrar</Button>
              )}
            </div>
          </div>
        </div>
      </nav>

      <Dialog open={showLoginDialog} onOpenChange={setShowLoginDialog}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Entrar no Mecenas</DialogTitle>
          </DialogHeader>
          <Tabs defaultValue="oauth" className="w-full">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="oauth">Email/Senha</TabsTrigger>
              <TabsTrigger value="dev">Modo Dev</TabsTrigger>
            </TabsList>
            
            <TabsContent value="oauth" className="space-y-4 py-4">
              {/* Google OAuth Button */}
              <Button 
                onClick={() => {
                  setShowLoginDialog(false);
                  loginWithGoogle();
                }}
                variant="outline"
                className="w-full flex items-center justify-center space-x-2 border-gray-300 hover:bg-gray-50"
              >
                <svg className="w-5 h-5" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                </svg>
                <span>Continuar com Google</span>
              </Button>
              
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
                    <Input
                      id="email-oauth"
                      type="email"
                      placeholder="seu@email.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="password">Senha</Label>
                    <Input
                      id="password"
                      type="password"
                      placeholder="••••••••"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                  <Button 
                    onClick={handleOAuthLogin} 
                    className="w-full" 
                    disabled={loading}
                  >
                    {loading ? 'Entrando...' : 'Entrar'}
                  </Button>
                </TabsContent>
                
                <TabsContent value="register" className="space-y-4 pt-4">
                  <div className="space-y-2">
                    <Label htmlFor="email-register">Email</Label>
                    <Input
                      id="email-register"
                      type="email"
                      placeholder="seu@email.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="password-register">Senha</Label>
                    <Input
                      id="password-register"
                      type="password"
                      placeholder="Mínimo 6 caracteres"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="role-register">Tipo de Conta</Label>
                    <select
                      id="role-register"
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                    >
                      <option value="READER">Leitor (Apoiador)</option>
                      <option value="SPONSOR">Patrocinador (Doador Frequente)</option>
                      <option value="AUTHOR">Autor (Criador de Projetos)</option>
                      <option value="PARTNER">Parceiro Comercial (Editora, etc)</option>
                    </select>
                  </div>
                  <Button 
                    onClick={handleRegister} 
                    className="w-full"
                    disabled={loading}
                  >
                    {loading ? 'Criando...' : 'Criar Conta'}
                  </Button>
                </TabsContent>
              </Tabs>
            </TabsContent>
            
            <TabsContent value="dev" className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="email-dev">Email</Label>
                <Input
                  id="email-dev"
                  type="email"
                  placeholder="qualquer@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="role-dev">Tipo de Conta</Label>
                <select
                  id="role-dev"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                >
                  <option value="READER">Leitor (Apoiador)</option>
                  <option value="SPONSOR">Patrocinador (Doador Frequente)</option>
                  <option value="AUTHOR">Autor (Criador de Projetos)</option>
                  <option value="PARTNER">Parceiro Comercial (Editora, etc)</option>
                </select>
              </div>
              <p className="text-sm text-gray-500">
                * Este é o modo de desenvolvimento. Use qualquer email para testar.
              </p>
              <Button onClick={handleDevLogin} className="w-full">
                Entrar (Dev Mode)
              </Button>
            </TabsContent>
          </Tabs>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default Navbar;
