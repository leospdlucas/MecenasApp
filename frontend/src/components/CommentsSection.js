import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { Button } from './ui/button';
import { Textarea } from './ui/textarea';
import { Avatar, AvatarFallback } from './ui/avatar';
import { Badge } from './ui/badge';
import { Heart, Trash2, Send } from 'lucide-react';
import { toast } from 'sonner';
import { commentsAPI } from '../api/mecenas';

const LEVEL_COLORS = {
  standard: 'bg-gray-100 text-gray-600',
  bronze: 'bg-amber-100 text-amber-700',
  silver: 'bg-gray-200 text-gray-700',
  gold: 'bg-yellow-100 text-yellow-700',
  diamond: 'bg-blue-100 text-blue-700',
};

const CommentsSection = ({ workId }) => {
  const { user } = useAuth();
  const [comments, setComments] = useState([]);
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (workId) loadComments();
  }, [workId]);

  const loadComments = async () => {
    try {
      const res = await commentsAPI.list(workId);
      setComments(res.data || []);
    } catch (err) {
      console.error('Error loading comments', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!content.trim()) return;
    setSubmitting(true);
    try {
      await commentsAPI.create(workId, content.trim());
      setContent('');
      toast.success('Comentário publicado!');
      loadComments();
    } catch (err) {
      toast.error('Erro ao publicar comentário');
    } finally {
      setSubmitting(false);
    }
  };

  const handleLike = async (commentId) => {
    try {
      await commentsAPI.like(commentId);
      loadComments();
    } catch (err) {
      toast.error('Erro ao curtir');
    }
  };

  const handleDelete = async (commentId) => {
    try {
      await commentsAPI.remove(commentId);
      toast.success('Comentário removido');
      loadComments();
    } catch (err) {
      toast.error('Erro ao remover comentário');
    }
  };

  const timeAgo = (dateStr) => {
    const diff = Date.now() - new Date(dateStr).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 60) return `${mins}m`;
    const hours = Math.floor(mins / 60);
    if (hours < 24) return `${hours}h`;
    return `${Math.floor(hours / 24)}d`;
  };

  return (
    <div className="space-y-4" data-testid="comments-section">
      <h3 className="font-semibold text-lg">Comentários ({comments.length})</h3>

      {user && (
        <div className="flex gap-3" data-testid="comment-form">
          <Avatar className="w-8 h-8 shrink-0 mt-1">
            <AvatarFallback className="text-xs bg-purple-100 text-purple-700">
              {(user.email || '?')[0].toUpperCase()}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1 space-y-2">
            <Textarea
              placeholder="Deixe seu comentário..."
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={2}
              className="resize-none"
              data-testid="comment-input"
            />
            <Button
              size="sm"
              onClick={handleSubmit}
              disabled={submitting || !content.trim()}
              data-testid="submit-comment-btn"
            >
              <Send className="w-3 h-3 mr-1" />
              {submitting ? 'Enviando...' : 'Comentar'}
            </Button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          {[1, 2].map(i => <div key={i} className="h-16 bg-gray-100 animate-pulse rounded" />)}
        </div>
      ) : comments.length === 0 ? (
        <p className="text-gray-400 text-sm py-4">Nenhum comentário ainda. Seja o primeiro!</p>
      ) : (
        <div className="space-y-3">
          {comments.map(c => (
            <div key={c.id} className="flex gap-3 group" data-testid="comment-item">
              <Avatar className="w-8 h-8 shrink-0 mt-0.5">
                <AvatarFallback className="text-xs bg-gray-100">
                  {(c.author_name || '?')[0].toUpperCase()}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-sm">{c.author_name}</span>
                  {c.author_level && c.author_level !== 'standard' && (
                    <Badge variant="outline" className={`text-[10px] px-1.5 py-0 ${LEVEL_COLORS[c.author_level] || ''}`}>
                      {c.author_level}
                    </Badge>
                  )}
                  <span className="text-gray-400 text-xs">{timeAgo(c.created_at)}</span>
                </div>
                <p className="text-sm text-gray-700 mt-0.5">{c.content}</p>
                <div className="flex items-center gap-3 mt-1">
                  <button
                    onClick={() => user && handleLike(c.id)}
                    className="flex items-center gap-1 text-xs text-gray-400 hover:text-red-500 transition-colors"
                    data-testid="like-comment-btn"
                  >
                    <Heart className="w-3 h-3" />
                    {c.likes > 0 && <span>{c.likes}</span>}
                  </button>
                  {user && (user.id === c.user_id || (user.roles || []).includes('ADMIN')) && (
                    <button
                      onClick={() => handleDelete(c.id)}
                      className="text-xs text-gray-400 hover:text-red-500 transition-colors opacity-0 group-hover:opacity-100"
                      data-testid="delete-comment-btn"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default CommentsSection;
