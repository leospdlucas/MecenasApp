import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { PlusCircle, BarChart3, FileText, Upload, Gift, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import AuthorMetrics from '../components/AuthorMetrics';
import { AuthorStatsCards } from '../components/author/AuthorStatsCards';
import { AuthorWorksTab } from '../components/author/AuthorWorksTab';
import { AuthorDemosTab } from '../components/author/AuthorDemosTab';
import { AuthorPerksTab } from '../components/author/AuthorPerksTab';
import { AuthorOffersTab } from '../components/author/AuthorOffersTab';

const AuthorDashboard = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [works, setWorks] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [offers, setOffers] = useState([]);
  const [demos, setDemos] = useState({});
  const [loading, setLoading] = useState(true);
  const [selectedCampaignId, setSelectedCampaignId] = useState(null);
  const [selectedWorkForDemo, setSelectedWorkForDemo] = useState(null);

  const loadDashboardData = useCallback(async () => {
    try {
      const worksRes = await api.get('/works');
      const authorWorks = worksRes.data.filter((w) => w.author_id === user?.id) || [];
      setWorks(authorWorks);

      const campaignsRes = await api.get('/campaigns');
      const workIds = authorWorks.map((w) => w.id);
      const authorCampaigns = campaignsRes.data.filter((c) => workIds.includes(c.work_id)) || [];
      setCampaigns(authorCampaigns);

      if (authorCampaigns.length > 0) setSelectedCampaignId(authorCampaigns[0].id);

      if (authorWorks.length > 0) {
        setSelectedWorkForDemo(authorWorks[0].id);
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

      setOffers([]);
    } catch (error) {
      console.error('Erro ao carregar dados:', error);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (user) loadDashboardData();
  }, [user, loadDashboardData]);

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

  const handleDemoUploaded = async () => {
    if (!selectedWorkForDemo) return;
    try {
      const demosRes = await api.get(`/works/${selectedWorkForDemo}/demos`);
      setDemos((prev) => ({ ...prev, [selectedWorkForDemo]: demosRes.data || [] }));
    } catch (error) {
      console.error('Erro ao recarregar demos:', error);
    }
  };

  const handleUpdatePerks = (newPerks) => {
    setCampaigns((prev) =>
      prev.map((c) => (c.id === selectedCampaignId ? { ...c, perks: newPerks } : c))
    );
  };

  if (authLoading || loading) {
    return (
      <div className="max-w-7xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  const totalRaised = campaigns.reduce((sum, c) => sum + (c.raised_brl || 0), 0);
  const activeCampaigns = campaigns.filter((c) => c.status === 'ACTIVE').length;
  const pendingOffers = offers.filter((o) => o.status === 'SENT').length;

  return (
    <div className="max-w-7xl mx-auto space-y-6" data-testid="author-dashboard">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Dashboard do Autor</h1>
          <p className="text-gray-600 dark:text-gray-300 mt-1">Gerencie suas obras e acompanhe o progresso</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate('/author/reports')} data-testid="author-reports-btn">
            <BarChart3 className="w-4 h-4 mr-2" />
            Relatórios
          </Button>
          <Button
            onClick={() => navigate('/create-work')}
            className="bg-gradient-to-r from-verde-700 to-verde-600 hover:from-verde-700 hover:to-blue-700"
            data-testid="create-work-btn"
          >
            <PlusCircle className="w-4 h-4 mr-2" />
            Nova Obra
          </Button>
        </div>
      </div>

      <AuthorStatsCards
        totalRaised={totalRaised}
        worksCount={works.length}
        activeCampaigns={activeCampaigns}
        pendingOffers={pendingOffers}
      />

      <Tabs defaultValue="metrics" className="w-full">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="metrics" data-testid="tab-metrics">
            <BarChart3 className="w-4 h-4 mr-2" />
            Métricas
          </TabsTrigger>
          <TabsTrigger value="works" data-testid="tab-works">
            <FileText className="w-4 h-4 mr-2" />
            Minhas Obras
          </TabsTrigger>
          <TabsTrigger value="demos" data-testid="tab-demos">
            <Upload className="w-4 h-4 mr-2" />
            Demos
          </TabsTrigger>
          <TabsTrigger value="perks" data-testid="tab-perks">
            <Gift className="w-4 h-4 mr-2" />
            Recompensas
          </TabsTrigger>
          <TabsTrigger value="offers" data-testid="tab-offers">
            <TrendingUp className="w-4 h-4 mr-2" />
            Ofertas
          </TabsTrigger>
        </TabsList>

        <TabsContent value="metrics">
          <AuthorMetrics />
        </TabsContent>

        <TabsContent value="works" className="space-y-4">
          <AuthorWorksTab works={works} campaigns={campaigns} />
        </TabsContent>

        <TabsContent value="demos" className="space-y-4">
          <AuthorDemosTab
            works={works}
            demos={demos}
            selectedWorkId={selectedWorkForDemo}
            setSelectedWorkId={setSelectedWorkForDemo}
            onUploadComplete={handleDemoUploaded}
          />
        </TabsContent>

        <TabsContent value="perks" className="space-y-4">
          <AuthorPerksTab
            campaigns={campaigns}
            works={works}
            selectedCampaignId={selectedCampaignId}
            setSelectedCampaignId={setSelectedCampaignId}
            onUpdatePerks={handleUpdatePerks}
          />
        </TabsContent>

        <TabsContent value="offers" className="space-y-4">
          <AuthorOffersTab offers={offers} onAccept={handleAcceptOffer} onReject={handleRejectOffer} />
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default AuthorDashboard;
