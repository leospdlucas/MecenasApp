import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Label } from '../components/ui/label';
import { 
  Heart, DollarSign, TrendingUp, Award, Calendar, ArrowLeft,
  Book, Music, Palette, Theater, Film, Star, Sparkles
} from 'lucide-react';
import { toast } from 'sonner';
import { sponsorsAPI, categoriesAPI, usersAPI } from '../api/mecenas';

const CATEGORY_ICONS = {
  VISUAL: Palette,
  PERFORMANCE: Theater,
  NARRATIVA: Book,
  AUDIOVISUAL: Film,
};

const REPUTATION_COLORS = {
  standard: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200',
  bronze: 'bg-amber-100 dark:bg-amber-900 text-amber-700 dark:text-amber-200',
  silver: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200',
  gold: 'bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-200',
  diamond: 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-200',
};

const REPUTATION_ICONS = {
  standard: null,
  bronze: '🥉',
  silver: '🥈',
  gold: '🥇',
  diamond: '💎',
};

const SponsorDashboard = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [loading, setLoading] = useState(true);
  const [dashboardData, setDashboardData] = useState(null);
  const [categories, setCategories] = useState({});
  const [saving, setSaving] = useState(false);
  const [selectedCategories, setSelectedCategories] = useState([]);

  const loadDashboard = useCallback(async () => {
    try {
      const response = await sponsorsAPI.getDashboard();
      setDashboardData(response.data);
      if (response.data.preferences?.favorite_categories) {
        setSelectedCategories(response.data.preferences.favorite_categories);
      }
    } catch (error) {
      console.error('Erro ao carregar dashboard:', error);
      // Se não for sponsor, mostrar opção de upgrade
      if (error.response?.status === 403) {
        setDashboardData({ needsUpgrade: true });
      }
    } finally {
      setLoading(false);
    }
  }, []);

  const loadCategories = useCallback(async () => {
    try {
      const response = await categoriesAPI.list();
      setCategories(response.data.categories || {});
    } catch (error) {
      console.error('Erro ao carregar categorias:', error);
    }
  }, []);

  useEffect(() => {
    if (user) {
      loadDashboard();
      loadCategories();
    }
  }, [user, loadDashboard, loadCategories]);

  const handleUpgradeToSponsor = async () => {
    setSaving(true);
    try {
      await usersAPI.upgradeRole('SPONSOR');
      toast.success('Você agora é um Patrocinador!');
      await loadDashboard();
    } catch (error) {
      console.error('Erro ao fazer upgrade:', error);
      toast.error(error.response?.data?.detail || 'Erro ao fazer upgrade');
    } finally {
      setSaving(false);
    }
  };

  const handleSavePreferences = async () => {
    setSaving(true);
    try {
      await sponsorsAPI.setPreferences({
        favorite_categories: selectedCategories,
        notification_prefs: { email: true, push: true }
      });
      toast.success('Preferências salvas!');
    } catch (error) {
      console.error('Erro ao salvar preferências:', error);
      toast.error('Erro ao salvar preferências');
    } finally {
      setSaving(false);
    }
  };

  const toggleCategory = (categoryId) => {
    setSelectedCategories(prev =>
      prev.includes(categoryId)
        ? prev.filter(c => c !== categoryId)
        : [...prev, categoryId]
    );
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('pt-BR');
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  // Show upgrade option if not a sponsor
  if (dashboardData?.needsUpgrade) {
    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>

        <Card className="text-center py-12">
          <CardContent className="space-y-6">
            <div className="w-20 h-20 mx-auto bg-gradient-to-br from-verde-600 to-verde-400 rounded-full flex items-center justify-center">
              <Heart className="w-10 h-10 text-white" />
            </div>
            <div>
              <h2 className="text-3xl font-bold mb-2">Torne-se um Patrocinador</h2>
              <p className="text-gray-600 dark:text-gray-300 max-w-md mx-auto">
                Como patrocinador, você terá acesso a estatísticas detalhadas, 
                recompensas exclusivas e reconhecimento especial na plataforma.
              </p>
            </div>
            <div className="flex flex-col space-y-4 max-w-sm mx-auto">
              <div className="flex items-center space-x-3 text-left">
                <Star className="w-5 h-5 text-yellow-500" />
                <span>Sistema de reputação (Bronze → Diamond)</span>
              </div>
              <div className="flex items-center space-x-3 text-left">
                <TrendingUp className="w-5 h-5 text-green-500" />
                <span>Dashboard com histórico de doações</span>
              </div>
              <div className="flex items-center space-x-3 text-left">
                <Sparkles className="w-5 h-5 text-verde-500" />
                <span>Recomendações personalizadas</span>
              </div>
            </div>
            <Button 
              onClick={handleUpgradeToSponsor}
              disabled={saving}
              className="bg-gradient-to-r from-verde-700 to-verde-500 hover:from-verde-700 hover:to-pink-700"
              size="lg"
            >
              {saving ? 'Processando...' : 'Tornar-me Patrocinador'}
            </Button>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              * Requer verificação KYC completa
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const stats = dashboardData?.stats || {};
  const recentDonations = dashboardData?.recent_donations || [];

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Button variant="ghost" onClick={() => navigate(-1)}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            Voltar
          </Button>
          <div>
            <h1 className="text-3xl font-bold">Dashboard do Patrocinador</h1>
            <p className="text-gray-600 dark:text-gray-300">Acompanhe suas contribuições e impacto</p>
          </div>
        </div>
        <Badge className={`${REPUTATION_COLORS[stats.reputation_level]} text-lg px-4 py-2`}>
          {REPUTATION_ICONS[stats.reputation_level]} {stats.reputation_level?.toUpperCase()}
        </Badge>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Doado</CardTitle>
            <DollarSign className="h-4 w-4 text-green-600 dark:text-green-300" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600 dark:text-green-300">
              {formatCurrency(stats.total_donated_brl || 0)}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Doações Realizadas</CardTitle>
            <Heart className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total_pledges || 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Campanhas Financiadas</CardTitle>
            <Award className="h-4 w-4 text-yellow-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.campaigns_funded || 0}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pendentes</CardTitle>
            <Calendar className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.pending_pledges || 0}</div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="donations" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="donations">Histórico de Doações</TabsTrigger>
          <TabsTrigger value="preferences">Preferências</TabsTrigger>
        </TabsList>

        <TabsContent value="donations" className="space-y-4">
          {recentDonations.length > 0 ? (
            <div className="space-y-4">
              {recentDonations.map((donation) => (
                <Card key={donation.id}>
                  <CardContent className="py-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-4">
                        <div className="w-12 h-12 bg-verde-100 dark:bg-verde-900 rounded-full flex items-center justify-center">
                          <Heart className="w-6 h-6 text-verde-600 dark:text-verde-300" />
                        </div>
                        <div>
                          <p className="font-semibold">
                            {donation.work?.titulo || 'Projeto Cultural'}
                          </p>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            {donation.work?.categoria}
                          </p>
                          <p className="text-xs text-gray-400">
                            {formatDate(donation.created_at)}
                          </p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-lg font-bold text-green-600 dark:text-green-300">
                          {formatCurrency(donation.valor_brl)}
                        </p>
                        <Badge variant={donation.status === 'PAID' ? 'default' : 'secondary'}>
                          {donation.status === 'PAID' ? 'Confirmado' : 'Pendente'}
                        </Badge>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Heart className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma doação ainda</p>
                <p className="text-gray-400 text-sm mt-2">
                  Explore campanhas e apoie projetos culturais!
                </p>
                <Button onClick={() => navigate('/')} className="mt-4">
                  Explorar Campanhas
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="preferences" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Categorias Favoritas</CardTitle>
              <CardDescription>
                Selecione suas categorias preferidas para receber recomendações personalizadas
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {Object.entries(categories).map(([key, cat]) => {
                  const Icon = CATEGORY_ICONS[key] || Book;
                  const isSelected = selectedCategories.includes(key);
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => toggleCategory(key)}
                      className={`p-4 rounded-lg border-2 transition-all text-center ${
                        isSelected
                          ? 'border-verde-600 bg-verde-50 dark:bg-verde-950 text-verde-600 dark:text-verde-300'
                          : 'border-gray-200 dark:border-gray-700 hover:border-verde-300'
                      }`}
                    >
                      <Icon className="w-8 h-8 mx-auto mb-2" />
                      <span className="text-sm font-medium">{cat.name}</span>
                    </button>
                  );
                })}
              </div>
              <Button 
                onClick={handleSavePreferences}
                disabled={saving}
                className="w-full"
              >
                {saving ? 'Salvando...' : 'Salvar Preferências'}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SponsorDashboard;
