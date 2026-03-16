import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  Search, Filter, SlidersHorizontal, X, Book, Music, Palette, Theater, Film,
  TrendingUp, Clock, DollarSign, Users, ChevronDown, ArrowUpDown, Hammer, Monitor, Building2
} from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import FollowButton from '../components/FollowButton';

const CATEGORY_ICONS = {
  ARTES_VISUAIS: Palette,
  ARTES_CENICAS: Theater,
  MUSICA: Music,
  AUDIOVISUAL: Film,
  LITERATURA: Book,
  ARTESANATO: Hammer,
  ARTE_DIGITAL: Monitor,
  PATRIMONIO: Building2,
};

const SORT_OPTIONS = [
  { value: 'recent', label: 'Mais Recentes', icon: Clock },
  { value: 'popular', label: 'Mais Populares', icon: TrendingUp },
  { value: 'ending_soon', label: 'Terminando Logo', icon: Clock },
  { value: 'most_funded', label: 'Mais Financiados', icon: DollarSign },
  { value: 'goal_asc', label: 'Menor Meta', icon: ArrowUpDown },
  { value: 'goal_desc', label: 'Maior Meta', icon: ArrowUpDown },
];

const SearchPage = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  
  const [works, setWorks] = useState([]);
  const [authors, setAuthors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [activeTab, setActiveTab] = useState('works');
  const [total, setTotal] = useState(0);
  
  // Filters state
  const [filters, setFilters] = useState({
    q: searchParams.get('q') || '',
    categoria: searchParams.get('categoria') || '',
    subcategoria: '',
    has_campaign: searchParams.get('has_campaign') === 'true',
    min_progress: '',
    max_progress: '',
    min_goal: '',
    max_goal: '',
    deadline_within_days: '',
    sort: searchParams.get('sort') || 'recent'
  });

  const [categories, setCategories] = useState({});
  const [subcategories, setSubcategories] = useState([]);

  useEffect(() => {
    loadCategories();
  }, []);

  useEffect(() => {
    if (filters.q || filters.categoria || filters.has_campaign) {
      handleSearch();
    }
  }, []);

  useEffect(() => {
    if (filters.categoria) {
      loadSubcategories(filters.categoria);
    } else {
      setSubcategories([]);
    }
  }, [filters.categoria]);

  const loadCategories = async () => {
    try {
      const response = await api.get('/categories');
      setCategories(response.data.categories || {});
    } catch (error) {
      console.error('Erro ao carregar categorias:', error);
    }
  };

  const loadSubcategories = async (cat) => {
    try {
      const response = await api.get(`/categories/${cat}/subcategories`);
      setSubcategories(response.data.subcategories || []);
    } catch (error) {
      console.error('Erro ao carregar subcategorias:', error);
    }
  };

  const handleSearch = async () => {
    setLoading(true);
    try {
      if (activeTab === 'works') {
        const params = new URLSearchParams();
        if (filters.q) params.append('q', filters.q);
        if (filters.categoria) params.append('categoria', filters.categoria);
        if (filters.subcategoria) params.append('subcategoria', filters.subcategoria);
        if (filters.has_campaign) params.append('has_campaign', 'true');
        if (filters.min_progress) params.append('min_progress', filters.min_progress);
        if (filters.max_progress) params.append('max_progress', filters.max_progress);
        if (filters.min_goal) params.append('min_goal', filters.min_goal);
        if (filters.max_goal) params.append('max_goal', filters.max_goal);
        if (filters.deadline_within_days) params.append('deadline_within_days', filters.deadline_within_days);
        params.append('sort', filters.sort);
        params.append('limit', '50');

        const response = await api.get(`/search/works?${params.toString()}`);
        setWorks(response.data.works || []);
        setTotal(response.data.total || 0);
      } else {
        const params = new URLSearchParams();
        if (filters.q) params.append('q', filters.q);
        if (filters.categoria) params.append('categoria', filters.categoria);
        params.append('sort', filters.sort === 'recent' ? 'recent' : 'popular');
        params.append('limit', '50');

        const response = await api.get(`/search/authors?${params.toString()}`);
        setAuthors(response.data.authors || []);
        setTotal(response.data.total || 0);
      }

      // Update URL
      const urlParams = new URLSearchParams();
      if (filters.q) urlParams.set('q', filters.q);
      if (filters.categoria) urlParams.set('categoria', filters.categoria);
      if (filters.has_campaign) urlParams.set('has_campaign', 'true');
      if (filters.sort !== 'recent') urlParams.set('sort', filters.sort);
      setSearchParams(urlParams);

    } catch (error) {
      console.error('Erro na busca:', error);
      toast.error('Erro ao realizar busca');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const clearFilters = () => {
    setFilters({
      q: '',
      categoria: '',
      subcategoria: '',
      has_campaign: false,
      min_progress: '',
      max_progress: '',
      min_goal: '',
      max_goal: '',
      deadline_within_days: '',
      sort: 'recent'
    });
    setSearchParams({});
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const hasActiveFilters = filters.categoria || filters.has_campaign || filters.min_progress || 
    filters.max_progress || filters.min_goal || filters.max_goal || filters.deadline_within_days;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Search Header */}
      <div className="space-y-4">
        <h1 className="text-3xl font-bold flex items-center">
          <Search className="w-8 h-8 mr-3 text-purple-600" />
          Explorar
        </h1>

        {/* Search Bar */}
        <div className="flex space-x-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <Input
              placeholder="Buscar obras, autores..."
              value={filters.q}
              onChange={(e) => setFilters(prev => ({ ...prev, q: e.target.value }))}
              onKeyPress={handleKeyPress}
              className="pl-10 h-12 text-lg"
            />
          </div>
          <Button
            variant="outline"
            onClick={() => setShowFilters(!showFilters)}
            className={showFilters ? 'bg-purple-50 border-purple-300' : ''}
          >
            <SlidersHorizontal className="w-5 h-5 mr-2" />
            Filtros
            {hasActiveFilters && (
              <Badge className="ml-2 bg-purple-600">!</Badge>
            )}
          </Button>
          <Button onClick={handleSearch} className="bg-purple-600 hover:bg-purple-700 px-8">
            Buscar
          </Button>
        </div>

        {/* Category Quick Filters */}
        <div className="flex flex-wrap gap-2">
          <Button
            variant={!filters.categoria ? 'default' : 'outline'}
            size="sm"
            onClick={() => setFilters(prev => ({ ...prev, categoria: '', subcategoria: '' }))}
          >
            Todas
          </Button>
          {Object.entries(categories).map(([key, cat]) => {
            const Icon = CATEGORY_ICONS[key] || Book;
            return (
              <Button
                key={key}
                variant={filters.categoria === key ? 'default' : 'outline'}
                size="sm"
                onClick={() => setFilters(prev => ({ ...prev, categoria: key, subcategoria: '' }))}
                className={filters.categoria === key ? 'bg-purple-600' : ''}
              >
                <Icon className="w-4 h-4 mr-2" />
                {cat.name}
              </Button>
            );
          })}
        </div>
      </div>

      {/* Advanced Filters Panel */}
      {showFilters && (
        <Card className="border-purple-200 bg-purple-50/50">
          <CardHeader className="pb-2">
            <div className="flex justify-between items-center">
              <CardTitle className="text-lg">Filtros Avançados</CardTitle>
              <Button variant="ghost" size="sm" onClick={clearFilters}>
                <X className="w-4 h-4 mr-2" />
                Limpar
              </Button>
            </div>
          </CardHeader>
          <CardContent className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Subcategoria */}
            {subcategories.length > 0 && (
              <div className="space-y-2">
                <Label>Subcategoria</Label>
                <select
                  value={filters.subcategoria}
                  onChange={(e) => setFilters(prev => ({ ...prev, subcategoria: e.target.value }))}
                  className="w-full px-3 py-2 border rounded-md"
                >
                  <option value="">Todas</option>
                  {subcategories.map((sub) => (
                    <option key={sub} value={sub}>{sub}</option>
                  ))}
                </select>
              </div>
            )}

            {/* Apenas com campanha */}
            <div className="space-y-2">
              <Label>Campanha</Label>
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="has_campaign"
                  checked={filters.has_campaign}
                  onChange={(e) => setFilters(prev => ({ ...prev, has_campaign: e.target.checked }))}
                  className="rounded"
                />
                <label htmlFor="has_campaign" className="text-sm">Apenas com campanha ativa</label>
              </div>
            </div>

            {/* Progresso */}
            <div className="space-y-2">
              <Label>Progresso da Campanha (%)</Label>
              <div className="flex space-x-2">
                <Input
                  type="number"
                  placeholder="Mín"
                  value={filters.min_progress}
                  onChange={(e) => setFilters(prev => ({ ...prev, min_progress: e.target.value }))}
                  min="0"
                  max="100"
                />
                <Input
                  type="number"
                  placeholder="Máx"
                  value={filters.max_progress}
                  onChange={(e) => setFilters(prev => ({ ...prev, max_progress: e.target.value }))}
                  min="0"
                  max="100"
                />
              </div>
            </div>

            {/* Meta */}
            <div className="space-y-2">
              <Label>Meta (R$)</Label>
              <div className="flex space-x-2">
                <Input
                  type="number"
                  placeholder="Mín"
                  value={filters.min_goal}
                  onChange={(e) => setFilters(prev => ({ ...prev, min_goal: e.target.value }))}
                />
                <Input
                  type="number"
                  placeholder="Máx"
                  value={filters.max_goal}
                  onChange={(e) => setFilters(prev => ({ ...prev, max_goal: e.target.value }))}
                />
              </div>
            </div>

            {/* Prazo */}
            <div className="space-y-2">
              <Label>Termina em (dias)</Label>
              <Input
                type="number"
                placeholder="Ex: 7"
                value={filters.deadline_within_days}
                onChange={(e) => setFilters(prev => ({ ...prev, deadline_within_days: e.target.value }))}
                min="1"
              />
            </div>

            {/* Ordenação */}
            <div className="space-y-2">
              <Label>Ordenar por</Label>
              <select
                value={filters.sort}
                onChange={(e) => setFilters(prev => ({ ...prev, sort: e.target.value }))}
                className="w-full px-3 py-2 border rounded-md"
              >
                {SORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={(v) => { setActiveTab(v); setWorks([]); setAuthors([]); }}>
        <TabsList className="grid w-full grid-cols-2 max-w-md">
          <TabsTrigger value="works">Obras</TabsTrigger>
          <TabsTrigger value="authors">Autores</TabsTrigger>
        </TabsList>

        {/* Works Results */}
        <TabsContent value="works" className="space-y-4">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
            </div>
          ) : works.length > 0 ? (
            <>
              <p className="text-sm text-gray-500">{total} resultados encontrados</p>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {works.map((work) => (
                  <Card 
                    key={work.id} 
                    className="cursor-pointer hover:shadow-lg transition-shadow"
                    onClick={() => navigate(`/works/${work.id}`)}
                  >
                    <CardContent className="pt-6">
                      <div className="space-y-3">
                        <div className="flex justify-between items-start">
                          <div>
                            <h3 className="font-semibold text-lg line-clamp-1">{work.titulo}</h3>
                            <p className="text-sm text-gray-500">
                              por {work.author?.name || work.author?.email?.split('@')[0] || 'Autor'}
                            </p>
                          </div>
                          <Badge variant="outline">{work.categoria}</Badge>
                        </div>
                        
                        <p className="text-sm text-gray-600 line-clamp-2">{work.descricao}</p>
                        
                        {work.campaign && (
                          <div className="space-y-2 pt-2 border-t">
                            <div className="flex justify-between text-sm">
                              <span className="text-green-600 font-medium">
                                {formatCurrency(work.campaign.raised_brl || 0)}
                              </span>
                              <span className="text-gray-500">
                                {work.progress}% da meta
                              </span>
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2">
                              <div
                                className="bg-gradient-to-r from-purple-600 to-blue-600 h-2 rounded-full"
                                style={{ width: `${Math.min(work.progress, 100)}%` }}
                              />
                            </div>
                            <div className="flex justify-between text-xs text-gray-500">
                              <span>{work.donations_count} apoiadores</span>
                              <span>Meta: {formatCurrency(work.campaign.meta_brl)}</span>
                            </div>
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </>
          ) : filters.q || hasActiveFilters ? (
            <Card>
              <CardContent className="py-12 text-center">
                <Search className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhuma obra encontrada</p>
                <p className="text-gray-400 text-sm mt-2">Tente ajustar os filtros</p>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Search className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Busque por obras culturais</p>
                <p className="text-gray-400 text-sm mt-2">Use os filtros para encontrar projetos</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Authors Results */}
        <TabsContent value="authors" className="space-y-4">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
            </div>
          ) : authors.length > 0 ? (
            <>
              <p className="text-sm text-gray-500">{total} autores encontrados</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {authors.map((author) => (
                  <Card key={author.id}>
                    <CardContent className="py-4">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center space-x-4">
                          <div className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500 to-blue-500 flex items-center justify-center text-white font-bold text-xl">
                            {(author.name || author.email || 'A')[0].toUpperCase()}
                          </div>
                          <div>
                            <h3 className="font-semibold">{author.name || author.email?.split('@')[0]}</h3>
                            <p className="text-sm text-gray-500">
                              {author.works_count} obras • {author.followers_count} seguidores
                            </p>
                            <p className="text-sm text-green-600">
                              {formatCurrency(author.total_raised_brl)} arrecadado
                            </p>
                          </div>
                        </div>
                        <FollowButton 
                          authorId={author.id} 
                          authorName={author.name}
                          followersCount={author.followers_count}
                        />
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </>
          ) : filters.q ? (
            <Card>
              <CardContent className="py-12 text-center">
                <Users className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Nenhum autor encontrado</p>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <Users className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500 text-lg">Busque por autores</p>
                <p className="text-gray-400 text-sm mt-2">Encontre criadores para seguir</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SearchPage;
