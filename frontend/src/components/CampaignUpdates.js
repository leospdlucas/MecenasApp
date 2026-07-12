import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Megaphone, Plus, Trash2, Pencil, Image as ImageIcon } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const formatDate = (iso) => {
  try {
    return new Date(iso).toLocaleDateString('pt-BR', {
      day: '2-digit', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  } catch {
    return iso;
  }
};

const UpdateForm = ({ open, onOpenChange, onSubmit, initial, loading }) => {
  const [title, setTitle] = useState(initial?.title || '');
  const [content, setContent] = useState(initial?.content || '');
  const [imageUrl, setImageUrl] = useState(initial?.image_url || '');

  useEffect(() => {
    setTitle(initial?.title || '');
    setContent(initial?.content || '');
    setImageUrl(initial?.image_url || '');
  }, [initial, open]);

  const handleSubmit = () => {
    if (!title.trim() || !content.trim()) {
      toast.error('Preencha título e conteúdo');
      return;
    }
    onSubmit({ title: title.trim(), content: content.trim(), image_url: imageUrl.trim() || null });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg" data-testid="update-form-dialog">
        <DialogHeader>
          <DialogTitle>{initial ? 'Editar atualização' : 'Nova atualização da campanha'}</DialogTitle>
          <DialogDescription>
            Compartilhe novidades, bastidores ou marcos do projeto com seus apoiadores.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <label className="text-sm font-medium">Título</label>
            <Input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Ex: Começamos a gravação do álbum!"
              maxLength={120}
              data-testid="update-title-input"
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Conteúdo</label>
            <Textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Conte as novidades aos apoiadores..."
              rows={6}
              data-testid="update-content-input"
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium flex items-center gap-2">
              <ImageIcon className="w-4 h-4" /> URL da imagem (opcional)
            </label>
            <Input
              value={imageUrl}
              onChange={(e) => setImageUrl(e.target.value)}
              placeholder="https://..."
              data-testid="update-image-input"
            />
          </div>
          <div className="flex gap-2 justify-end pt-2">
            <Button variant="outline" onClick={() => onOpenChange(false)} disabled={loading}>
              Cancelar
            </Button>
            <Button onClick={handleSubmit} disabled={loading} data-testid="update-submit-btn">
              {loading ? 'Publicando...' : initial ? 'Salvar' : 'Publicar'}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

const UpdateCard = ({ update, isAuthor, onEdit, onDelete }) => (
  <Card data-testid={`update-card-${update.id}`}>
    <CardHeader className="pb-2">
      <div className="flex justify-between items-start gap-2">
        <div>
          <CardTitle className="text-lg">{update.title}</CardTitle>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{formatDate(update.created_at)}</p>
        </div>
        {isAuthor && (
          <div className="flex gap-1">
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onEdit(update)}
              data-testid={`update-edit-${update.id}`}
            >
              <Pencil className="w-4 h-4" />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="text-red-600 dark:text-red-300"
              onClick={() => onDelete(update.id)}
              data-testid={`update-delete-${update.id}`}
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          </div>
        )}
      </div>
    </CardHeader>
    <CardContent className="space-y-3">
      {update.image_url && (
        <img
          src={update.image_url}
          alt={update.title}
          className="w-full rounded-lg max-h-80 object-cover"
          onError={(e) => { e.target.style.display = 'none'; }}
        />
      )}
      <p className="text-gray-700 dark:text-gray-200 whitespace-pre-wrap leading-relaxed">{update.content}</p>
    </CardContent>
  </Card>
);

const CampaignUpdates = ({ campaignId, workAuthorId, currentUser }) => {
  const [updates, setUpdates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [editing, setEditing] = useState(null);

  const isAuthor = Boolean(currentUser && workAuthorId && currentUser.id === workAuthorId);

  const load = useCallback(async () => {
    if (!campaignId) {
      setUpdates([]);
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      const { data } = await api.get(`/campaigns/${campaignId}/updates`);
      setUpdates(data || []);
    } catch (error) {
      console.error('Erro ao carregar atualizações:', error);
    } finally {
      setLoading(false);
    }
  }, [campaignId]);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async (payload) => {
    try {
      setSubmitting(true);
      if (editing) {
        await api.patch(`/updates/${editing.id}`, payload);
        toast.success('Atualização editada');
      } else {
        await api.post(`/campaigns/${campaignId}/updates`, payload);
        toast.success('Atualização publicada! Seus apoiadores foram notificados.');
      }
      setShowForm(false);
      setEditing(null);
      load();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao publicar');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (updateId) => {
    if (!window.confirm('Tem certeza que deseja deletar esta atualização?')) return;
    try {
      await api.delete(`/updates/${updateId}`);
      toast.info('Atualização removida');
      load();
    } catch (error) {
      toast.error('Erro ao remover');
    }
  };

  const handleEdit = (update) => {
    setEditing(update);
    setShowForm(true);
  };

  const handleNew = () => {
    setEditing(null);
    setShowForm(true);
  };

  if (!campaignId) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400" data-testid="updates-no-campaign">
        <Megaphone className="w-12 h-12 text-gray-300 mx-auto mb-2" />
        <p>Esta obra ainda não possui campanha ativa.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4" data-testid="campaign-updates">
      {isAuthor && (
        <div className="flex justify-end">
          <Button onClick={handleNew} data-testid="new-update-btn">
            <Plus className="w-4 h-4 mr-2" />
            Nova atualização
          </Button>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-verde-600"></div>
        </div>
      ) : updates.length === 0 ? (
        <div className="text-center py-8 text-gray-500 dark:text-gray-400" data-testid="updates-empty">
          <Megaphone className="w-12 h-12 text-gray-300 mx-auto mb-2" />
          <p>Nenhuma atualização publicada ainda.</p>
          {isAuthor && (
            <p className="text-sm mt-2">Compartilhe novidades com seus apoiadores!</p>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {updates.map((u) => (
            <UpdateCard
              key={u.id}
              update={u}
              isAuthor={isAuthor}
              onEdit={handleEdit}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      <UpdateForm
        open={showForm}
        onOpenChange={(v) => {
          setShowForm(v);
          if (!v) setEditing(null);
        }}
        onSubmit={handleCreate}
        initial={editing}
        loading={submitting}
      />
    </div>
  );
};

export default CampaignUpdates;
