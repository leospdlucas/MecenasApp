import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Checkbox } from '../components/ui/checkbox';
import { Progress } from '../components/ui/progress';
import { ScrollArea } from '../components/ui/scroll-area';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '../components/ui/collapsible';
import { 
  Search, Filter, X, ChevronDown, ChevronUp, Palette, Theater, Music, Film, 
  Book, Hammer, Monitor, Building2, Calendar, Target, TrendingUp, Clock,
  ArrowUpDown, LayoutGrid, List
} from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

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

const CLASSIFICACAO_LABELS = {
  FORMACAO: { label: "Formação artística", icon: "🎓" },
  PRODUCAO: { label: "Produção artística", icon: "🎭" },
  PRESERVACAO: { label: "Preservação cultural", icon: "🏛️" },
  DIFUSAO: { label: "Difusão cultural", icon: "🌎" }
};

const FacetedSearchPage = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  
  const [loading, setLoading] = useState(true);
  const [works, setWorks] = useState([]);
  const [facets, setFacets] = useState({});
  const [total, setTotal] = useState(0);
  const [viewMode, setViewMode] = useState('grid');
  
  // Filters state
  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '');
  const [selectedCategoria, setSelectedCategoria] = useState(searchParams.get('categoria') || '');
  const [selectedSubcategoria, setSelectedSubcategoria] = useState(searchParams.get('subcategoria') || '');
  const [selectedTipoProjeto, setSelectedTipoProjeto] = useState(searchParams.get('tipo_projeto') || '');
  const [selectedClassificacao, setSelectedClassificacao] = useState(searchParams.get('classificacao') || '');
  const [selectedTags, setSelectedTags] = useState(searchParams.get('tags')?.split(',').filter(Boolean) || []);
  const [selectedFaixaMeta, setSelectedFaixaMeta] = useState(searchParams.get('faixa_meta') || '');
  const [selectedFaixaProgresso, setSelectedFaixaProgresso] = useState(searchParams.get('faixa_progresso') || '');
  const [selectedPrazo, setSelectedPrazo] = useState(searchParams.get('prazo') || '');
  const [sortBy, setSortBy] = useState(searchParams.get('sort') || 'recent');
  
  // Collapsible states
  const [openSections, setOpenSections] = useState({
    categorias: true,
    subcategorias: true,
    tiposProjeto: false,
    classificacao: false,
    tags: true,
    faixaMeta: false,
    faixaProgresso: false,
    prazo: false
  });

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const performSearch = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (searchQuery) params.set('q', searchQuery);
      if (selectedCategoria) params.set('categoria', selectedCategoria);
      if (selectedSubcategoria) params.set('subcategoria', selectedSubcategoria);
      if (selectedTipoProjeto) params.set('tipo_projeto', selectedTipoProjeto);
      if (selectedClassificacao) params.set('classificacao_cultural', selectedClassificacao);
      if (selectedTags.length > 0) params.set('tags', selectedTags.join(','));
      if (selectedFaixaMeta) params.set('faixa_meta', selectedFaixaMeta);
      if (selectedFaixaProgresso) params.set('faixa_progresso', selectedFaixaProgresso);
      if (selectedPrazo) params.set('prazo', selectedPrazo);
      params.set('sort', sortBy);
      params.set('limit', '50');
      
      const response = await api.get(`/search/faceted?${params.toString()}`);
      setWorks(response.data.works || []);
      setFacets(response.data.facets || {});
      setTotal(response.data.total || 0);
      
      // Update URL
      setSearchParams(params);
    } catch (error) {
      console.error('Search error:', error);
      toast.error('Erro ao buscar projetos');
    } finally {
      setLoading(false);
    }
  }, [searchQuery, selectedCategoria, selectedSubcategoria, selectedTipoProjeto, 
      selectedClassificacao, selectedTags, selectedFaixaMeta, selectedFaixaProgresso, 
      selectedPrazo, sortBy, setSearchParams]);

  useEffect(() => {
    performSearch();
  }, [performSearch]);

  const toggleSection = (section) => {
    setOpenSections(prev => ({ ...prev, [section]: !prev[section] }));
  };

  const toggleTag = (tag) => {
    setSelectedTags(prev => 
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    );
  };

  const clearAllFilters = () => {
    setSearchQuery('');
    setSelectedCategoria('');
    setSelectedSubcategoria('');
    setSelectedTipoProjeto('');
    setSelectedClassificacao('');
    setSelectedTags([]);
    setSelectedFaixaMeta('');
    setSelectedFaixaProgresso('');
    setSelectedPrazo('');
  };

  const activeFiltersCount = [
    selectedCategoria, selectedSubcategoria, selectedTipoProjeto,
    selectedClassificacao, selectedFaixaMeta, selectedFaixaProgresso, selectedPrazo
  ].filter(Boolean).length + selectedTags.length;

  const FacetSection = ({ title, section, children, defaultOpen = false }) => (
    <Collapsible open={openSections[section]} onOpenChange={() => toggleSection(section)}>
      <CollapsibleTrigger className="flex items-center justify-between w-full py-2 text-sm font-semibold hover:text-purple-600">
        {title}
        {openSections[section] ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      </CollapsibleTrigger>
      <CollapsibleContent className="pt-2 pb-4">
        {children}
      </CollapsibleContent>
    </Collapsible>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <Input
                placeholder="Buscar projetos culturais..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && performSearch()}
                className="pl-10 pr-4"
              />
            </div>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-3 py-2 border rounded-md text-sm"
            >
              <option value="recent">Mais recentes</option>
              <option value="popular">Mais financiados</option>
              <option value="ending_soon">Terminando em breve</option>
              <option value="most_funded">Maior progresso</option>
              <option value="goal_asc">Menor meta</option>
              <option value="goal_desc">Maior meta</option>
            </select>
            <div className="flex border rounded-md">
              <Button
                variant={viewMode === 'grid' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('grid')}
              >
                <LayoutGrid className="w-4 h-4" />
              </Button>
              <Button
                variant={viewMode === 'list' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('list')}
              >
                <List className="w-4 h-4" />
              </Button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex gap-6">
          {/* Sidebar - Facets */}
          <div className="w-72 flex-shrink-0">
            <Card className="sticky top-24">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center">
                    <Filter className="w-5 h-5 mr-2" />
                    Filtros
                  </CardTitle>
                  {activeFiltersCount > 0 && (
                    <Button variant="ghost" size="sm" onClick={clearAllFilters}>
                      Limpar ({activeFiltersCount})
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[calc(100vh-220px)]">
                  <div className="space-y-1 pr-4">
                    {/* Categorias */}
                    <FacetSection title="Categorias" section="categorias">
                      <div className="space-y-1">
                        {Object.entries(facets.categorias || {}).map(([key, data]) => {
                          const Icon = CATEGORY_ICONS[key] || Palette;
                          const isSelected = selectedCategoria === key;
                          return (
                            <button
                              key={key}
                              onClick={() => {
                                setSelectedCategoria(isSelected ? '' : key);
                                setSelectedSubcategoria('');
                                setSelectedTipoProjeto('');
                              }}
                              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                isSelected ? 'bg-purple-100 text-purple-700' : ''
                              }`}
                            >
                              <span className="flex items-center">
                                <Icon className="w-4 h-4 mr-2" />
                                {data.name}
                              </span>
                              <Badge variant="secondary" className="text-xs">
                                {data.count}
                              </Badge>
                            </button>
                          );
                        })}
                      </div>
                    </FacetSection>

                    {/* Subcategorias */}
                    {selectedCategoria && Object.keys(facets.subcategorias || {}).length > 0 && (
                      <FacetSection title="Subcategorias" section="subcategorias">
                        <div className="space-y-1">
                          {Object.entries(facets.subcategorias || {}).map(([key, data]) => {
                            const isSelected = selectedSubcategoria === key;
                            return (
                              <button
                                key={key}
                                onClick={() => setSelectedSubcategoria(isSelected ? '' : key)}
                                className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                  isSelected ? 'bg-purple-100 text-purple-700' : ''
                                }`}
                              >
                                <span>{data.name}</span>
                                <Badge variant="secondary" className="text-xs">
                                  {data.count}
                                </Badge>
                              </button>
                            );
                          })}
                        </div>
                      </FacetSection>
                    )}

                    {/* Tipos de Projeto */}
                    {selectedCategoria && Object.keys(facets.tipos_projeto || {}).length > 0 && (
                      <FacetSection title="Tipo de Projeto" section="tiposProjeto">
                        <div className="space-y-1">
                          {Object.entries(facets.tipos_projeto || {}).map(([tipo, count]) => {
                            const isSelected = selectedTipoProjeto === tipo;
                            return (
                              <button
                                key={tipo}
                                onClick={() => setSelectedTipoProjeto(isSelected ? '' : tipo)}
                                className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                  isSelected ? 'bg-purple-100 text-purple-700' : ''
                                }`}
                              >
                                <span>{tipo}</span>
                                <Badge variant="secondary" className="text-xs">
                                  {count}
                                </Badge>
                              </button>
                            );
                          })}
                        </div>
                      </FacetSection>
                    )}

                    {/* Classificação Cultural */}
                    <FacetSection title="Classificação Cultural" section="classificacao">
                      <div className="space-y-1">
                        {Object.entries(facets.classificacao_cultural || {}).map(([key, count]) => {
                          if (count === 0) return null;
                          const isSelected = selectedClassificacao === key;
                          const info = CLASSIFICACAO_LABELS[key];
                          return (
                            <button
                              key={key}
                              onClick={() => setSelectedClassificacao(isSelected ? '' : key)}
                              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                isSelected ? 'bg-purple-100 text-purple-700' : ''
                              }`}
                            >
                              <span>{info?.icon} {info?.label}</span>
                              <Badge variant="secondary" className="text-xs">
                                {count}
                              </Badge>
                            </button>
                          );
                        })}
                      </div>
                    </FacetSection>

                    {/* Tags */}
                    <FacetSection title="Tags Culturais" section="tags">
                      <div className="flex flex-wrap gap-1">
                        {Object.entries(facets.tags || {}).slice(0, 20).map(([tag, count]) => {
                          const isSelected = selectedTags.includes(tag);
                          return (
                            <Badge
                              key={tag}
                              variant={isSelected ? 'default' : 'outline'}
                              className={`cursor-pointer text-xs ${
                                isSelected ? 'bg-purple-600' : 'hover:bg-purple-50'
                              }`}
                              onClick={() => toggleTag(tag)}
                            >
                              {tag} ({count})
                            </Badge>
                          );
                        })}
                      </div>
                    </FacetSection>

                    {/* Faixa de Meta */}
                    <FacetSection title="Faixa de Meta" section="faixaMeta">
                      <div className="space-y-1">
                        {Object.entries(facets.faixa_meta || {}).map(([key, data]) => {
                          const isSelected = selectedFaixaMeta === key;
                          return (
                            <button
                              key={key}
                              onClick={() => setSelectedFaixaMeta(isSelected ? '' : key)}
                              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                isSelected ? 'bg-purple-100 text-purple-700' : ''
                              }`}
                            >
                              <span>{data.label}</span>
                              <Badge variant="secondary" className="text-xs">
                                {data.count}
                              </Badge>
                            </button>
                          );
                        })}
                      </div>
                    </FacetSection>

                    {/* Faixa de Progresso */}
                    <FacetSection title="Progresso" section="faixaProgresso">
                      <div className="space-y-1">
                        {Object.entries(facets.faixa_progresso || {}).map(([key, data]) => {
                          const isSelected = selectedFaixaProgresso === key;
                          return (
                            <button
                              key={key}
                              onClick={() => setSelectedFaixaProgresso(isSelected ? '' : key)}
                              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                isSelected ? 'bg-purple-100 text-purple-700' : ''
                              }`}
                            >
                              <span>{data.label}</span>
                              <Badge variant="secondary" className="text-xs">
                                {data.count}
                              </Badge>
                            </button>
                          );
                        })}
                      </div>
                    </FacetSection>

                    {/* Prazo */}
                    <FacetSection title="Prazo" section="prazo">
                      <div className="space-y-1">
                        {Object.entries(facets.prazo || {}).map(([key, data]) => {
                          const isSelected = selectedPrazo === key;
                          return (
                            <button
                              key={key}
                              onClick={() => setSelectedPrazo(isSelected ? '' : key)}
                              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-purple-50 ${
                                isSelected ? 'bg-purple-100 text-purple-700' : ''
                              }`}
                            >
                              <span className="flex items-center">
                                <Clock className="w-3 h-3 mr-1" />
                                {data.label}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    </FacetSection>
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>
          </div>

          {/* Main Content - Results */}
          <div className="flex-1">
            {/* Results header */}
            <div className="flex items-center justify-between mb-4">
              <p className="text-gray-600">
                <span className="font-semibold text-gray-900">{total}</span> projeto(s) encontrado(s)
              </p>
              
              {/* Active filters */}
              {activeFiltersCount > 0 && (
                <div className="flex flex-wrap gap-2">
                  {selectedCategoria && (
                    <Badge variant="secondary" className="flex items-center gap-1">
                      {facets.categorias?.[selectedCategoria]?.name}
                      <X className="w-3 h-3 cursor-pointer" onClick={() => setSelectedCategoria('')} />
                    </Badge>
                  )}
                  {selectedTags.map(tag => (
                    <Badge key={tag} variant="secondary" className="flex items-center gap-1">
                      {tag}
                      <X className="w-3 h-3 cursor-pointer" onClick={() => toggleTag(tag)} />
                    </Badge>
                  ))}
                </div>
              )}
            </div>

            {/* Loading */}
            {loading ? (
              <div className="flex justify-center py-20">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
              </div>
            ) : works.length === 0 ? (
              <Card>
                <CardContent className="py-16 text-center">
                  <Search className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                  <h3 className="text-xl font-semibold text-gray-700 mb-2">Nenhum projeto encontrado</h3>
                  <p className="text-gray-500 mb-4">Tente ajustar seus filtros ou buscar por outros termos</p>
                  <Button onClick={clearAllFilters}>Limpar Filtros</Button>
                </CardContent>
              </Card>
            ) : (
              <div className={viewMode === 'grid' 
                ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'
                : 'space-y-4'
              }>
                {works.map((work) => (
                  <Card 
                    key={work.id} 
                    className="cursor-pointer hover:shadow-lg transition-shadow"
                    onClick={() => navigate(`/works/${work.id}`)}
                  >
                    <CardContent className={`p-4 ${viewMode === 'list' ? 'flex gap-4' : ''}`}>
                      {/* Category badge */}
                      <div className={viewMode === 'list' ? 'w-48 flex-shrink-0' : 'mb-3'}>
                        <Badge className="mb-2">
                          {facets.categorias?.[work.categoria]?.icon || '🎨'} {facets.categorias?.[work.categoria]?.name || work.categoria}
                        </Badge>
                        {work.subcategoria && (
                          <p className="text-xs text-gray-500">{work.subcategoria}</p>
                        )}
                      </div>
                      
                      <div className="flex-1">
                        <h3 className="font-semibold text-lg mb-1 line-clamp-2">{work.titulo}</h3>
                        <p className="text-sm text-gray-500 mb-3">
                          por {work.author?.name || work.author?.email?.split('@')[0] || 'Autor'}
                        </p>
                        
                        {work.campaign && (
                          <div className="space-y-2">
                            <Progress value={work.campaign.progress} className="h-2" />
                            <div className="flex justify-between text-sm">
                              <span className="font-semibold text-purple-600">
                                {formatCurrency(work.campaign.raised_brl)}
                              </span>
                              <span className="text-gray-500">
                                de {formatCurrency(work.campaign.meta_brl)}
                              </span>
                            </div>
                            <div className="flex justify-between text-xs text-gray-500">
                              <span>{Math.round(work.campaign.progress)}% financiado</span>
                              <span className="flex items-center">
                                <Clock className="w-3 h-3 mr-1" />
                                {work.campaign.days_left} dias restantes
                              </span>
                            </div>
                          </div>
                        )}
                        
                        {/* Tags */}
                        {work.tags && work.tags.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-3">
                            {work.tags.slice(0, 3).map(tag => (
                              <Badge key={tag} variant="outline" className="text-xs">
                                {tag}
                              </Badge>
                            ))}
                            {work.tags.length > 3 && (
                              <Badge variant="outline" className="text-xs">
                                +{work.tags.length - 3}
                              </Badge>
                            )}
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default FacetedSearchPage;
