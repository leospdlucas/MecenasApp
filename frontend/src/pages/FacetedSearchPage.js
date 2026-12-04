import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import api from '../api/mecenas';
import { FacetedSearchHeader } from '../components/search/FacetedSearchHeader';
import { FacetedSidebar } from '../components/search/FacetedSidebar';
import { FacetedResults } from '../components/search/FacetedResults';

const FacetedSearchPage = () => {
  const [searchParams, setSearchParams] = useSearchParams();

  const [loading, setLoading] = useState(true);
  const [works, setWorks] = useState([]);
  const [facets, setFacets] = useState({});
  const [total, setTotal] = useState(0);
  const [viewMode, setViewMode] = useState('grid');

  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '');
  const [selectedCategoria, setSelectedCategoria] = useState(searchParams.get('categoria') || '');
  const [selectedSubcategoria, setSelectedSubcategoria] = useState(searchParams.get('subcategoria') || '');
  const [selectedTipoProjeto, setSelectedTipoProjeto] = useState(searchParams.get('tipo_projeto') || '');
  const [selectedClassificacao, setSelectedClassificacao] = useState(searchParams.get('classificacao') || '');
  const [selectedTags, setSelectedTags] = useState(searchParams.get('tags')?.split(',').filter(Boolean) || []);
  const [selectedFaixaMeta, setSelectedFaixaMeta] = useState(searchParams.get('faixa_meta') || '');
  const [selectedFaixaProgresso, setSelectedFaixaProgresso] = useState(searchParams.get('faixa_progresso') || '');
  const [selectedPrazo, setSelectedPrazo] = useState(searchParams.get('prazo') || '');
  const [sortBy, setSortBy] = useState(searchParams.get('sort') || '');

  const [openSections, setOpenSections] = useState({
    categorias: true,
    subcategorias: true,
    tiposProjeto: false,
    classificacao: false,
    tags: true,
    faixaMeta: false,
    faixaProgresso: false,
    prazo: false,
  });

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
      if (sortBy) params.set('sort', sortBy);
      params.set('limit', '50');

      const response = await api.get(`/search/faceted?${params.toString()}`);
      setWorks(response.data.works || []);
      setFacets(response.data.facets || {});
      setTotal(response.data.total || 0);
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
    setOpenSections((prev) => ({ ...prev, [section]: !prev[section] }));
  };

  const toggleTag = (tag) => {
    setSelectedTags((prev) => (prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]));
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
    selectedClassificacao, selectedFaixaMeta, selectedFaixaProgresso, selectedPrazo,
  ].filter(Boolean).length + selectedTags.length;

  const selected = {
    categoria: selectedCategoria,
    subcategoria: selectedSubcategoria,
    tipoProjeto: selectedTipoProjeto,
    classificacao: selectedClassificacao,
    tags: selectedTags,
    faixaMeta: selectedFaixaMeta,
    faixaProgresso: selectedFaixaProgresso,
    prazo: selectedPrazo,
  };

  const setters = {
    setCategoria: setSelectedCategoria,
    setSubcategoria: setSelectedSubcategoria,
    setTipoProjeto: setSelectedTipoProjeto,
    setClassificacao: setSelectedClassificacao,
    setFaixaMeta: setSelectedFaixaMeta,
    setFaixaProgresso: setSelectedFaixaProgresso,
    setPrazo: setSelectedPrazo,
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900" data-testid="faceted-search-page">
      <FacetedSearchHeader
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        onSearch={performSearch}
        sortBy={sortBy}
        setSortBy={setSortBy}
        viewMode={viewMode}
        setViewMode={setViewMode}
      />

      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex gap-6">
          <div className="w-72 flex-shrink-0">
            <FacetedSidebar
              facets={facets}
              selected={selected}
              setters={setters}
              openSections={openSections}
              toggleSection={toggleSection}
              toggleTag={toggleTag}
              clearAllFilters={clearAllFilters}
              activeFiltersCount={activeFiltersCount}
            />
          </div>

          <FacetedResults
            works={works}
            facets={facets}
            total={total}
            loading={loading}
            viewMode={viewMode}
            selected={selected}
            toggleTag={toggleTag}
            setCategoria={setSelectedCategoria}
            clearAllFilters={clearAllFilters}
            activeFiltersCount={activeFiltersCount}
          />
        </div>
      </div>
    </div>
  );
};

export default FacetedSearchPage;
