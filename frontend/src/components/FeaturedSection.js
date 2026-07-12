import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Star, ArrowRight } from 'lucide-react';
import { featuredAPI } from '../api/mecenas';

const formatCurrency = (v) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format((v || 0) / 100);

const FeaturedSection = () => {
  const navigate = useNavigate();
  const [featured, setFeatured] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadFeatured();
  }, []);

  const loadFeatured = async () => {
    try {
      const res = await featuredAPI.list();
      setFeatured(res.data || []);
    } catch (err) {
      console.error('Error loading featured:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Star className="w-5 h-5 text-amber-500" />
          Projetos em Destaque
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-40 bg-gray-100 dark:bg-gray-800 animate-pulse rounded-lg" />
          ))}
        </div>
      </div>
    );
  }

  if (featured.length === 0) return null;

  return (
    <div className="space-y-4" data-testid="featured-section">
      <h2 className="text-lg font-semibold flex items-center gap-2">
        <Star className="w-5 h-5 text-amber-500" />
        Projetos em Destaque
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {featured.slice(0, 6).map(f => {
          const work = f.work || {};
          const campaign = f.campaign || {};
          const progress = campaign.meta_brl ? Math.round((campaign.raised_brl || 0) / campaign.meta_brl * 100) : 0;

          return (
            <Card
              key={f.featured_id}
              className="overflow-hidden cursor-pointer hover:shadow-lg transition-all group border-amber-200/50"
              onClick={() => navigate(`/works/${work.id}`)}
              data-testid="featured-card"
            >
              <div className="h-24 relative overflow-hidden">
                {work.cover_url ? (
                  <img
                    src={work.cover_url}
                    alt={`Capa de ${work.titulo}`}
                    loading="lazy"
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full bg-gradient-to-br from-ouro-400 via-verde-500 to-blue-700 flex items-center justify-center">
                    <span className="text-white text-4xl">
                      {work.categoria === 'Música' ? '🎵' : work.categoria === 'Literatura' ? '📚' : '🎭'}
                    </span>
                  </div>
                )}
                <Badge className="absolute top-2 right-2 bg-amber-500 text-white text-[10px]">
                  Destaque
                </Badge>
              </div>
              <CardContent className="p-3 space-y-1.5">
                <h3 className="font-semibold text-sm group-hover:text-verde-600 transition-colors truncate">
                  {work.titulo || 'Projeto'}
                </h3>
                <p className="text-xs text-gray-500 dark:text-gray-400">por {f.author?.name || 'Autor'}</p>
                {f.reason && (
                  <p className="text-xs text-amber-600 dark:text-amber-300 italic line-clamp-1">{f.reason}</p>
                )}
                {campaign.meta_brl && (
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-green-600 dark:text-green-300 font-medium">{formatCurrency(campaign.raised_brl || 0)}</span>
                    <span className="text-gray-400">{progress}% de {formatCurrency(campaign.meta_brl)}</span>
                  </div>
                )}
                <div className="flex items-center text-verde-500 text-xs font-medium gap-1 pt-1">
                  <span>Ver projeto</span>
                  <ArrowRight className="w-3 h-3 group-hover:translate-x-1 transition-transform" />
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
};

export default FeaturedSection;
