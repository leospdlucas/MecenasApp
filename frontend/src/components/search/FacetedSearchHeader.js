import React from 'react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Search, LayoutGrid, List } from 'lucide-react';

export const FacetedSearchHeader = ({
  searchQuery, setSearchQuery, onSearch,
  sortBy, setSortBy,
  viewMode, setViewMode,
}) => (
  <div className="bg-white dark:bg-gray-900 border-b sticky top-0 z-10" data-testid="faceted-search-header">
    <div className="max-w-7xl mx-auto px-4 py-4">
      <div className="flex items-center gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <Input
            placeholder="Buscar projetos culturais..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && onSearch()}
            className="pl-10 pr-4"
            data-testid="search-input"
          />
        </div>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 border rounded-md text-sm"
          data-testid="sort-select"
        >
          <option value="">Relevância</option>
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
            data-testid="view-grid-btn"
          >
            <LayoutGrid className="w-4 h-4" />
          </Button>
          <Button
            variant={viewMode === 'list' ? 'default' : 'ghost'}
            size="sm"
            onClick={() => setViewMode('list')}
            data-testid="view-list-btn"
          >
            <List className="w-4 h-4" />
          </Button>
        </div>
      </div>
    </div>
  </div>
);
