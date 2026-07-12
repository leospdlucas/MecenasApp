import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Sparkles, Users, Book, Music, Palette, Theater, Film, ArrowLeft, Heart, Send, Star, Building2 } from 'lucide-react';
import { toast } from 'sonner';
import { matchingAPI, worksAPI } from '../api/mecenas';

const CATEGORIES = [
  { id: 'literatura', label: 'Literatura', icon: Book },
  { id: 'musica', label: 'Música', icon: Music },
  { id: 'artes-visuais', label: 'Artes Visuais', icon: Palette },
  { id: 'teatro', label: 'Teatro', icon: Theater },
  { id: 'audiovisual', label: 'Audiovisual', icon: Film },
];

const REGIONS = [
  { id: 'norte', label: 'Norte' },
  { id: 'nordeste', label: 'Nordeste' },
  { id: 'centro-oeste', label: 'Centro-Oeste' },
  { id: 'sudeste', label: 'Sudeste' },
  { id: 'sul', label: 'Sul' },
];

const Matching = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading, isAuthor, isPartner } = useAuth();
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  // Partner interests
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [selectedRegions, setSelectedRegions] = useState([]);
  const [budgetMin, setBudgetMin] = useState('');
  const [budgetMax, setBudgetMax] = useState('');

  useEffect(() => {
    if (user) loadSuggestions();
  }, [user]);

  const loadSuggestions = async () => {
    try {
      const response = await matchingAPI.getSuggestions();
      setSuggestions(response.data || []);
    } catch (error) {
      console.error('Erro ao carregar sugestões:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveInterests = async () => {
    setSaving(true);
    try {
      await matchingAPI.setPartnerInterests({
        categories: selectedCategories,
        regions: selectedRegions,
        budget_range: budgetMin && budgetMax ? [parseInt(budgetMin) * 100, parseInt(budgetMax) * 100] : []
      });
      toast.success('Interesses salvos com sucesso!');
      await loadSuggestions();
    } catch (error) {
      console.error('Erro ao salvar interesses:', error);
      toast.error('Erro ao salvar interesses');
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

  const toggleRegion = (regionId) => {
    setSelectedRegions(prev =>
      prev.includes(regionId)
        ? prev.filter(r => r !== regionId)
        : [...prev, regionId]
    );
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const getMatchScoreColor = (score) => {
    if (score >= 0.8) return 'bg-green-500';
    if (score >= 0.6) return 'bg-yellow-500';
    return 'bg-orange-500';
  };

  const getReputationBadge = (level) => {
    const badges = {
      standard: { color: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200', icon: null },
      bronze: { color: 'bg-amber-100 dark:bg-amber-900 text-amber-700 dark:text-amber-200', icon: '🥉' },
      silver: { color: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200', icon: '🥈' },
      gold: { color: 'bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-200', icon: '🥇' },
      diamond: { color: 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-200', icon: '💎' },
    };
    return badges[level] || badges.standard;
  };

  // Show loading while auth is checking
  if (authLoading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  if (!user) return null;

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div>
          <h1 className="text-3xl font-bold flex items-center">
            <Sparkles className="w-8 h-8 mr-2 text-verde-600 dark:text-verde-300" />
            Matching
          </h1>
          <p className="text-gray-600 dark:text-gray-300">Encontre as melhores conexões para seus projetos</p>
        </div>
      </div>

      <Tabs defaultValue="suggestions" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="suggestions">Sugestões para Você</TabsTrigger>
          <TabsTrigger value="preferences">
            {isPartner && isPartner() ? 'Meus Interesses' : 'Preferências da Obra'}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="suggestions" className="space-y-4">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
            </div>
          ) : suggestions.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {suggestions.map((suggestion) => (
                <Card key={suggestion.work?.id || suggestion.partner?.id || suggestion.sponsor?.id} className="overflow-hidden hover:shadow-lg transition-shadow">
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start">
                      <div className="flex items-center space-x-3">
                        <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                          suggestion.type === 'work' ? 'bg-verde-100 dark:bg-verde-900' : 'bg-blue-100 dark:bg-blue-900'
                        }`}>
                          {suggestion.type === 'work' ? (
                            <Book className="w-6 h-6 text-verde-600 dark:text-verde-300" />
                          ) : (
                            <Building2 className="w-6 h-6 text-blue-600 dark:text-blue-300" />
                          )}
                        </div>
                        <div>
                          <CardTitle className="text-lg">
                            {suggestion.type === 'work' 
                              ? suggestion.work?.titulo 
                              : suggestion.partner?.company_name || suggestion.partner?.email
                            }
                          </CardTitle>
                          <CardDescription>
                            {suggestion.type === 'work' 
                              ? suggestion.work?.categoria
                              : 'Parceiro'
                            }
                          </CardDescription>
                        </div>
                      </div>
                      <div className="flex items-center space-x-2">
                        <div className={`w-3 h-3 rounded-full ${getMatchScoreColor(suggestion.match_score)}`}></div>
                        <span className="text-sm font-medium">
                          {Math.round(suggestion.match_score * 100)}%
                        </span>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {suggestion.type === 'work' && suggestion.work && (
                      <p className="text-sm text-gray-600 dark:text-gray-300 line-clamp-2">
                        {suggestion.work.descricao}
                      </p>
                    )}
                    
                    {suggestion.type === 'partner' && suggestion.partner && (
                      <div className="flex items-center space-x-2">
                        {(() => {
                          const badge = getReputationBadge(suggestion.partner.reputation_level);
                          return (
                            <Badge className={badge.color}>
                              {badge.icon} {suggestion.partner.reputation_level}
                            </Badge>
                          );
                        })()}
                      </div>
                    )}
                    
                    <div className="flex items-center text-sm text-gray-500 dark:text-gray-400">
                      <Star className="w-4 h-4 mr-1 text-yellow-500" />
                      {suggestion.reason}
                    </div>
                    
                    <div className="flex space-x-2">
                      {suggestion.type === 'work' ? (
                        <>
                          <Button 
                            variant="outline" 
                            className="flex-1"
                            onClick={() => navigate(`/works/${suggestion.work?.id}`)}
                          >
                            Ver Obra
                          </Button>
                          <Button 
                            className="flex-1 bg-verde-600 hover:bg-verde-700"
                            onClick={() => navigate('/partner/dashboard')}
                          >
                            <Send className="w-4 h-4 mr-2" />
                            Fazer Oferta
                          </Button>
                        </>
                      ) : (
                        <>
                          <Button 
                            variant="outline" 
                            className="flex-1"
                            onClick={() => navigate(`/chat`)}
                          >
                            Iniciar Conversa
                          </Button>
                          <Button 
                            className="flex-1 bg-verde-600 hover:bg-verde-700"
                          >
                            <Heart className="w-4 h-4 mr-2" />
                            Conectar
                          </Button>
                        </>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Sparkles className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma sugestão no momento</p>
                <p className="text-gray-400 text-sm mt-2">
                  {isPartner && isPartner() 
                    ? 'Configure seus interesses para receber sugestões de obras'
                    : 'Configure as preferências das suas obras para encontrar parceiros'
                  }
                </p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="preferences" className="space-y-6">
          {isPartner && isPartner() ? (
            <Card>
              <CardHeader>
                <CardTitle>Configurar Interesses</CardTitle>
                <CardDescription>
                  Defina suas áreas de interesse para receber sugestões de obras relevantes
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="space-y-3">
                  <Label className="text-base font-semibold">Categorias de Interesse</Label>
                  <div className="flex flex-wrap gap-2">
                    {CATEGORIES.map((cat) => {
                      const Icon = cat.icon;
                      const isSelected = selectedCategories.includes(cat.id);
                      return (
                        <Button
                          key={cat.id}
                          variant={isSelected ? 'default' : 'outline'}
                          onClick={() => toggleCategory(cat.id)}
                          className={isSelected ? 'bg-verde-600 hover:bg-verde-700' : ''}
                        >
                          <Icon className="w-4 h-4 mr-2" />
                          {cat.label}
                        </Button>
                      );
                    })}
                  </div>
                </div>

                <div className="space-y-3">
                  <Label className="text-base font-semibold">Regiões de Interesse</Label>
                  <div className="flex flex-wrap gap-2">
                    {REGIONS.map((region) => {
                      const isSelected = selectedRegions.includes(region.id);
                      return (
                        <Button
                          key={region.id}
                          variant={isSelected ? 'default' : 'outline'}
                          onClick={() => toggleRegion(region.id)}
                          className={isSelected ? 'bg-blue-600 hover:bg-blue-700' : ''}
                        >
                          {region.label}
                        </Button>
                      );
                    })}
                  </div>
                </div>

                <div className="space-y-3">
                  <Label className="text-base font-semibold">Faixa de Orçamento (R$)</Label>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label className="text-sm text-gray-500 dark:text-gray-400">Mínimo</Label>
                      <Input
                        type="number"
                        placeholder="10.000"
                        value={budgetMin}
                        onChange={(e) => setBudgetMin(e.target.value)}
                      />
                    </div>
                    <div>
                      <Label className="text-sm text-gray-500 dark:text-gray-400">Máximo</Label>
                      <Input
                        type="number"
                        placeholder="100.000"
                        value={budgetMax}
                        onChange={(e) => setBudgetMax(e.target.value)}
                      />
                    </div>
                  </div>
                </div>

                <Button 
                  onClick={handleSaveInterests}
                  disabled={saving}
                  className="w-full bg-gradient-to-r from-verde-700 to-verde-600"
                >
                  {saving ? 'Salvando...' : 'Salvar Interesses'}
                </Button>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>Preferências de Matching</CardTitle>
                <CardDescription>
                  As preferências de matching são configuradas em cada obra individualmente.
                  Acesse o dashboard do autor para gerenciar.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Button onClick={() => navigate('/author/dashboard')}>
                  Ir para Dashboard
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Matching;
