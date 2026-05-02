import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import { PlusCircle, MessageCircle } from 'lucide-react';
import { toast } from 'sonner';
import NotificationBell from './NotificationBell';
import { NavLinks } from './navbar/NavLinks';
import { LoginDialog } from './navbar/LoginDialog';
import { UserMenu } from './navbar/UserMenu';

const Navbar = () => {
  const {
    user, loginDev, loginOAuth, registerOAuth, loginWithGoogle,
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
      <nav className="bg-white shadow-md border-b border-purple-100" data-testid="navbar">
        <div className="container mx-auto px-4">
          <div className="flex justify-between items-center h-16">
            <Link to="/" className="flex items-center space-x-2" data-testid="navbar-logo">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-600 to-blue-600 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-xl">M</span>
              </div>
              <span className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                Mecenas
              </span>
            </Link>

            <NavLinks />

            <div className="flex items-center space-x-4">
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
                <Button onClick={() => setShowLoginDialog(true)} data-testid="navbar-login-btn">
                  Entrar
                </Button>
              )}
            </div>
          </div>
        </div>
      </nav>

      <LoginDialog
        open={showLoginDialog}
        onOpenChange={setShowLoginDialog}
        loginDev={loginDev}
        loginOAuth={loginOAuth}
        registerOAuth={registerOAuth}
        loginWithGoogle={loginWithGoogle}
      />
    </>
  );
};

export default Navbar;
