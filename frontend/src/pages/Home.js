import React, { useState, useEffect } from 'react';
import CampaignCard from '../components/CampaignCard';
import FeaturedSection from '../components/FeaturedSection';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Search, Sparkles } from 'lucide-react';
import { campaignsAPI } from '../api/mecenas';
import { CATEGORIES } from '../lib/categories';

const SORTS = [
  { id: 'popular', label: 'Mais apoiadas' },
  { id: 'ending_soon', label: 'Terminando em breve' },
  { id: 'almost_funded', label: 'Quase na meta' },
  { id: 'newest', label: 'Novas' },
];

const Home = () => {
  const [campaigns, setCampaigns] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [query, setQuery] = useState(''); // termo "assentado" (300ms após parar de digitar)
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [sort, setSort] = useState(null); // null = automático (relevância com busca, senão mais apoiadas)
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const t = setTimeout(() => setQuery(searchTerm.trim()), 300);
    return () => clearTimeout(t);
  }, [searchTerm]);

  useEffect(() => {
    if (!query && sort === 'relevance') setSort(null);
  }, [query, sort]);

  // Ordenação de fato aplicada — é também a que aparece selecionada.
  const effectiveSort = sort || (query ? 'relevance' : 'popular');
  const sortOptions = query ? [{ id: 'relevance', label: 'Relevância' }, ...SORTS] : SORTS;

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(false);
    campaignsAPI
      .list('ACTIVE', {
        q: query || undefined,
        categoria: selectedCategory === 'all' ? undefined : selectedCategory,
        sort: effectiveSort,
      })
      .then((response) => {
        if (cancelled) return;
        setCampaigns((response.data || []).map((campaign) => ({
          id: campaign.id,
          work: {
            id: campaign.work_id,
            titulo: campaign.work?.titulo || 'Obra',
            categoria: campaign.work?.categoria || '',
            descricao: campaign.work?.descricao || '',
            cover_url: campaign.work?.cover_url,
            autor: campaign.work?.author?.name || '',
          },
          campaign: {
            meta_brl: campaign.meta_brl,
            min_pledge_brl: campaign.min_pledge_brl,
            raised_brl: campaign.raised_brl || 0,
            deadline_at: campaign.deadline_at,
            backers_count: campaign.backers_count || 0,
          },
        })));
      })
      .catch((err) => {
        console.error('Erro ao carregar campanhas:', err);
        if (!cancelled) {
          setCampaigns([]);
          setError(true);
        }
      })
      .finally(() => !cancelled && setLoading(false));
    return () => { cancelled = true; };
  }, [query, selectedCategory, effectiveSort, reloadKey]);

  const filtering = query || selectedCategory !== 'all';

  return (
    <div className="space-y-8">
      {/* Hero Section */}
      <div className="text-center space-y-4 py-12">
        <div className="flex justify-center mb-4">
          <div className="inline-flex items-center space-x-2 px-4 py-2 bg-verde-100 dark:bg-verde-900 text-verde-700 dark:text-verde-200 rounded-full">
            <Sparkles className="w-4 h-4" />
            <span className="text-sm font-medium">Financiamento Coletivo Cultural</span>
          </div>
        </div>
        <h1 className="text-5xl md:text-6xl font-bold bg-gradient-to-r from-verde-700 via-verde-600 to-verde-800 dark:from-verde-300 dark:via-verde-200 dark:to-verde-400 bg-clip-text text-transparent">
          Apoie a Cultura Brasileira
        </h1>
        <p className="text-xl text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
          Conectando artistas e criadores com pessoas que acreditam no poder transformador da arte e cultura.
        </p>
      </div>

      {/* Featured Projects */}
      <FeaturedSection />

      {/* Busca, categorias e ordenação */}
      <div className="space-y-3" data-testid="search-filter-section">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
          <Input
            type="search"
            placeholder="Buscar por obra, artista, cidade, tema..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
            data-testid="search-input"
          />
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1" data-testid="category-filters">
          <Button
            size="sm"
            variant={selectedCategory === 'all' ? 'default' : 'outline'}
            onClick={() => setSelectedCategory('all')}
            className="whitespace-nowrap"
          >
            Todas
          </Button>
          {CATEGORIES.map((c) => (
            <Button
              key={c.id}
              size="sm"
              variant={selectedCategory === c.id ? 'default' : 'outline'}
              onClick={() => setSelectedCategory(c.id)}
              className="whitespace-nowrap"
            >
              <span className="mr-1" aria-hidden="true">{c.icon}</span>{c.label}
            </Button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2 text-sm" data-testid="sort-options">
          <span className="text-gray-500 dark:text-gray-400">Ordenar:</span>
          {sortOptions.map((o) => (
            <button
              key={o.id}
              onClick={() => setSort(o.id)}
              className={`px-3 py-1 rounded-full border transition-colors ${
                effectiveSort === o.id
                  ? 'bg-verde-700 text-white border-verde-700'
                  : 'border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-300 hover:border-verde-500'
              }`}
              aria-pressed={effectiveSort === o.id}
            >
              {o.label}
            </button>
          ))}
        </div>
      </div>

      {/* Campanhas */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-96 bg-gray-200 dark:bg-gray-700 animate-pulse rounded-lg"></div>
          ))}
        </div>
      ) : error ? (
        <div className="text-center py-12 space-y-3">
          <p className="text-gray-600 dark:text-gray-300 text-lg">Não foi possível carregar as campanhas agora.</p>
          <Button variant="outline" onClick={() => setReloadKey((k) => k + 1)}>Tentar novamente</Button>
        </div>
      ) : campaigns.length > 0 ? (
        <>
          <p className="text-sm text-gray-500 dark:text-gray-400" data-testid="results-count">
            {campaigns.length} {campaigns.length === 1 ? 'campanha' : 'campanhas'}
            {filtering ? ' encontradas' : ' ativas'}
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="campaigns-grid">
            {campaigns.map((item) => (
              <CampaignCard key={item.id} work={item.work} campaign={item.campaign} />
            ))}
          </div>
        </>
      ) : (
        <div className="text-center py-12 space-y-3" data-testid="empty-state">
          <p className="text-gray-500 dark:text-gray-400 text-lg">
            {filtering ? 'Nenhuma campanha encontrada com esses filtros.' : 'Nenhuma campanha ativa no momento.'}
          </p>
          {filtering && (
            <Button variant="outline" onClick={() => { setSearchTerm(''); setSelectedCategory('all'); }}>
              Limpar filtros
            </Button>
          )}
        </div>
      )}

      {/* Stats Section */}
      <div className="mt-16 bg-gradient-to-r from-verde-700 to-verde-600 rounded-2xl p-8 text-white">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 text-center">
          <div>
            <p className="text-4xl font-bold">150+</p>
            <p className="text-verde-100 mt-2">Projetos Financiados</p>
          </div>
          <div>
            <p className="text-4xl font-bold">R$ 2.5M+</p>
            <p className="text-verde-100 mt-2">Arrecadado</p>
          </div>
          <div>
            <p className="text-4xl font-bold">5000+</p>
            <p className="text-verde-100 mt-2">Apoiadores</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Home;
