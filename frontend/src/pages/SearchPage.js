import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';
import api from '../api/mecenas';
import { SearchHeader } from '../components/search/SearchHeader';
import { SearchFiltersPanel } from '../components/search/SearchFiltersPanel';
import { SearchWorksResults, SearchAuthorsResults } from '../components/search/SearchResults';

const initialFilters = (params) => ({
  q: params.get('q') || '',
  categoria: params.get('categoria') || '',
  subcategoria: '',
  has_campaign: params.get('has_campaign') === 'true',
  min_progress: '',
  max_progress: '',
  min_goal: '',
  max_goal: '',
  deadline_within_days: '',
  sort: params.get('sort') || '', // '' = automática (relevância com busca, senão recentes)
});

const SearchPage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [works, setWorks] = useState([]);
  const [authors, setAuthors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [activeTab, setActiveTab] = useState('works');
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState(initialFilters(searchParams));
  const [categories, setCategories] = useState({});
  const [subcategories, setSubcategories] = useState([]);

  const loadCategories = useCallback(async () => {
    try {
      const response = await api.get('/categories');
      setCategories(response.data.categories || {});
    } catch (error) {
      console.error('Erro ao carregar categorias:', error);
    }
  }, []);

  const loadSubcategories = useCallback(async (cat) => {
    try {
      const response = await api.get(`/categories/${cat}/subcategories`);
      setSubcategories(response.data.subcategories || []);
    } catch (error) {
      console.error('Erro ao carregar subcategorias:', error);
    }
  }, []);

  const handleSearch = useCallback(async () => {
    setLoading(true);
    try {
      if (activeTab === 'works') {
        const params = new URLSearchParams();
        if (filters.q) params.append('q', filters.q);
        if (filters.categoria) params.append('categoria', filters.categoria);
        if (filters.subcategoria) params.append('subcategoria', filters.subcategoria);
        if (filters.has_campaign) params.append('has_campaign', 'true');
        if (filters.min_progress) params.append('min_progress', filters.min_progress);
        if (filters.max_progress) params.append('max_progress', filters.max_progress);
        if (filters.min_goal) params.append('min_goal', filters.min_goal);
        if (filters.max_goal) params.append('max_goal', filters.max_goal);
        if (filters.deadline_within_days) params.append('deadline_within_days', filters.deadline_within_days);
        if (filters.sort) params.append('sort', filters.sort);
        params.append('limit', '50');

        const response = await api.get(`/search/works?${params.toString()}`);
        setWorks(response.data.works || []);
        setTotal(response.data.total || 0);
      } else {
        const params = new URLSearchParams();
        if (filters.q) params.append('q', filters.q);
        if (filters.categoria) params.append('categoria', filters.categoria);
        params.append('sort', (!filters.sort || filters.sort === 'recent') ? 'recent' : 'popular');
        params.append('limit', '50');

        const response = await api.get(`/search/authors?${params.toString()}`);
        setAuthors(response.data.authors || []);
        setTotal(response.data.total || 0);
      }

      const urlParams = new URLSearchParams();
      if (filters.q) urlParams.set('q', filters.q);
      if (filters.categoria) urlParams.set('categoria', filters.categoria);
      if (filters.has_campaign) urlParams.set('has_campaign', 'true');
      if (filters.sort) urlParams.set('sort', filters.sort);
      setSearchParams(urlParams);
    } catch (error) {
      console.error('Erro na busca:', error);
      toast.error('Erro ao realizar busca');
    } finally {
      setLoading(false);
    }
  }, [activeTab, filters, setSearchParams]);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  // Initial search if URL has filters (only on mount)
  const didInitialSearch = useRef(false);
  useEffect(() => {
    if (didInitialSearch.current) return;
    if (filters.q || filters.categoria || filters.has_campaign) {
      didInitialSearch.current = true;
      handleSearch();
    }
  }, [filters, handleSearch]);

  useEffect(() => {
    if (filters.categoria) {
      loadSubcategories(filters.categoria);
    } else {
      setSubcategories([]);
    }
  }, [filters.categoria, loadSubcategories]);

  const clearFilters = () => {
    setFilters(initialFilters(new URLSearchParams()));
    setSearchParams({});
  };

  const hasActiveFilters = Boolean(
    filters.categoria || filters.has_campaign || filters.min_progress
    || filters.max_progress || filters.min_goal || filters.max_goal || filters.deadline_within_days
  );

  return (
    <div className="max-w-7xl mx-auto space-y-6" data-testid="search-page">
      <SearchHeader
        filters={filters}
        setFilters={setFilters}
        showFilters={showFilters}
        setShowFilters={setShowFilters}
        hasActiveFilters={hasActiveFilters}
        onSearch={handleSearch}
        categories={categories}
      />

      {showFilters && (
        <SearchFiltersPanel
          filters={filters}
          setFilters={setFilters}
          subcategories={subcategories}
          onClear={clearFilters}
        />
      )}

      <Tabs value={activeTab} onValueChange={(v) => { setActiveTab(v); setWorks([]); setAuthors([]); }}>
        <TabsList className="grid w-full grid-cols-2 max-w-md">
          <TabsTrigger value="works" data-testid="tab-works">Obras</TabsTrigger>
          <TabsTrigger value="authors" data-testid="tab-authors">Autores</TabsTrigger>
        </TabsList>

        <TabsContent value="works" className="space-y-4">
          <SearchWorksResults
            works={works}
            total={total}
            loading={loading}
            hasActiveFilters={hasActiveFilters}
            query={filters.q}
          />
        </TabsContent>

        <TabsContent value="authors" className="space-y-4">
          <SearchAuthorsResults
            authors={authors}
            total={total}
            loading={loading}
            query={filters.q}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SearchPage;
