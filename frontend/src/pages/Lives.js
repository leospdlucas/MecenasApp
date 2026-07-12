import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Video, Calendar, Users, ExternalLink, Plus, Clock, ArrowLeft, Play } from 'lucide-react';
import { toast } from 'sonner';
import { livesAPI } from '../api/mecenas';

const Lives = () => {
  const navigate = useNavigate();
  const { user, isAuthor } = useAuth();
  const [lives, setLives] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [creating, setCreating] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    platform: 'youtube',
    link: '',
    scheduled_at: '',
    work_id: ''
  });

  useEffect(() => {
    loadLives();
  }, []);

  const loadLives = async () => {
    try {
      const response = await livesAPI.list(false);
      setLives(response.data || []);
    } catch (error) {
      console.error('Erro ao carregar lives:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateLive = async () => {
    if (!formData.title || !formData.link || !formData.scheduled_at) {
      toast.error('Preencha todos os campos obrigatórios');
      return;
    }

    setCreating(true);
    try {
      await livesAPI.create({
        title: formData.title,
        description: formData.description,
        platform: formData.platform,
        link: formData.link,
        scheduled_at: new Date(formData.scheduled_at).toISOString(),
        work_id: formData.work_id || null
      });
      toast.success('Live criada com sucesso!');
      setShowCreateDialog(false);
      setFormData({
        title: '',
        description: '',
        platform: 'youtube',
        link: '',
        scheduled_at: '',
        work_id: ''
      });
      await loadLives();
    } catch (error) {
      console.error('Erro ao criar live:', error);
      toast.error('Erro ao criar live');
    } finally {
      setCreating(false);
    }
  };

  const handleRegister = async (liveId) => {
    if (!user) {
      toast.error('Faça login para se registrar');
      return;
    }

    try {
      await livesAPI.register(liveId);
      toast.success('Registrado com sucesso!');
      await loadLives();
    } catch (error) {
      console.error('Erro ao registrar:', error);
      toast.error('Erro ao registrar');
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('pt-BR', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const isUpcoming = (dateString) => {
    return new Date(dateString) > new Date();
  };

  const getPlatformIcon = (platform) => {
    switch (platform) {
      case 'youtube':
        return '🔴';
      case 'zoom':
        return '💻';
      case 'meet':
        return '📹';
      default:
        return '🎥';
    }
  };

  const upcomingLives = lives.filter(live => isUpcoming(live.scheduled_at));
  const pastLives = lives.filter(live => !isUpcoming(live.scheduled_at));

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div className="flex items-center space-x-4">
          <Button variant="ghost" onClick={() => navigate(-1)}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            Voltar
          </Button>
          <div>
            <h1 className="text-3xl font-bold">Lives</h1>
            <p className="text-gray-600 dark:text-gray-300">Transmissões ao vivo dos autores</p>
          </div>
        </div>
        {isAuthor && isAuthor() && (
          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button className="bg-gradient-to-r from-verde-700 to-verde-600">
                <Plus className="w-4 h-4 mr-2" />
                Criar Live
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-md">
              <DialogHeader>
                <DialogTitle>Criar Nova Live</DialogTitle>
              </DialogHeader>
              <div className="space-y-4 py-4">
                <div className="space-y-2">
                  <Label htmlFor="title">Título *</Label>
                  <Input
                    id="title"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    placeholder="Ex: Lançamento do novo capítulo"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="description">Descrição</Label>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="Descreva o que acontecerá na live..."
                    rows={3}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="platform">Plataforma</Label>
                  <select
                    id="platform"
                    value={formData.platform}
                    onChange={(e) => setFormData({ ...formData, platform: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md"
                  >
                    <option value="youtube">YouTube</option>
                    <option value="zoom">Zoom</option>
                    <option value="meet">Google Meet</option>
                    <option value="custom">Outro</option>
                  </select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="link">Link da Live *</Label>
                  <Input
                    id="link"
                    value={formData.link}
                    onChange={(e) => setFormData({ ...formData, link: e.target.value })}
                    placeholder="https://..."
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="scheduled_at">Data e Hora *</Label>
                  <Input
                    id="scheduled_at"
                    type="datetime-local"
                    value={formData.scheduled_at}
                    onChange={(e) => setFormData({ ...formData, scheduled_at: e.target.value })}
                  />
                </div>
                <Button
                  onClick={handleCreateLive}
                  disabled={creating}
                  className="w-full"
                >
                  {creating ? 'Criando...' : 'Criar Live'}
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        )}
      </div>

      <Tabs defaultValue="upcoming" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="upcoming">Próximas ({upcomingLives.length})</TabsTrigger>
          <TabsTrigger value="past">Passadas ({pastLives.length})</TabsTrigger>
        </TabsList>

        <TabsContent value="upcoming" className="space-y-4">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
            </div>
          ) : upcomingLives.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {upcomingLives.map((live) => (
                <Card key={live.id} className="overflow-hidden">
                  <div className="h-32 bg-gradient-to-br from-verde-600 to-verde-500 flex items-center justify-center">
                    <span className="text-6xl">{getPlatformIcon(live.platform)}</span>
                  </div>
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg">{live.title}</CardTitle>
                        <CardDescription className="mt-1">{live.description}</CardDescription>
                      </div>
                      <Badge variant="secondary" className="capitalize">
                        {live.platform}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-300">
                      <Calendar className="w-4 h-4 mr-2" />
                      {formatDate(live.scheduled_at)}
                    </div>
                    <div className="flex items-center text-sm text-gray-600 dark:text-gray-300">
                      <Users className="w-4 h-4 mr-2" />
                      {live.attendees?.length || 0} participantes confirmados
                    </div>
                    <div className="flex space-x-2">
                      <Button
                        onClick={() => handleRegister(live.id)}
                        className="flex-1"
                        variant="outline"
                      >
                        <Clock className="w-4 h-4 mr-2" />
                        Lembrar-me
                      </Button>
                      <Button
                        onClick={() => window.open(live.link, '_blank')}
                        className="flex-1 bg-verde-600 hover:bg-verde-700"
                      >
                        <ExternalLink className="w-4 h-4 mr-2" />
                        Acessar
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Video className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma live agendada</p>
                <p className="text-gray-400 text-sm mt-2">Fique ligado para as próximas transmissões!</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="past" className="space-y-4">
          {pastLives.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {pastLives.map((live) => (
                <Card key={live.id} className="opacity-75">
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg">{live.title}</CardTitle>
                        <CardDescription>{live.description}</CardDescription>
                      </div>
                      <Badge variant="outline">Encerrada</Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center text-sm text-gray-500 dark:text-gray-400">
                      <Calendar className="w-4 h-4 mr-2" />
                      {formatDate(live.scheduled_at)}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <p className="text-gray-500 dark:text-gray-400">Nenhuma live anterior</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Lives;
