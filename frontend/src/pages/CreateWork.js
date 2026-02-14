import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { ArrowLeft, Upload, Book, Music, Palette, Theater, Film } from 'lucide-react';
import { toast } from 'sonner';
import { worksAPI, campaignsAPI, categoriesAPI } from '../api/mecenas';
import DemoUpload from '../components/DemoUpload';

const CATEGORY_ICONS = {
  VISUAL: Palette,
  PERFORMANCE: Theater,
  NARRATIVA: Book,
  AUDIOVISUAL: Film,
};

const CreateWork = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading, isAuthor } = useAuth();
  const [loading, setLoading] = useState(false);
  const [categories, setCategories] = useState({});
  const [subcategories, setSubcategories] = useState([]);
  const [createdWorkId, setCreatedWorkId] = useState(null);
  const [formData, setFormData] = useState({
    titulo: '',
    categoria: '',
    subcategoria: '',
    descricao: '',
    metaBrl: '',
    minPledgeBrl: '',
    deadlineDays: '30',
  });

  useEffect(() => {
    if (authLoading) return;
    
    if (!user || !isAuthor()) {
      toast.error('Apenas autores podem criar obras');
      navigate('/');
      return;
    }
    loadCategories();
  }, [user, authLoading, isAuthor, navigate]);

  useEffect(() => {
    if (formData.categoria) {
      loadSubcategories(formData.categoria);
    } else {
      setSubcategories([]);
      setFormData(prev => ({ ...prev, subcategoria: '' }));
    }
  }, [formData.categoria]);

  const loadCategories = async () => {
    try {
      const response = await categoriesAPI.list();
      setCategories(response.data.categories || {});
    } catch (error) {
      console.error('Erro ao carregar categorias:', error);
      // Fallback categories
      setCategories({
        VISUAL: { name: "Artes Visuais", subcategories: ["Pintura", "Escultura", "Fotografia"] },
        PERFORMANCE: { name: "Performance", subcategories: ["Dança", "Teatro", "Circo"] },
        NARRATIVA: { name: "Narrativa", subcategories: ["Romance", "Conto", "Poesia"] },
        AUDIOVISUAL: { name: "Audiovisual", subcategories: ["Música", "Cinema", "Documentário"] }
      });
    }
  };

  const loadSubcategories = async (categoryType) => {
    try {
      const response = await categoriesAPI.getSubcategories(categoryType);
      setSubcategories(response.data.subcategories || []);
    } catch (error) {
      // Use local data from categories
      if (categories[categoryType]) {
        setSubcategories(categories[categoryType].subcategories || []);
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.titulo || !formData.categoria || !formData.descricao) {
      toast.error('Preencha todos os campos obrigatórios');
      return;
    }

    setLoading(true);
    try {
      const workData = {
        titulo: formData.titulo,
        categoria: formData.categoria,
        subcategoria: formData.subcategoria || null,
        descricao: formData.descricao,
      };

      const workResponse = await worksAPI.create(workData);
      const newWorkId = workResponse.data.id;
      setCreatedWorkId(newWorkId);
      toast.success('Obra criada com sucesso!');
      
      // Criar campanha se os dados foram preenchidos
      if (formData.metaBrl && formData.minPledgeBrl) {
        try {
          const campaignData = {
            work_id: newWorkId,
            meta_brl: parseInt(formData.metaBrl) * 100, // converter para centavos
            min_pledge_brl: parseInt(formData.minPledgeBrl) * 100,
            deadline_days: parseInt(formData.deadlineDays) || 30,
          };
          await campaignsAPI.create(campaignData);
          toast.success('Campanha criada com sucesso!');
        } catch (error) {
          console.error('Erro ao criar campanha:', error);
          toast.warning('Obra criada, mas houve erro ao criar a campanha');
        }
      }
      
      navigate('/author/dashboard');
    } catch (error) {
      console.error('Erro ao criar obra:', error);
      toast.error(error.response?.data?.detail || 'Erro ao criar obra. Tente novamente.');
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  return (
    <div className="max-w-3xl mx-auto">
      <Button variant="ghost" onClick={() => navigate(-1)} className="mb-4">
        <ArrowLeft className="w-4 h-4 mr-2" />
        Voltar
      </Button>

      <Card>
        <CardHeader>
          <CardTitle className="text-3xl">Criar Nova Obra</CardTitle>
          <CardDescription>
            Compartilhe seu projeto cultural e conecte-se com apoiadores
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Informações Básicas */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Informações da Obra</h3>

              <div className="space-y-2">
                <Label htmlFor="titulo">Título *</Label>
                <Input
                  id="titulo"
                  name="titulo"
                  placeholder="Título da sua obra"
                  value={formData.titulo}
                  onChange={handleChange}
                  required
                  data-testid="work-title-input"
                />
              </div>

              <div className="space-y-2">
                <Label>Categoria *</Label>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(categories).map(([key, cat]) => {
                    const Icon = CATEGORY_ICONS[key] || Book;
                    const isSelected = formData.categoria === key;
                    return (
                      <button
                        key={key}
                        type="button"
                        onClick={() => setFormData(prev => ({ ...prev, categoria: key, subcategoria: '' }))}
                        className={`p-4 rounded-lg border-2 transition-all text-center ${
                          isSelected
                            ? 'border-purple-600 bg-purple-50 text-purple-600'
                            : 'border-gray-200 hover:border-purple-300'
                        }`}
                      >
                        <Icon className="w-8 h-8 mx-auto mb-2" />
                        <span className="text-sm font-medium">{cat.name}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {subcategories.length > 0 && (
                <div className="space-y-2">
                  <Label htmlFor="subcategoria">Subcategoria</Label>
                  <select
                    id="subcategoria"
                    name="subcategoria"
                    value={formData.subcategoria}
                    onChange={handleChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                    data-testid="work-subcategory-select"
                  >
                    <option value="">Selecione uma subcategoria (opcional)</option>
                    {subcategories.map((sub) => (
                      <option key={sub} value={sub}>
                        {sub}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="descricao">Descrição *</Label>
                <Textarea
                  id="descricao"
                  name="descricao"
                  placeholder="Descreva seu projeto, objetivos e como os fundos serão utilizados..."
                  value={formData.descricao}
                  onChange={handleChange}
                  required
                  rows={6}
                  data-testid="work-description-input"
                />
              </div>
            </div>

            {/* Meta de Financiamento */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Meta de Financiamento</h3>
              <p className="text-sm text-gray-500">
                Preencha para criar automaticamente uma campanha de financiamento coletivo
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="metaBrl">Meta Total (R$)</Label>
                  <Input
                    id="metaBrl"
                    name="metaBrl"
                    type="number"
                    placeholder="20000"
                    value={formData.metaBrl}
                    onChange={handleChange}
                    data-testid="campaign-goal-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="minPledgeBrl">Doação Mínima (R$)</Label>
                  <Input
                    id="minPledgeBrl"
                    name="minPledgeBrl"
                    type="number"
                    placeholder="50"
                    value={formData.minPledgeBrl}
                    onChange={handleChange}
                    data-testid="min-pledge-input"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="deadlineDays">Prazo da Campanha (dias)</Label>
                <Input
                  id="deadlineDays"
                  name="deadlineDays"
                  type="number"
                  value={formData.deadlineDays}
                  onChange={handleChange}
                  min="1"
                  max="90"
                />
              </div>
            </div>

            {/* Submit */}
            <div className="flex space-x-4 pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate(-1)}
                className="flex-1"
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                disabled={loading}
                className="flex-1 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
                data-testid="create-work-submit-btn"
              >
                {loading ? 'Criando...' : 'Publicar Obra'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default CreateWork;
