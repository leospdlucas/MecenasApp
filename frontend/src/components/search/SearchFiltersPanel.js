import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { X, Clock, TrendingUp, DollarSign, ArrowUpDown } from 'lucide-react';

const SORT_OPTIONS = [
  { value: '', label: 'Relevância', icon: TrendingUp },
  { value: 'recent', label: 'Mais Recentes', icon: Clock },
  { value: 'popular', label: 'Mais Populares', icon: TrendingUp },
  { value: 'ending_soon', label: 'Terminando Logo', icon: Clock },
  { value: 'most_funded', label: 'Mais Financiados', icon: DollarSign },
  { value: 'goal_asc', label: 'Menor Meta', icon: ArrowUpDown },
  { value: 'goal_desc', label: 'Maior Meta', icon: ArrowUpDown },
];

export const SearchFiltersPanel = ({ filters, setFilters, subcategories, onClear }) => (
  <Card className="border-verde-200 bg-verde-50/50" data-testid="search-filters-panel">
    <CardHeader className="pb-2">
      <div className="flex justify-between items-center">
        <CardTitle className="text-lg">Filtros Avançados</CardTitle>
        <Button variant="ghost" size="sm" onClick={onClear} data-testid="clear-filters-btn">
          <X className="w-4 h-4 mr-2" />
          Limpar
        </Button>
      </div>
    </CardHeader>
    <CardContent className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {subcategories.length > 0 && (
        <div className="space-y-2">
          <Label>Subcategoria</Label>
          <select
            value={filters.subcategoria}
            onChange={(e) => setFilters((prev) => ({ ...prev, subcategoria: e.target.value }))}
            className="w-full px-3 py-2 border rounded-md"
          >
            <option value="">Todas</option>
            {subcategories.map((sub) => (
              <option key={sub} value={sub}>{sub}</option>
            ))}
          </select>
        </div>
      )}

      <div className="space-y-2">
        <Label>Campanha</Label>
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            id="has_campaign"
            checked={filters.has_campaign}
            onChange={(e) => setFilters((prev) => ({ ...prev, has_campaign: e.target.checked }))}
            className="rounded"
          />
          <label htmlFor="has_campaign" className="text-sm">Apenas com campanha ativa</label>
        </div>
      </div>

      <div className="space-y-2">
        <Label>Progresso da Campanha (%)</Label>
        <div className="flex space-x-2">
          <Input type="number" placeholder="Mín" value={filters.min_progress}
            onChange={(e) => setFilters((prev) => ({ ...prev, min_progress: e.target.value }))} min="0" max="100" />
          <Input type="number" placeholder="Máx" value={filters.max_progress}
            onChange={(e) => setFilters((prev) => ({ ...prev, max_progress: e.target.value }))} min="0" max="100" />
        </div>
      </div>

      <div className="space-y-2">
        <Label>Meta (R$)</Label>
        <div className="flex space-x-2">
          <Input type="number" placeholder="Mín" value={filters.min_goal}
            onChange={(e) => setFilters((prev) => ({ ...prev, min_goal: e.target.value }))} />
          <Input type="number" placeholder="Máx" value={filters.max_goal}
            onChange={(e) => setFilters((prev) => ({ ...prev, max_goal: e.target.value }))} />
        </div>
      </div>

      <div className="space-y-2">
        <Label>Termina em (dias)</Label>
        <Input type="number" placeholder="Ex: 7" value={filters.deadline_within_days}
          onChange={(e) => setFilters((prev) => ({ ...prev, deadline_within_days: e.target.value }))} min="1" />
      </div>

      <div className="space-y-2">
        <Label>Ordenar por</Label>
        <select
          value={filters.sort}
          onChange={(e) => setFilters((prev) => ({ ...prev, sort: e.target.value }))}
          className="w-full px-3 py-2 border rounded-md"
        >
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>
      </div>
    </CardContent>
  </Card>
);
