import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { 
  PlusCircle, Eye, TrendingUp, Users, DollarSign, FileText, 
  CheckCircle, XCircle, BarChart3, Gift, Settings, Upload
} from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import AuthorMetrics from '../components/AuthorMetrics';
import PerksManager from '../components/PerksManager';
import DemoUpload from '../components/DemoUpload';

const AuthorDashboard = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading, isAuthor } = useAuth();
  const [works, setWorks] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [offers, setOffers] = useState([]);
  const [demos, setDemos] = useState({});
  const [loading, setLoading] = useState(true);
  const [selectedCampaignId, setSelectedCampaignId] = useState(null);
  const [selectedWorkForDemo, setSelectedWorkForDemo] = useState(null);

  useEffect(() => {
    // Wait for auth to finish loading
    if (authLoading) return;
    
    // If no user after loading is complete, redirect
    if (!user) {
      toast.error('Faça login para acessar');
      navigate('/');
      return;
    }
    
    // Check if user is author
    const userIsAuthor = user.role === 'AUTHOR' || (user.roles && user.roles.includes('AUTHOR'));
    if (!userIsAuthor) {
      toast.error('Acesso negado - apenas autores');
      navigate('/');
      return;
    }
    
    loadDashboardData();
  }, [user, authLoading, navigate]);

  const loadDashboardData = async () => {
    try {
      // Carregar obras do autor
      const worksRes = await api.get('/works');
      const authorWorks = worksRes.data.filter(w => w.author_id === user?.id) || [];
      setWorks(authorWorks);

      // Carregar campanhas
      const campaignsRes = await api.get('/campaigns');
      const workIds = authorWorks.map(w => w.id);
      const authorCampaigns = campaignsRes.data.filter(c => workIds.includes(c.work_id)) || [];
      setCampaigns(authorCampaigns);

      if (authorCampaigns.length > 0) {
        setSelectedCampaignId(authorCampaigns[0].id);
      }

      if (authorWorks.length > 0) {
        setSelectedWorkForDemo(authorWorks[0].id);
        // Carregar demos de todas as obras
        const demosMap = {};
        for (const work of authorWorks) {
          try {
            const demosRes = await api.get(`/works/${work.id}/demos`);
            demosMap[work.id] = demosRes.data || [];
          } catch (error) {
            demosMap[work.id] = [];
          }
        }
        setDemos(demosMap);
      }

      // Carregar ofertas (mock por enquanto)
      setOffers([]);
    } catch (error) {
      console.error('Erro ao carregar dados:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const getProgress = (campaign) => {
    if (!campaign.meta_brl) return 0;
    return Math.min(100, Math.round((campaign.raised_brl / campaign.meta_brl) * 100));
  };

  const handleAcceptOffer = async (offerId) => {
    try {
      await api.post(`/offers/${offerId}/accept`);
      toast.success('Oferta aceita!');
      loadDashboardData();
    } catch (error) {
      toast.error('Erro ao aceitar oferta');
    }
  };

  const handleRejectOffer = async (offerId) => {
    try {
      await api.post(`/offers/${offerId}/reject`);
      toast.info('Oferta rejeitada');
      loadDashboardData();
    } catch (error) {
      toast.error('Erro ao rejeitar oferta');
    }
  };

  const handleDemoUploaded = async (uploadedDemo) => {
    // Recarregar demos da obra
    if (selectedWorkForDemo) {
      try {
        const demosRes = await api.get(`/works/${selectedWorkForDemo}/demos`);
        setDemos(prev => ({
          ...prev,
          [selectedWorkForDemo]: demosRes.data || []
        }));
      } catch (error) {
        console.error('Erro ao recarregar demos:', error);
      }
    }
  };

  const handleDeleteDemo = async (demoId) => {
    try {
      await api.delete(`/demos/${demoId}`);
      toast.success('Demo removido com sucesso');
      handleDemoUploaded();
    } catch (error) {
      toast.error('Erro ao remover demo');
    }
  };

  if (authLoading || loading) {
    return (
      <div className="max-w-7xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
      </div>
    );
  }

  // Calcular totais
  const totalRaised = campaigns.reduce((sum, c) => sum + (c.raised_brl || 0), 0);
  const activeCampaigns = campaigns.filter(c => c.status === 'ACTIVE').length;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Dashboard do Autor</h1>
          <p className="text-gray-600 mt-1">Gerencie suas obras e acompanhe o progresso</p>
        </div>
        <Button
          onClick={() => navigate('/create-work')}
          className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
          data-testid="create-work-btn"
        >
          <PlusCircle className="w-4 h-4 mr-2" />
          Nova Obra
        </Button>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-gradient-to-br from-green-50 to-green-100 border-green-200">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-green-700">Total Arrecadado</CardTitle>
            <DollarSign className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-700">{formatCurrency(totalRaised)}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Obras Publicadas</CardTitle>
            <FileText className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{works.length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Campanhas Ativas</CardTitle>
            <TrendingUp className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{activeCampaigns}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ofertas Pendentes</CardTitle>
            <Gift className="h-4 w-4 text-orange-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{offers.filter(o => o.status === 'SENT').length}</div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="metrics" className="w-full">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="metrics">
            <BarChart3 className="w-4 h-4 mr-2" />
            Métricas
          </TabsTrigger>
          <TabsTrigger value="works">
            <FileText className="w-4 h-4 mr-2" />
            Minhas Obras
          </TabsTrigger>
          <TabsTrigger value="demos">
            <Upload className="w-4 h-4 mr-2" />
            Demos
          </TabsTrigger>
          <TabsTrigger value="perks">
            <Gift className="w-4 h-4 mr-2" />
            Recompensas
          </TabsTrigger>
          <TabsTrigger value="offers">
            <TrendingUp className="w-4 h-4 mr-2" />
            Ofertas
          </TabsTrigger>
        </TabsList>

        {/* Metrics Tab */}
        <TabsContent value="metrics">
          <AuthorMetrics />
        </TabsContent>

        {/* Works Tab */}
        <TabsContent value="works" className="space-y-4">
          {works.length > 0 ? (
            <div className="grid gap-4">
              {works.map((work) => {
                const campaign = campaigns.find(c => c.work_id === work.id);
                const progress = campaign ? getProgress(campaign) : 0;
                
                return (
                  <Card key={work.id}>
                    <CardContent className="py-4">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center space-x-2">
                            <h3 className="font-semibold text-lg">{work.titulo}</h3>
                            <Badge variant={work.status === 'ACTIVE' ? 'default' : 'secondary'}>
                              {work.status}
                            </Badge>
                          </div>
                          <p className="text-sm text-gray-500 mt-1">
                            {work.categoria} {work.subcategoria && `• ${work.subcategoria}`}
                          </p>
                          
                          {campaign && (
                            <div className="mt-4 space-y-2">
                              <div className="flex justify-between text-sm">
                                <span className="text-gray-500">Progresso da Campanha</span>
                                <span className="font-medium">{progress}%</span>
                              </div>
                              <div className="w-full bg-gray-200 rounded-full h-2">
                                <div
                                  className="bg-gradient-to-r from-purple-600 to-blue-600 h-2 rounded-full transition-all"
                                  style={{ width: `${progress}%` }}
                                />
                              </div>
                              <div className="flex justify-between text-sm">
                                <span className="text-green-600 font-medium">
                                  {formatCurrency(campaign.raised_brl || 0)} arrecadado
                                </span>
                                <span className="text-gray-500">
                                  Meta: {formatCurrency(campaign.meta_brl)}
                                </span>
                              </div>
                            </div>
                          )}
                        </div>
                        <div className="flex space-x-2 ml-4">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => navigate(`/works/${work.id}`)}
                          >
                            <Eye className="w-4 h-4 mr-2" />
                            Ver
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <FileText className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhuma obra publicada</p>
                <p className="text-gray-400 text-sm mt-2">Crie sua primeira obra para começar</p>
                <Button onClick={() => navigate('/create-work')} className="mt-4">
                  <PlusCircle className="w-4 h-4 mr-2" />
                  Criar Obra
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Demos Tab */}
        <TabsContent value="demos" className="space-y-4">
          {works.length > 0 ? (
            <>
              {works.length > 1 && (
                <div className="flex flex-wrap gap-2 mb-4">
                  {works.map((work) => (
                    <Button
                      key={work.id}
                      variant={selectedWorkForDemo === work.id ? 'default' : 'outline'}
                      size="sm"
                      onClick={() => setSelectedWorkForDemo(work.id)}
                    >
                      {work.titulo}
                    </Button>
                  ))}
                </div>
              )}
              
              {selectedWorkForDemo && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Upload Section */}
                  <DemoUpload 
                    workId={selectedWorkForDemo} 
                    onUploadComplete={handleDemoUploaded}
                  />
                  
                  {/* Existing Demos */}
                  <Card>
                    <CardHeader>
                      <CardTitle>Demos Enviados</CardTitle>
                      <CardDescription>
                        {demos[selectedWorkForDemo]?.length || 0} demo(s) para esta obra
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      {demos[selectedWorkForDemo]?.length > 0 ? (
                        <div className="space-y-3">
                          {demos[selectedWorkForDemo].map((demo) => (
                            <div 
                              key={demo.id} 
                              className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                            >
                              <div className="flex items-center space-x-3">
                                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                                  demo.file_type === 'pdf' ? 'bg-red-100 text-red-600' :
                                  demo.file_type === 'image' ? 'bg-blue-100 text-blue-600' :
                                  demo.file_type === 'audio' ? 'bg-green-100 text-green-600' :
                                  demo.file_type === 'video' ? 'bg-purple-100 text-purple-600' :
                                  'bg-gray-100 text-gray-600'
                                }`}>
                                  {demo.file_type === 'pdf' ? '📄' :
                                   demo.file_type === 'image' ? '🖼️' :
                                   demo.file_type === 'audio' ? '🎵' :
                                   demo.file_type === 'video' ? '🎬' : '📁'}
                                </div>
                                <div>
                                  <p className="font-medium text-sm truncate max-w-[200px]">
                                    {demo.file_name}
                                  </p>
                                  <div className="flex items-center space-x-2 text-xs text-gray-500">
                                    <span>{demo.file_type}</span>
                                    <span>•</span>
                                    <span>{(demo.file_size / 1024 / 1024).toFixed(2)} MB</span>
                                    <span>•</span>
                                    <Badge variant={demo.is_public ? 'default' : 'secondary'} className="text-xs">
                                      {demo.is_public ? 'Público' : 'Privado'}
                                    </Badge>
                                  </div>
                                </div>
                              </div>
                              <div className="flex space-x-2">
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() => navigate(`/works/${selectedWorkForDemo}`)}
                                >
                                  <Eye className="w-4 h-4" />
                                </Button>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-center py-8 text-gray-500">
                          <Upload className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                          <p>Nenhum demo enviado para esta obra</p>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </div>
              )}
            </>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Upload className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhuma obra para adicionar demos</p>
                <p className="text-gray-400 text-sm mt-2">Crie uma obra primeiro</p>
                <Button onClick={() => navigate('/create-work')} className="mt-4">
                  <PlusCircle className="w-4 h-4 mr-2" />
                  Criar Obra
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Perks Tab */}
        <TabsContent value="perks" className="space-y-4">
          {campaigns.length > 0 ? (
            <>
              {campaigns.length > 1 && (
                <div className="flex space-x-2 mb-4">
                  {campaigns.map((campaign) => {
                    const work = works.find(w => w.id === campaign.work_id);
                    return (
                      <Button
                        key={campaign.id}
                        variant={selectedCampaignId === campaign.id ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => setSelectedCampaignId(campaign.id)}
                      >
                        {work?.titulo || 'Campanha'}
                      </Button>
                    );
                  })}
                </div>
              )}
              
              {selectedCampaignId && (
                <PerksManager
                  campaignId={selectedCampaignId}
                  initialPerks={campaigns.find(c => c.id === selectedCampaignId)?.perks || []}
                  onUpdate={(newPerks) => {
                    setCampaigns(prev =>
                      prev.map(c =>
                        c.id === selectedCampaignId ? { ...c, perks: newPerks } : c
                      )
                    );
                  }}
                />
              )}
            </>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Gift className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhuma campanha ativa</p>
                <p className="text-gray-400 text-sm mt-2">
                  Crie uma obra com campanha para configurar recompensas
                </p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Offers Tab */}
        <TabsContent value="offers" className="space-y-4">
          {offers.length > 0 ? (
            <div className="grid gap-4">
              {offers.map((offer) => (
                <Card key={offer.id}>
                  <CardContent className="py-4">
                    <div className="flex justify-between items-center">
                      <div>
                        <h4 className="font-medium">{offer.partner}</h4>
                        <p className="text-sm text-gray-500">Para: {offer.work}</p>
                        <p className="text-lg font-bold text-green-600 mt-1">
                          {formatCurrency(offer.amount)}
                        </p>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Badge variant={offer.status === 'SENT' ? 'secondary' : 'default'}>
                          {offer.status}
                        </Badge>
                        {offer.status === 'SENT' && (
                          <div className="flex space-x-2">
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-green-600 border-green-600"
                              onClick={() => handleAcceptOffer(offer.id)}
                            >
                              <CheckCircle className="w-4 h-4 mr-1" />
                              Aceitar
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-red-600 border-red-600"
                              onClick={() => handleRejectOffer(offer.id)}
                            >
                              <XCircle className="w-4 h-4 mr-1" />
                              Recusar
                            </Button>
                          </div>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <TrendingUp className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhuma oferta recebida</p>
                <p className="text-gray-400 text-sm mt-2">
                  Ofertas de parceiros aparecerão aqui
                </p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default AuthorDashboard;
