import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MapPin, Phone, Globe, Search, Building2, ArrowLeft } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { galleriesAPI } from '../api/mecenas';

const BRAZILIAN_STATES = [
  'AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG',
  'PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO'
];

const GalleriesPage = () => {
  const navigate = useNavigate();
  const [galleries, setGalleries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [stateFilter, setStateFilter] = useState('');

  useEffect(() => {
    loadGalleries();
  }, [stateFilter]);

  const loadGalleries = async () => {
    setLoading(true);
    try {
      const params = {};
      if (stateFilter && stateFilter !== 'all') params.state = stateFilter;
      if (search.trim()) params.city = search.trim();
      const res = await galleriesAPI.list(params);
      setGalleries(res.data || []);
    } catch (err) {
      console.error('Error loading galleries', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => loadGalleries();

  return (
    <div className="space-y-6 max-w-5xl mx-auto" data-testid="galleries-page">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate('/')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Galerias Parceiras</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">Encontre galerias físicas que apoiam projetos culturais</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <Input
            placeholder="Buscar por cidade..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            className="pl-10"
            data-testid="gallery-search-input"
          />
        </div>
        <Select value={stateFilter} onValueChange={setStateFilter}>
          <SelectTrigger className="w-full sm:w-32" data-testid="gallery-state-filter">
            <SelectValue placeholder="Estado" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todos</SelectItem>
            {BRAZILIAN_STATES.map(s => (
              <SelectItem key={s} value={s}>{s}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button onClick={handleSearch} data-testid="gallery-search-btn">
          <Search className="w-4 h-4 mr-1" />
          Buscar
        </Button>
      </div>

      {/* Gallery List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-44 bg-gray-100 dark:bg-gray-800 animate-pulse rounded-lg" />
          ))}
        </div>
      ) : galleries.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Building2 className="w-12 h-12 mx-auto text-gray-300 mb-3" />
            <p className="text-gray-500 dark:text-gray-400">Nenhuma galeria encontrada</p>
            <p className="text-sm text-gray-400 mt-1">Tente ajustar os filtros ou cadastre uma nova galeria</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {galleries.map(g => (
            <Card key={g.id} className="hover:shadow-md transition-shadow cursor-pointer" data-testid="gallery-card">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <CardTitle className="text-base">{g.name}</CardTitle>
                  {g.state && <Badge variant="outline">{g.state}</Badge>}
                </div>
              </CardHeader>
              <CardContent className="space-y-2">
                {g.description && <p className="text-sm text-gray-600 dark:text-gray-300 line-clamp-2">{g.description}</p>}
                <div className="flex flex-wrap gap-1">
                  {(g.categories || []).map(c => (
                    <Badge key={c} variant="secondary" className="text-[10px]">{c}</Badge>
                  ))}
                </div>
                <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400 pt-1">
                  {g.city && (
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3 h-3" />
                      {g.city}{g.state ? `, ${g.state}` : ''}
                    </span>
                  )}
                  {g.phone && (
                    <span className="flex items-center gap-1">
                      <Phone className="w-3 h-3" />
                      {g.phone}
                    </span>
                  )}
                  {g.website && (
                    <a href={g.website} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-verde-500 hover:underline">
                      <Globe className="w-3 h-3" />
                      Site
                    </a>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export default GalleriesPage;
