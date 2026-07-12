import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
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
import { Badge } from './ui/badge';
import { Bell, MessageCircle, Video, DollarSign, FileText, Check, ExternalLink, Trophy, Star, UserPlus, Target, Sparkles } from 'lucide-react';
import { toast } from 'sonner';
import { notificationsAPI } from '../api/mecenas';

const NotificationBell = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (user) {
      loadNotifications();
      loadUnreadCount();
      
      // Poll for new notifications every 30 seconds
      const interval = setInterval(loadUnreadCount, 30000);
      return () => clearInterval(interval);
    }
  }, [user]);

  const loadNotifications = async () => {
    setLoading(true);
    try {
      const response = await notificationsAPI.list(10);
      setNotifications(response.data || []);
    } catch (error) {
      console.error('Erro ao carregar notificações:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadUnreadCount = async () => {
    try {
      const response = await notificationsAPI.getUnreadCount();
      setUnreadCount(response.data?.count || 0);
    } catch (error) {
      console.error('Erro ao carregar contagem:', error);
    }
  };

  const handleMarkAsRead = async (notificationId, link) => {
    try {
      await notificationsAPI.markAsRead(notificationId);
      await loadNotifications();
      await loadUnreadCount();
      
      if (link) {
        navigate(link);
      }
    } catch (error) {
      console.error('Erro ao marcar como lida:', error);
    }
  };

  const getIcon = (type) => {
    switch (type) {
      case 'new_message':
        return <MessageCircle className="w-4 h-4 text-blue-500" />;
      case 'live_scheduled':
      case 'live_starting':
        return <Video className="w-4 h-4 text-red-500" />;
      case 'campaign_milestone':
        return <Target className="w-4 h-4 text-orange-500" />;
      case 'campaign_success':
        return <DollarSign className="w-4 h-4 text-green-500" />;
      case 'campaign_ending':
        return <DollarSign className="w-4 h-4 text-yellow-500" />;
      case 'new_campaign':
        return <Sparkles className="w-4 h-4 text-verde-500" />;
      case 'new_offer':
        return <FileText className="w-4 h-4 text-verde-500" />;
      case 'access_granted':
        return <Check className="w-4 h-4 text-teal-500" />;
      case 'new_follower':
        return <UserPlus className="w-4 h-4 text-blue-500" />;
      case 'achievement_unlocked':
        return <Trophy className="w-4 h-4 text-yellow-500" />;
      case 'level_up':
        return <Star className="w-4 h-4 text-verde-500" />;
      case 'kyc_approved':
        return <Check className="w-4 h-4 text-green-500" />;
      case 'kyc_rejected':
        return <FileText className="w-4 h-4 text-red-500" />;
      default:
        return <Bell className="w-4 h-4 text-gray-500 dark:text-gray-400" />;
    }
  };

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Agora';
    if (diffMins < 60) return `${diffMins}min atrás`;
    if (diffHours < 24) return `${diffHours}h atrás`;
    if (diffDays < 7) return `${diffDays}d atrás`;
    return date.toLocaleDateString('pt-BR');
  };

  if (!user) return null;

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="relative">
          <Bell className="w-5 h-5" />
          {unreadCount > 0 && (
            <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-80">
        <DropdownMenuLabel className="flex justify-between items-center">
          <span>Notificações</span>
          {unreadCount > 0 && (
            <Badge variant="secondary" className="text-xs">
              {unreadCount} não lidas
            </Badge>
          )}
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        
        {loading ? (
          <div className="p-4 text-center">
            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-verde-600 mx-auto"></div>
          </div>
        ) : notifications.length > 0 ? (
          <div className="max-h-80 overflow-y-auto">
            {notifications.map((notif) => (
              <DropdownMenuItem
                key={notif.id}
                onClick={() => handleMarkAsRead(notif.id, notif.link)}
                className={`flex items-start space-x-3 p-3 cursor-pointer ${
                  !notif.read ? 'bg-verde-50 dark:bg-verde-950' : ''
                }`}
              >
                <div className="flex-shrink-0 mt-1">
                  {getIcon(notif.type)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className={`text-sm ${!notif.read ? 'font-semibold' : ''}`}>
                    {notif.title}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400 truncate">{notif.message}</p>
                  <p className="text-xs text-gray-400 mt-1">{formatTime(notif.created_at)}</p>
                </div>
                {notif.link && (
                  <ExternalLink className="w-3 h-3 text-gray-400 flex-shrink-0" />
                )}
              </DropdownMenuItem>
            ))}
          </div>
        ) : (
          <div className="p-4 text-center text-gray-500 dark:text-gray-400">
            <Bell className="w-8 h-8 mx-auto mb-2 text-gray-300" />
            <p className="text-sm">Nenhuma notificação</p>
          </div>
        )}
        
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onClick={() => navigate('/notifications')}
          className="text-center text-verde-600 dark:text-verde-300 cursor-pointer"
        >
          Ver todas as notificações
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
};

export default NotificationBell;
