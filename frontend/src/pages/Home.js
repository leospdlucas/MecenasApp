import React, { useState, useEffect } from 'react';
import CampaignCard from '../components/CampaignCard';
import FeaturedSection from '../components/FeaturedSection';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Search, Filter, Sparkles } from 'lucide-react';
import { toast } from 'sonner';
import { campaignsAPI } from '../api/mecenas';

// Mock data - em produção, viria da API
const mockCampaigns = [
  {
    id: 1,
    work: {
      id: 1,
      titulo: 'Romance das Estações',
      categoria: 'Literatura',
      descricao: 'Uma história sobre mudanças, perdas e novos começos que atravessa as quatro estações do ano.',
      autor: 'Maria Silva',
    },
    campaign: {
      metaBrl: 20000000,
      minPledgeBrl: 50000,
      deadlineAt: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
    },
  },
  {
    id: 2,
    work: {
      id: 2,
      titulo: 'Sinfonias do Sertão',
      categoria: 'Música',
      descricao: 'Álbum que une ritmos regionais brasileiros com elementos de música clássica contemporânea.',
      autor: 'João Pereira',
    },
    campaign: {
      metaBrl: 15000000,
      minPledgeBrl: 30000,
      deadlineAt: new Date(Date.now() + 45 * 24 * 60 * 60 * 1000).toISOString(),
    },
  },
  {
    id: 3,
    work: {
      id: 3,
      titulo: 'Memórias Visuais',
      categoria: 'Fotografia',
      descricao: 'Exposição fotográfica que documenta a vida cotidiana em pequenas cidades do interior.',
      autor: 'Ana Costa',
    },
    campaign: {
      metaBrl: 10000000,
      minPledgeBrl: 25000,
      deadlineAt: new Date(Date.now() + 20 * 24 * 60 * 60 * 1000).toISOString(),
    },
  },
];

const Home = () => {
  const [campaigns, setCampaigns] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Carregar campanhas reais da API
    const loadCampaigns = async () => {
      try {
        const response = await campaignsAPI.list('ACTIVE');
        const campaignData = response.data || [];
        
        // Transformar dados da API para o formato esperado
        const formattedCampaigns = campaignData.map(campaign => ({
          id: campaign.id,
          work: {
            id: campaign.work_id,
            titulo: campaign.work?.titulo || 'Obra',
            categoria: campaign.work?.categoria || 'Geral',
            descricao: campaign.work?.descricao || '',
            cover_url: campaign.work?.cover_url,
            autor: campaign.work?.author?.name || 'Autor',
          },
          campaign: {
            meta_brl: campaign.meta_brl,
            min_pledge_brl: campaign.min_pledge_brl,
            raised_brl: campaign.raised_brl || 0,
            deadline_at: campaign.deadline_at,
          },
        }));
        
        setCampaigns(formattedCampaigns.length > 0 ? formattedCampaigns : mockCampaigns);
      } catch (error) {
        console.error('Erro ao carregar campanhas:', error);
        // Fallback para mock data
        setCampaigns(mockCampaigns);
      } finally {
        setLoading(false);
      }
    };
    loadCampaigns();
  }, []);

  const filteredCampaigns = campaigns.filter((item) => {
    const matchesSearch = item.work.titulo.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.work.descricao.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = selectedCategory === 'all' || item.work.categoria === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  const categories = ['all', ...new Set(campaigns.map((item) => item.work.categoria))];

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

      {/* Search and Filter */}
      <div className="flex flex-col md:flex-row gap-4" data-testid="search-filter-section">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
          <Input
            type="text"
            placeholder="Buscar projetos..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
            data-testid="search-input"
          />
        </div>
        <div className="flex gap-2 overflow-x-auto pb-2">
          {categories.map((category) => (
            <Button
              key={category}
              variant={selectedCategory === category ? 'default' : 'outline'}
              onClick={() => setSelectedCategory(category)}
              className="whitespace-nowrap"
            >
              {category === 'all' ? 'Todos' : category}
            </Button>
          ))}
        </div>
      </div>

      {/* Campaigns Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-96 bg-gray-200 dark:bg-gray-700 animate-pulse rounded-lg"></div>
          ))}
        </div>
      ) : filteredCampaigns.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="campaigns-grid">
          {filteredCampaigns.map((item) => (
            <CampaignCard
              key={item.id}
              work={item.work || {}}
              campaign={item.campaign || {}}
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-12">
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhum projeto encontrado.</p>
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
