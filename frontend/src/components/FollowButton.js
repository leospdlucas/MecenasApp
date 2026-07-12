import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { UserPlus, UserMinus, Users } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const FollowButton = ({ authorId, authorName, initialFollowing = false, onFollowChange, showCount = false, followersCount = 0 }) => {
  const [following, setFollowing] = useState(initialFollowing);
  const [loading, setLoading] = useState(false);
  const [count, setCount] = useState(followersCount);

  useEffect(() => {
    checkFollowStatus();
  }, [authorId]);

  const checkFollowStatus = async () => {
    try {
      const response = await api.get(`/users/${authorId}/follow/status`);
      setFollowing(response.data.following);
    } catch (error) {
      console.error('Failed to check follow status:', error);
    }
  };

  const handleToggleFollow = async () => {
    setLoading(true);
    try {
      if (following) {
        await api.delete(`/users/${authorId}/follow`);
        setFollowing(false);
        setCount(prev => Math.max(0, prev - 1));
        toast.info(`Você deixou de seguir ${authorName || 'o autor'}`);
      } else {
        await api.post(`/users/${authorId}/follow`);
        setFollowing(true);
        setCount(prev => prev + 1);
        toast.success(`Agora você segue ${authorName || 'o autor'}!`);
      }
      
      if (onFollowChange) {
        onFollowChange(!following);
      }
    } catch (error) {
      console.error('Erro ao seguir/deixar de seguir:', error);
      if (error.response?.status === 401) {
        toast.error('Faça login para seguir autores');
      } else if (error.response?.status === 400) {
        toast.error(error.response.data.detail || 'Não foi possível realizar a ação');
      } else {
        toast.error('Erro ao processar solicitação');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex items-center space-x-2">
      <Button
        variant={following ? "outline" : "default"}
        size="sm"
        onClick={handleToggleFollow}
        disabled={loading}
        className={following ? "border-verde-600 text-verde-600 dark:text-verde-300 hover:bg-verde-50 dark:hover:bg-verde-900" : "bg-verde-600 hover:bg-verde-700"}
      >
        {loading ? (
          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-current"></div>
        ) : following ? (
          <>
            <UserMinus className="w-4 h-4 mr-2" />
            Seguindo
          </>
        ) : (
          <>
            <UserPlus className="w-4 h-4 mr-2" />
            Seguir
          </>
        )}
      </Button>
      {showCount && (
        <span className="text-sm text-gray-500 dark:text-gray-400 flex items-center">
          <Users className="w-4 h-4 mr-1" />
          {count} seguidores
        </span>
      )}
    </div>
  );
};

export default FollowButton;
