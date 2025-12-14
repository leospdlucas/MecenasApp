import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { ArrowLeft, Upload } from 'lucide-react';
import { toast } from 'sonner';
import { worksAPI, campaignsAPI } from '../api/mecenas';

const CreateWork = () => {
  const navigate = useNavigate();
  const { user, isAuthor } = useAuth();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    titulo: '',
    categoria: '',
    descricao: '',
    metaBrl: '',
    minPledgeBrl: '',
    deadlineDays: '30',
  });

  React.useEffect(() => {
    if (!user || !isAuthor()) {
      toast.error('Apenas autores podem criar obras');
      navigate('/');
    }
  }, [user, isAuthor, navigate]);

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
        descricao: formData.descricao,
      };

      const workResponse = await worksAPI.create(workData);
      toast.success('Obra criada com sucesso!');
      
      // Criar campanha se os dados foram preenchidos
      if (formData.metaBrl && formData.minPledgeBrl) {
        try {
          const campaignData = {
            work_id: workResponse.data.id,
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
      toast.error('Erro ao criar obra. Tente novamente.');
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
                <Label htmlFor="categoria">Categoria *</Label>
                <select
                  id="categoria"
                  name="categoria"
                  value={formData.categoria}
                  onChange={handleChange}
                  required
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
                  data-testid="work-category-select"
                >
                  <option value="">Selecione uma categoria</option>
                  <option value="Literatura">Literatura</option>
                  <option value="Música">Música</option>
                  <option value="Teatro">Teatro</option>
                  <option value="Cinema">Cinema</option>
                  <option value="Artes Visuais">Artes Visuais</option>
                  <option value="Dança">Dança</option>
                  <option value="Fotografia">Fotografia</option>
                  <option value="Outros">Outros</option>
                </select>
              </div>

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

            {/* Imagem/Demo */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Materiais de Divulgação</h3>
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
                <Upload className="w-12 h-12 mx-auto text-gray-400 mb-4" />
                <p className="text-gray-600 mb-2">Adicione imagens, vídeos ou demos</p>
                <p className="text-sm text-gray-500 mb-4">PNG, JPG, PDF até 10MB</p>
                <Button type="button" variant="outline">
                  Selecionar Arquivos
                </Button>
              </div>
            </div>

            {/* Meta de Financiamento */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Meta de Financiamento</h3>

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
