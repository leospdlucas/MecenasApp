import React from 'react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Badge } from '../ui/badge';
import { Search, SlidersHorizontal, Book, Music, Palette, Theater, Film, Hammer, Monitor, Building2 } from 'lucide-react';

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

export const SearchHeader = ({
  filters, setFilters,
  showFilters, setShowFilters,
  hasActiveFilters,
  onSearch,
  categories,
}) => {
  const handleKeyPress = (e) => {
    if (e.key === 'Enter') onSearch();
  };

  return (
    <div className="space-y-4" data-testid="search-header">
      <h1 className="text-3xl font-bold flex items-center">
        <Search className="w-8 h-8 mr-3 text-verde-600 dark:text-verde-300" />
        Explorar
      </h1>

      <div className="flex space-x-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
          <Input
            placeholder="Buscar obras, autores..."
            value={filters.q}
            onChange={(e) => setFilters((prev) => ({ ...prev, q: e.target.value }))}
            onKeyPress={handleKeyPress}
            className="pl-10 h-12 text-lg"
            data-testid="search-input"
          />
        </div>
        <Button
          variant="outline"
          onClick={() => setShowFilters(!showFilters)}
          className={showFilters ? 'bg-verde-50 dark:bg-verde-950 border-verde-300' : ''}
          data-testid="toggle-filters-btn"
        >
          <SlidersHorizontal className="w-5 h-5 mr-2" />
          Filtros
          {hasActiveFilters && <Badge className="ml-2 bg-verde-600">!</Badge>}
        </Button>
        <Button onClick={onSearch} className="bg-verde-600 hover:bg-verde-700 px-8" data-testid="search-submit-btn">
          Buscar
        </Button>
      </div>

      <div className="flex flex-wrap gap-2">
        <Button
          variant={!filters.categoria ? 'default' : 'outline'}
          size="sm"
          onClick={() => setFilters((prev) => ({ ...prev, categoria: '', subcategoria: '' }))}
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
              onClick={() => setFilters((prev) => ({ ...prev, categoria: key, subcategoria: '' }))}
              className={filters.categoria === key ? 'bg-verde-600' : ''}
            >
              <Icon className="w-4 h-4 mr-2" />
              {cat.name}
            </Button>
          );
        })}
      </div>
    </div>
  );
};
