import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Label } from './ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Palette, Theater, Music, Film, Book, Hammer, Monitor, Building2 } from 'lucide-react';
import { categoriesAPI } from '../api/mecenas';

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

const CategorySelector = ({ 
  value = {}, 
  onChange, 
  showTags = true,
  showClassificacao = true,
  showTipoProjeto = true 
}) => {
  const [categories, setCategories] = useState({});
  const [tags, setTags] = useState([]);
  const [classificacoes, setClassificacoes] = useState([]);
  const [loading, setLoading] = useState(true);
  
  const [selectedCategory, setSelectedCategory] = useState(value.categoria || '');
  const [selectedSubcategory, setSelectedSubcategory] = useState(value.subcategoria || '');
  const [selectedTipoProjeto, setSelectedTipoProjeto] = useState(value.tipo_projeto || '');
  const [selectedClassificacao, setSelectedClassificacao] = useState(value.classificacao_cultural || '');
  const [selectedTags, setSelectedTags] = useState(value.tags || []);

  useEffect(() => {
    loadCategories();
  }, []);

  useEffect(() => {
    // Notify parent of changes
    onChange?.({
      categoria: selectedCategory,
      subcategoria: selectedSubcategory,
      tipo_projeto: selectedTipoProjeto,
      classificacao_cultural: selectedClassificacao,
      tags: selectedTags
    });
  }, [selectedCategory, selectedSubcategory, selectedTipoProjeto, selectedClassificacao, selectedTags]);

  const loadCategories = async () => {
    try {
      const response = await categoriesAPI.list();
      setCategories(response.data.categories || {});
      setTags(response.data.tags || []);
      setClassificacoes(response.data.classificacao_cultural || []);
    } catch (error) {
      console.error('Error loading categories:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCategoryChange = (cat) => {
    setSelectedCategory(cat);
    setSelectedSubcategory('');
    setSelectedTipoProjeto('');
  };

  const toggleTag = (tag) => {
    setSelectedTags(prev => 
      prev.includes(tag) 
        ? prev.filter(t => t !== tag)
        : [...prev, tag]
    );
  };

  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  const currentCategory = categories[selectedCategory];

  return (
    <div className="space-y-6">
      {/* Categoria Principal */}
      <div className="space-y-3">
        <Label className="text-base font-semibold">Categoria Principal *</Label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {Object.entries(categories).map(([key, cat]) => {
            const Icon = CATEGORY_ICONS[key] || Palette;
            const isSelected = selectedCategory === key;
            return (
              <Button
                key={key}
                type="button"
                variant={isSelected ? 'default' : 'outline'}
                className={`flex flex-col h-auto py-3 ${isSelected ? 'bg-verde-600' : ''}`}
                onClick={() => handleCategoryChange(key)}
              >
                <Icon className="w-5 h-5 mb-1" />
                <span className="text-xs">{cat.name}</span>
              </Button>
            );
          })}
        </div>
      </div>

      {/* Subcategoria */}
      {currentCategory && (
        <div className="space-y-3">
          <Label className="text-base font-semibold">Subcategoria</Label>
          <Select value={selectedSubcategory} onValueChange={setSelectedSubcategory}>
            <SelectTrigger>
              <SelectValue placeholder="Selecione uma subcategoria" />
            </SelectTrigger>
            <SelectContent>
              {Object.entries(currentCategory.subcategories || {}).map(([key, name]) => (
                <SelectItem key={key} value={key}>{name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Tipo de Projeto */}
      {showTipoProjeto && currentCategory && currentCategory.tipos_projeto && (
        <div className="space-y-3">
          <Label className="text-base font-semibold">Tipo de Projeto</Label>
          <Select value={selectedTipoProjeto} onValueChange={setSelectedTipoProjeto}>
            <SelectTrigger>
              <SelectValue placeholder="Selecione o tipo de projeto" />
            </SelectTrigger>
            <SelectContent>
              {currentCategory.tipos_projeto.map((tipo) => (
                <SelectItem key={tipo} value={tipo}>{tipo}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Classificação Cultural */}
      {showClassificacao && classificacoes.length > 0 && (
        <div className="space-y-3">
          <Label className="text-base font-semibold">Classificação Cultural</Label>
          <p className="text-xs text-gray-500 dark:text-gray-400">Útil para editais e incentivos culturais</p>
          <div className="grid grid-cols-2 gap-2">
            {classificacoes.map((cls) => {
              const isSelected = selectedClassificacao === cls.id;
              return (
                <Button
                  key={cls.id}
                  type="button"
                  variant={isSelected ? 'default' : 'outline'}
                  className={`justify-start ${isSelected ? 'bg-blue-600' : ''}`}
                  onClick={() => setSelectedClassificacao(isSelected ? '' : cls.id)}
                >
                  <span className="mr-2">{cls.icon}</span>
                  {cls.name}
                </Button>
              );
            })}
          </div>
        </div>
      )}

      {/* Tags */}
      {showTags && tags.length > 0 && (
        <div className="space-y-3">
          <Label className="text-base font-semibold">Tags Culturais</Label>
          <p className="text-xs text-gray-500 dark:text-gray-400">Selecione tags que descrevem seu projeto (melhora busca e recomendação)</p>
          <div className="flex flex-wrap gap-2">
            {tags.map((tag) => {
              const isSelected = selectedTags.includes(tag);
              return (
                <Badge
                  key={tag}
                  variant={isSelected ? 'default' : 'outline'}
                  className={`cursor-pointer transition-all ${
                    isSelected 
                      ? 'bg-verde-600 hover:bg-verde-700' 
                      : 'hover:bg-verde-50 dark:hover:bg-verde-900'
                  }`}
                  onClick={() => toggleTag(tag)}
                >
                  {tag}
                </Badge>
              );
            })}
          </div>
          {selectedTags.length > 0 && (
            <p className="text-xs text-verde-600 dark:text-verde-300">{selectedTags.length} tag(s) selecionada(s)</p>
          )}
        </div>
      )}
    </div>
  );
};

export default CategorySelector;
