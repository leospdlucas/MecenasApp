import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Progress } from '../ui/progress';
import { Search, X, Clock } from 'lucide-react';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

const WorkResultCard = ({ work, viewMode, facets, onClick }) => (
  <Card className="cursor-pointer hover:shadow-lg transition-shadow" onClick={onClick}>
    <CardContent className={`p-4 ${viewMode === 'list' ? 'flex gap-4' : ''}`}>
      <div className={viewMode === 'list' ? 'w-48 flex-shrink-0' : 'mb-3'}>
        <Badge className="mb-2">
          {facets.categorias?.[work.categoria]?.icon || '🎨'} {facets.categorias?.[work.categoria]?.name || work.categoria}
        </Badge>
        {work.subcategoria && <p className="text-xs text-gray-500 dark:text-gray-400">{work.subcategoria}</p>}
      </div>

      <div className="flex-1">
        <h3 className="font-semibold text-lg mb-1 line-clamp-2">{work.titulo}</h3>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
          por {work.author?.name || work.author?.email?.split('@')[0] || 'Autor'}
        </p>

        {work.campaign && (
          <div className="space-y-2">
            <Progress value={work.campaign.progress} className="h-2" />
            <div className="flex justify-between text-sm">
              <span className="font-semibold text-verde-600 dark:text-verde-300">{formatCurrency(work.campaign.raised_brl)}</span>
              <span className="text-gray-500 dark:text-gray-400">de {formatCurrency(work.campaign.meta_brl)}</span>
            </div>
            <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
              <span>{Math.round(work.campaign.progress)}% financiado</span>
              <span className="flex items-center">
                <Clock className="w-3 h-3 mr-1" />
                {work.campaign.days_left} dias restantes
              </span>
            </div>
          </div>
        )}

        {work.tags && work.tags.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-3">
            {work.tags.slice(0, 3).map((tag) => (
              <Badge key={tag} variant="outline" className="text-xs">{tag}</Badge>
            ))}
            {work.tags.length > 3 && (
              <Badge variant="outline" className="text-xs">+{work.tags.length - 3}</Badge>
            )}
          </div>
        )}
      </div>
    </CardContent>
  </Card>
);

export const FacetedResults = ({
  works,
  facets,
  total,
  loading,
  viewMode,
  selected,
  toggleTag,
  setCategoria,
  clearAllFilters,
  activeFiltersCount,
}) => {
  const navigate = useNavigate();

  return (
    <div className="flex-1" data-testid="faceted-results">
      <div className="flex items-center justify-between mb-4">
        <p className="text-gray-600 dark:text-gray-300">
          <span className="font-semibold text-gray-900 dark:text-gray-100" data-testid="results-total">{total}</span> projeto(s) encontrado(s)
        </p>

        {activeFiltersCount > 0 && (
          <div className="flex flex-wrap gap-2">
            {selected.categoria && (
              <Badge variant="secondary" className="flex items-center gap-1">
                {facets.categorias?.[selected.categoria]?.name}
                <X className="w-3 h-3 cursor-pointer" onClick={() => setCategoria('')} />
              </Badge>
            )}
            {selected.tags.map((tag) => (
              <Badge key={tag} variant="secondary" className="flex items-center gap-1">
                {tag}
                <X className="w-3 h-3 cursor-pointer" onClick={() => toggleTag(tag)} />
              </Badge>
            ))}
          </div>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
        </div>
      ) : works.length === 0 ? (
        <Card>
          <CardContent className="py-16 text-center">
            <Search className="w-16 h-16 mx-auto mb-4 text-gray-300" />
            <h3 className="text-xl font-semibold text-gray-700 dark:text-gray-200 mb-2">Nenhum projeto encontrado</h3>
            <p className="text-gray-500 dark:text-gray-400 mb-4">Tente ajustar seus filtros ou buscar por outros termos</p>
            <Button onClick={clearAllFilters}>Limpar Filtros</Button>
          </CardContent>
        </Card>
      ) : (
        <div className={viewMode === 'grid'
          ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'
          : 'space-y-4'
        }>
          {works.map((work) => (
            <WorkResultCard
              key={work.id}
              work={work}
              viewMode={viewMode}
              facets={facets}
              onClick={() => navigate(`/works/${work.id}`)}
            />
          ))}
        </div>
      )}
    </div>
  );
};
