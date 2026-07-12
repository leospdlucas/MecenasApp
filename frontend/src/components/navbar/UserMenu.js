import React from 'react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import { Button } from '../ui/button';
import { User, LogOut, LayoutDashboard, MessageCircle, Sparkles, Shield, Trophy, Heart, Share2 } from 'lucide-react';

export const UserMenu = ({ user, navigate, isAuthor, isPartner, isAdmin, onLogout }) => (
  <DropdownMenu>
    <DropdownMenuTrigger asChild>
      <Button variant="ghost" className="flex items-center space-x-2" data-testid="user-menu-btn">
        <User className="w-5 h-5" />
        <span className="hidden md:inline max-w-32 truncate">{user.email}</span>
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="w-56">
      <DropdownMenuLabel>Minha Conta</DropdownMenuLabel>
      <DropdownMenuSeparator />
      {isAuthor && isAuthor() && (
        <>
          <DropdownMenuItem onClick={() => navigate('/author/dashboard')} data-testid="menu-author-dashboard">
            <LayoutDashboard className="w-4 h-4 mr-2" />
            Dashboard Autor
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => navigate('/dashboard/tiers')} data-testid="menu-tiers">
            <Heart className="w-4 h-4 mr-2" />
            Padrinhos & Tiers
          </DropdownMenuItem>
        </>
      )}
      {isPartner && isPartner() && (
        <DropdownMenuItem onClick={() => navigate('/partner/dashboard')} data-testid="menu-partner-dashboard">
          <LayoutDashboard className="w-4 h-4 mr-2" />
          Dashboard Parceiro
        </DropdownMenuItem>
      )}
      <DropdownMenuItem onClick={() => navigate('/sponsor/dashboard')} data-testid="menu-sponsor-dashboard">
        <LayoutDashboard className="w-4 h-4 mr-2" />
        Dashboard Patrocinador
      </DropdownMenuItem>
      <DropdownMenuItem onClick={() => navigate('/dashboard/sponsorships')} data-testid="menu-sponsorships">
        <Heart className="w-4 h-4 mr-2" />
        Minhas patronagens
      </DropdownMenuItem>
      <DropdownMenuItem onClick={() => navigate('/dashboard/invites')} data-testid="menu-invites">
        <Share2 className="w-4 h-4 mr-2" />
        Convide um amigo
      </DropdownMenuItem>
      {isAdmin && isAdmin() && (
        <DropdownMenuItem onClick={() => navigate('/admin/dashboard')} className="text-red-600 dark:text-red-300" data-testid="menu-admin-dashboard">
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
      <DropdownMenuItem onClick={() => navigate('/conta')} data-testid="menu-account">
        <User className="w-4 h-4 mr-2" />
        Privacidade e dados
      </DropdownMenuItem>
      <DropdownMenuSeparator />
      <DropdownMenuItem onClick={onLogout} className="text-red-600 dark:text-red-300" data-testid="menu-logout">
        <LogOut className="w-4 h-4 mr-2" />
        Sair
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
);
