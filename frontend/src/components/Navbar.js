import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import { PlusCircle, MessageCircle } from 'lucide-react';
import { toast } from 'sonner';
import NotificationBell from './NotificationBell';
import ThemeToggle from './ThemeToggle';
import { NavLinks } from './navbar/NavLinks';
import { LoginDialog } from './navbar/LoginDialog';
import { UserMenu } from './navbar/UserMenu';

const Navbar = () => {
  const {
    user, loginOAuth, registerOAuth,
    logout, isAuthor, isPartner, isAdmin
  } = useAuth();
  const navigate = useNavigate();
  const [showLoginDialog, setShowLoginDialog] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
    toast.info('Desconectado');
  };

  return (
    <>
      <nav className="bg-white dark:bg-gray-900 shadow-md border-b border-verde-100 dark:border-verde-900" data-testid="navbar">
        <div className="container mx-auto px-4">
          <div className="flex justify-between items-center h-16">
            <Link to="/" className="flex items-center space-x-2" data-testid="navbar-logo">
              <div className="w-10 h-10 bg-gradient-to-br from-verde-700 to-verde-600 rounded-full flex items-center justify-center">
                <span className="text-ouro-400 font-bold text-xl">M</span>
              </div>
              <span className="text-2xl font-bold bg-gradient-to-r from-verde-700 to-verde-600 dark:from-verde-300 dark:to-verde-400 bg-clip-text text-transparent">
                Mecenas
              </span>
            </Link>

            <NavLinks />

            <div className="flex items-center space-x-4">
              <ThemeToggle />
              {user ? (
                <>
                  {isAuthor && isAuthor() && (
                    <Button
                      variant="outline"
                      onClick={() => navigate('/create-work')}
                      className="hidden md:flex items-center space-x-2"
                      data-testid="navbar-new-work-btn"
                    >
                      <PlusCircle className="w-4 h-4" />
                      <span>Nova Obra</span>
                    </Button>
                  )}

                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => navigate('/chat')}
                    className="hidden md:flex"
                    data-testid="navbar-chat-btn"
                  >
                    <MessageCircle className="w-5 h-5" />
                  </Button>

                  <NotificationBell />

                  <UserMenu
                    user={user}
                    navigate={navigate}
                    isAuthor={isAuthor}
                    isPartner={isPartner}
                    isAdmin={isAdmin}
                    onLogout={handleLogout}
                  />
                </>
              ) : (
                <Button
                  onClick={() => setShowLoginDialog(true)}
                  className="bg-ouro-400 text-ouro-950 hover:bg-ouro-300"
                  data-testid="navbar-login-btn"
                >
                  Entrar
                </Button>
              )}
            </div>
          </div>
        </div>
        <div className="flex h-0.5" aria-hidden="true">
          <span className="flex-[2] bg-verde-700"></span>
          <span className="flex-1 bg-ouro-400"></span>
          <span className="flex-1 bg-blue-800"></span>
        </div>
      </nav>

      <LoginDialog
        open={showLoginDialog}
        onOpenChange={setShowLoginDialog}
        loginOAuth={loginOAuth}
        registerOAuth={registerOAuth}
      />
    </>
  );
};

export default Navbar;
