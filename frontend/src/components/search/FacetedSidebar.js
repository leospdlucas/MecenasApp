import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { ScrollArea } from '../ui/scroll-area';
import { Filter, Clock, Palette, Theater, Music, Film, Book, Hammer, Monitor, Building2 } from 'lucide-react';
import { FacetSection } from './FacetSection';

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
  FORMACAO: { label: 'Formação artística', icon: '🎓' },
  PRODUCAO: { label: 'Produção artística', icon: '🎭' },
  PRESERVACAO: { label: 'Preservação cultural', icon: '🏛️' },
  DIFUSAO: { label: 'Difusão cultural', icon: '🌎' },
};

const FacetButton = ({ isSelected, onClick, label, count, icon }) => (
  <button
    onClick={onClick}
    className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-sm hover:bg-verde-50 dark:hover:bg-verde-900 ${
      isSelected ? 'bg-verde-100 dark:bg-verde-900 text-verde-700 dark:text-verde-200' : ''
    }`}
  >
    <span className="flex items-center">{icon}{label}</span>
    {count !== undefined && (
      <Badge variant="secondary" className="text-xs">{count}</Badge>
    )}
  </button>
);

export const FacetedSidebar = ({
  facets,
  selected,
  setters,
  openSections,
  toggleSection,
  toggleTag,
  clearAllFilters,
  activeFiltersCount,
}) => (
  <Card className="sticky top-24" data-testid="faceted-sidebar">
    <CardHeader className="pb-2">
      <div className="flex items-center justify-between">
        <CardTitle className="text-lg flex items-center">
          <Filter className="w-5 h-5 mr-2" />
          Filtros
        </CardTitle>
        {activeFiltersCount > 0 && (
          <Button variant="ghost" size="sm" onClick={clearAllFilters} data-testid="clear-filters-btn">
            Limpar ({activeFiltersCount})
          </Button>
        )}
      </div>
    </CardHeader>
    <CardContent>
      <ScrollArea className="h-[calc(100vh-220px)]">
        <div className="space-y-1 pr-4">
          <FacetSection title="Categorias" isOpen={openSections.categorias} onToggle={() => toggleSection('categorias')}>
            <div className="space-y-1">
              {Object.entries(facets.categorias || {}).map(([key, data]) => {
                const Icon = CATEGORY_ICONS[key] || Palette;
                const isSelected = selected.categoria === key;
                return (
                  <FacetButton
                    key={key}
                    isSelected={isSelected}
                    onClick={() => {
                      setters.setCategoria(isSelected ? '' : key);
                      setters.setSubcategoria('');
                      setters.setTipoProjeto('');
                    }}
                    label={data.name}
                    count={data.count}
                    icon={<Icon className="w-4 h-4 mr-2" />}
                  />
                );
              })}
            </div>
          </FacetSection>

          {selected.categoria && Object.keys(facets.subcategorias || {}).length > 0 && (
            <FacetSection title="Subcategorias" isOpen={openSections.subcategorias} onToggle={() => toggleSection('subcategorias')}>
              <div className="space-y-1">
                {Object.entries(facets.subcategorias || {}).map(([key, data]) => (
                  <FacetButton
                    key={key}
                    isSelected={selected.subcategoria === key}
                    onClick={() => setters.setSubcategoria(selected.subcategoria === key ? '' : key)}
                    label={data.name}
                    count={data.count}
                  />
                ))}
              </div>
            </FacetSection>
          )}

          {selected.categoria && Object.keys(facets.tipos_projeto || {}).length > 0 && (
            <FacetSection title="Tipo de Projeto" isOpen={openSections.tiposProjeto} onToggle={() => toggleSection('tiposProjeto')}>
              <div className="space-y-1">
                {Object.entries(facets.tipos_projeto || {}).map(([tipo, count]) => (
                  <FacetButton
                    key={tipo}
                    isSelected={selected.tipoProjeto === tipo}
                    onClick={() => setters.setTipoProjeto(selected.tipoProjeto === tipo ? '' : tipo)}
                    label={tipo}
                    count={count}
                  />
                ))}
              </div>
            </FacetSection>
          )}

          <FacetSection title="Classificação Cultural" isOpen={openSections.classificacao} onToggle={() => toggleSection('classificacao')}>
            <div className="space-y-1">
              {Object.entries(facets.classificacao_cultural || {}).map(([key, count]) => {
                if (count === 0) return null;
                const info = CLASSIFICACAO_LABELS[key];
                return (
                  <FacetButton
                    key={key}
                    isSelected={selected.classificacao === key}
                    onClick={() => setters.setClassificacao(selected.classificacao === key ? '' : key)}
                    label={`${info?.icon} ${info?.label}`}
                    count={count}
                  />
                );
              })}
            </div>
          </FacetSection>

          <FacetSection title="Tags Culturais" isOpen={openSections.tags} onToggle={() => toggleSection('tags')}>
            <div className="flex flex-wrap gap-1">
              {Object.entries(facets.tags || {}).slice(0, 20).map(([tag, count]) => {
                const isSelected = selected.tags.includes(tag);
                return (
                  <Badge
                    key={tag}
                    variant={isSelected ? 'default' : 'outline'}
                    className={`cursor-pointer text-xs ${isSelected ? 'bg-verde-600' : 'hover:bg-verde-50 dark:hover:bg-verde-900'}`}
                    onClick={() => toggleTag(tag)}
                  >
                    {tag} ({count})
                  </Badge>
                );
              })}
            </div>
          </FacetSection>

          <FacetSection title="Faixa de Meta" isOpen={openSections.faixaMeta} onToggle={() => toggleSection('faixaMeta')}>
            <div className="space-y-1">
              {Object.entries(facets.faixa_meta || {}).map(([key, data]) => (
                <FacetButton
                  key={key}
                  isSelected={selected.faixaMeta === key}
                  onClick={() => setters.setFaixaMeta(selected.faixaMeta === key ? '' : key)}
                  label={data.label}
                  count={data.count}
                />
              ))}
            </div>
          </FacetSection>

          <FacetSection title="Progresso" isOpen={openSections.faixaProgresso} onToggle={() => toggleSection('faixaProgresso')}>
            <div className="space-y-1">
              {Object.entries(facets.faixa_progresso || {}).map(([key, data]) => (
                <FacetButton
                  key={key}
                  isSelected={selected.faixaProgresso === key}
                  onClick={() => setters.setFaixaProgresso(selected.faixaProgresso === key ? '' : key)}
                  label={data.label}
                  count={data.count}
                />
              ))}
            </div>
          </FacetSection>

          <FacetSection title="Prazo" isOpen={openSections.prazo} onToggle={() => toggleSection('prazo')}>
            <div className="space-y-1">
              {Object.entries(facets.prazo || {}).map(([key, data]) => (
                <FacetButton
                  key={key}
                  isSelected={selected.prazo === key}
                  onClick={() => setters.setPrazo(selected.prazo === key ? '' : key)}
                  label={data.label}
                  icon={<Clock className="w-3 h-3 mr-1" />}
                />
              ))}
            </div>
          </FacetSection>
        </div>
      </ScrollArea>
    </CardContent>
  </Card>
);
