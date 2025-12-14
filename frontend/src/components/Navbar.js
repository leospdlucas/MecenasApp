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
import { User, LogOut, LayoutDashboard, PlusCircle, Menu } from 'lucide-react';
import { toast } from 'sonner';

const Navbar = () => {
  const { user, loginDev, logout, isAuthor, isPartner } = useAuth();
  const navigate = useNavigate();
  const [showLoginDialog, setShowLoginDialog] = useState(false);
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('AUTHOR');

  const handleLogin = async () => {
    if (!email) {
      toast.error('Por favor, insira um email');
      return;
    }
    
    // For now, use dev mode (you can add a toggle later)
    loginDev(email, role);
    setShowLoginDialog(false);
    toast.success(`Conectado como ${role}`);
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

            <div className="flex items-center space-x-4">
              {user ? (
                <>
                  {isAuthor() && (
                    <Button
                      variant="outline"
                      onClick={() => navigate('/create-work')}
                      className="hidden md:flex items-center space-x-2"
                    >
                      <PlusCircle className="w-4 h-4" />
                      <span>Nova Obra</span>
                    </Button>
                  )}

                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" className="flex items-center space-x-2">
                        <User className="w-5 h-5" />
                        <span className="hidden md:inline">{user.email}</span>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="w-56">
                      <DropdownMenuLabel>Minha Conta</DropdownMenuLabel>
                      <DropdownMenuSeparator />
                      {isAuthor() && (
                        <DropdownMenuItem onClick={() => navigate('/author/dashboard')}>
                          <LayoutDashboard className="w-4 h-4 mr-2" />
                          Dashboard Autor
                        </DropdownMenuItem>
                      )}
                      {isPartner() && (
                        <DropdownMenuItem onClick={() => navigate('/partner/dashboard')}>
                          <LayoutDashboard className="w-4 h-4 mr-2" />
                          Dashboard Parceiro
                        </DropdownMenuItem>
                      )}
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
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Entrar no Mecenas</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="seu@email.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="role">Tipo de Conta</Label>
              <select
                id="role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value="AUTHOR">Autor (Criador de Projetos)</option>
                <option value="PARTNER">Parceiro (Patrocinador)</option>
                <option value="READER">Leitor (Apoiador)</option>
              </select>
            </div>
            <p className="text-sm text-gray-500">
              * Este é um ambiente de desenvolvimento. Use qualquer email para testar.
            </p>
            <Button onClick={handleLogin} className="w-full">
              Entrar
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default Navbar;
