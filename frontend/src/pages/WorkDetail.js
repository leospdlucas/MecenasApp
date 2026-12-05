import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Avatar, AvatarFallback } from '../components/ui/avatar';
import { Badge } from '../components/ui/badge';
import { Calendar, Target, Users, Heart, Share2, ArrowLeft, FileText, BadgeCheck, ChevronDown } from 'lucide-react';
import Markdown from '../components/Markdown';
import CoverImage from '../components/CoverImage';
import { categoryLabel } from '../lib/categories';
import { toast } from 'sonner';
import { campaignsAPI, worksAPI } from '../api/mecenas';
import DemoViewer from '../components/DemoViewer';
import FollowButton from '../components/FollowButton';
import CommentsSection from '../components/CommentsSection';
import ShareButton from '../components/ShareButton';
import CampaignGoals from '../components/CampaignGoals';
import CampaignUpdates from '../components/CampaignUpdates';
import PixPaymentDialog from '../components/PixPaymentDialog';
import axios from 'axios';

/** Extrai o ID do vídeo de uma URL do YouTube (watch?v=, youtu.be/, /embed/). */
const youtubeEmbedUrl = (url) => {
  if (!url) return null;
  const m = url.match(/(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([\w-]{11})/);
  return m ? `https://www.youtube.com/embed/${m[1]}` : null;
};

const WorkDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [donationAmount, setDonationAmount] = useState('');
  const [extendDate, setExtendDate] = useState('');
  const [extending, setExtending] = useState(false);
  const [showPix, setShowPix] = useState(false);
  const [pixData, setPixData] = useState(null);
  const [demos, setDemos] = useState([]);
  const [loadingDemos, setLoadingDemos] = useState(true);
  const [work, setWork] = useState(null);
  const [campaign, setCampaign] = useState(null);
  const [loadingWork, setLoadingWork] = useState(true);

  const loadWork = useCallback(async (workId) => {
    try {
      const response = await axios.get(
        `${process.env.REACT_APP_BACKEND_URL}/api/works/${workId}`
      );
      const workData = response.data;
      setWork({
        id: workData.id,
        titulo: workData.titulo,
        categoria: workData.categoria,
        subcategoria: workData.subcategoria,
        descricao: workData.descricao,
        cover_url: workData.cover_url,
        cover_credit: workData.cover_credit,
        cover_credit_url: workData.cover_credit_url,
        video_url: workData.video_url,
        autor: {
          id: workData.author_id,
          nome: workData.author?.name || workData.author?.email?.split('@')[0] || 'Autor',
          email: workData.author?.email || '',
          verified: workData.author?.kyc_verified === true
        }
      });
      
      // Buscar campanha se existir
      if (workData.campaign_id) {
        try {
          const campResponse = await axios.get(
            `${process.env.REACT_APP_BACKEND_URL}/api/campaigns/${workData.campaign_id}`
          );
          setCampaign(campResponse.data);
        } catch (error) {
          console.error('Error loading campaign:', error);
        }
      }
    } catch (error) {
      console.error('Error loading work:', error);
      setWork({
        id: workId,
        titulo: 'Obra não encontrada',
        categoria: 'Desconhecida',
        descricao: 'Esta obra não foi encontrada no sistema.',
        autor: { id: null, nome: 'Desconhecido', email: '' }
      });
    } finally {
      setLoadingWork(false);
    }
  }, []);

  const loadDemos = useCallback(async (workId) => {
    try {
      const response = await axios.get(
        `${process.env.REACT_APP_BACKEND_URL}/api/works/${workId}/demos`
      );
      setDemos(response.data);
    } catch (error) {
      console.error('Error loading demos:', error);
    } finally {
      setLoadingDemos(false);
    }
  }, []);

  useEffect(() => {
    loadWork(id);
    loadDemos(id);
  }, [id, loadWork, loadDemos]);

  // Calcular valores da campanha
  const raisedAmount = campaign?.raised_brl || 0;
  const goalAmount = campaign?.meta_brl || 0;
  const progress = goalAmount > 0 ? (raisedAmount / goalAmount) * 100 : 0;
  const minPledge = campaign?.min_pledge_brl || 1000; // R$10 default
  const backersCount = campaign?.backers_count || 0;
  
  // Calcular dias restantes
  const deadlineAt = campaign?.deadline_at ? new Date(campaign.deadline_at) : new Date(Date.now() + 30 * 24 * 60 * 60 * 1000);
  const daysLeft = Math.max(0, Math.ceil((deadlineAt - new Date()) / (1000 * 60 * 60 * 24)));

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  // Valida e devolve o valor em centavos, ou null se inválido (com toast).
  const validateDonation = () => {
    if (!user) {
      toast.error('Faça login para apoiar este projeto');
      return null;
    }
    if (!campaign) {
      toast.error('Esta obra não possui campanha ativa');
      return null;
    }
    const amount = parseInt(donationAmount) * 100;
    if (!amount || amount < minPledge) {
      toast.error(`O valor mínimo de doação é ${formatCurrency(minPledge)}`);
      return null;
    }
    return amount;
  };

  const handleExtend = async () => {
    if (!extendDate) {
      toast.error('Escolha a nova data de término');
      return;
    }
    setExtending(true);
    try {
      // Envia a data como fim do dia escolhido (ISO), para a campanha valer o dia inteiro.
      const iso = new Date(`${extendDate}T23:59:59`).toISOString();
      await axios.post(
        `${process.env.REACT_APP_BACKEND_URL}/api/campaigns/${campaign.id}/extend`,
        { deadline_at: iso }
      );
      toast.success('Prazo prolongado!');
      setExtendDate('');
      loadWork(id);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Não foi possível prolongar o prazo');
    } finally {
      setExtending(false);
    }
  };

  const handleDonate = async () => {
    const amount = validateDonation();
    if (amount == null) return;

    setLoading(true);
    try {
      const response = await campaignsAPI.createCheckout(campaign.id, amount);
      if (response.data.url) {
        toast.success('Redirecionando para pagamento...');
        window.location.href = response.data.url;
      }
    } catch (error) {
      console.error('Erro ao criar checkout:', error);
      toast.error('Erro ao processar doação. Tente novamente.');
    } finally {
      setLoading(false);
    }
  };

  const handleDonatePix = async () => {
    const amount = validateDonation();
    if (amount == null) return;

    setLoading(true);
    try {
      const response = await campaignsAPI.createPix(campaign.id, amount);
      setPixData(response.data);
      setShowPix(true);
    } catch (error) {
      console.error('Erro ao gerar PIX:', error);
      toast.error(error.response?.data?.detail || 'Erro ao gerar cobrança PIX. Tente novamente.');
    } finally {
      setLoading(false);
    }
  };

  // Loading state
  if (loadingWork) {
    return (
      <div className="max-w-6xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)} className="mb-4">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div className="flex justify-center py-20">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
        </div>
      </div>
    );
  }

  if (!work) {
    return (
      <div className="max-w-6xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)} className="mb-4">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500 dark:text-gray-400 text-lg">Obra não encontrada</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <Button variant="ghost" onClick={() => navigate(-1)} className="mb-4">
        <ArrowLeft className="w-4 h-4 mr-2" />
        Voltar
      </Button>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader>
              <CoverImage
                src={work.cover_url}
                alt={`Capa de ${work.titulo}`}
                categoria={work.categoria}
                className="w-full h-96 rounded-lg mb-4"
                iconClassName="text-9xl"
              />
              {work.cover_url && work.cover_credit && (
                <p className="-mt-2 mb-4 text-xs text-gray-500 dark:text-gray-400" data-testid="cover-credit">
                  {work.cover_credit_url ? (
                    <a href={work.cover_credit_url} target="_blank" rel="noreferrer" className="hover:underline">
                      {work.cover_credit}
                    </a>
                  ) : work.cover_credit}
                </p>
              )}
              <div className="flex items-start justify-between">
                <div>
                  <CardTitle className="text-3xl mb-2">{work.titulo}</CardTitle>
                  <div className="flex items-center flex-wrap gap-3 mb-4">
                    <Badge variant="secondary">{categoryLabel(work.categoria)}</Badge>
                    <div className="flex items-center space-x-2 text-gray-600 dark:text-gray-300">
                      <Avatar className="w-6 h-6">
                        <AvatarFallback className="text-xs">MS</AvatarFallback>
                      </Avatar>
                      <span className="text-sm">por {work.autor.nome}</span>
                      {work.autor.verified && (
                        <span
                          className="inline-flex items-center gap-1 text-xs font-medium text-verde-700 dark:text-verde-200 bg-verde-100 dark:bg-verde-900 px-2 py-0.5 rounded-full"
                          title="Criador com identidade verificada (KYC)"
                          data-testid="verified-badge"
                        >
                          <BadgeCheck className="w-3.5 h-3.5" />
                          Verificado
                        </span>
                      )}
                    </div>
                    <FollowButton 
                      authorId={work.autor.id || "mock-author-id"} 
                      authorName={work.autor.nome}
                      showCount={true}
                    />
                  </div>
                </div>
                <div className="flex space-x-2">
                  <Button variant="outline" size="icon">
                    <Heart className="w-4 h-4" />
                  </Button>
                  <ShareButton 
                    title={work.titulo}
                    description={work.descricao?.substring(0, 120)}
                  />
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="about" className="w-full">
                <TabsList className="grid w-full grid-cols-4">
                  <TabsTrigger value="about">Sobre</TabsTrigger>
                  <TabsTrigger value="demos">Demos ({demos.length})</TabsTrigger>
                  <TabsTrigger value="updates">Atualizações</TabsTrigger>
                  <TabsTrigger value="backers">Apoiadores</TabsTrigger>
                </TabsList>
                <TabsContent value="about" className="space-y-4">
                  {youtubeEmbedUrl(work.video_url) && (
                    <div className="aspect-video w-full overflow-hidden rounded-lg">
                      <iframe
                        src={youtubeEmbedUrl(work.video_url)}
                        title={`Vídeo de ${work.titulo}`}
                        className="w-full h-full"
                        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                        allowFullScreen
                        data-testid="work-video"
                      />
                    </div>
                  )}
                  <div>
                    <h3 className="text-xl font-semibold mb-3">Sobre o Projeto</h3>
                    <div data-testid="work-description">
                      <Markdown>{work.descricao || ''}</Markdown>
                    </div>
                  </div>
                  {campaign?.faq?.length > 0 && (
                    <div data-testid="work-faq">
                      <h3 className="text-xl font-semibold mb-3">Perguntas frequentes</h3>
                      <div className="space-y-2">
                        {campaign.faq.map((item, i) => (
                          <details key={i} className="group border border-gray-200 dark:border-gray-700 rounded-lg">
                            <summary className="flex items-center justify-between cursor-pointer list-none px-4 py-3 font-medium text-gray-800 dark:text-gray-100">
                              {item.question}
                              <ChevronDown className="w-4 h-4 transition-transform group-open:rotate-180" />
                            </summary>
                            <p className="px-4 pb-3 text-gray-600 dark:text-gray-300 leading-relaxed">{item.answer}</p>
                          </details>
                        ))}
                      </div>
                    </div>
                  )}
                </TabsContent>
                <TabsContent value="demos" className="space-y-4">
                  {loadingDemos ? (
                    <div className="text-center py-8">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-verde-600 mx-auto"></div>
                    </div>
                  ) : demos.length > 0 ? (
                    <div className="space-y-4">
                      {demos.map((demo) => (
                        <DemoViewer key={demo.id} demoId={demo.id} demo={demo} />
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <FileText className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                      <p className="text-gray-500 dark:text-gray-400">Nenhum demo disponível ainda</p>
                    </div>
                  )}
                </TabsContent>
                <TabsContent value="updates">
                  <CampaignUpdates
                    campaignId={campaign?.id}
                    workAuthorId={work?.autor?.id}
                    currentUser={user}
                  />
                </TabsContent>
                <TabsContent value="backers">
                  <p className="text-gray-500 dark:text-gray-400 text-center py-8">{backersCount} apoiadores</p>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>

          {/* Comments */}
          <Card>
            <CardContent className="pt-6">
              <CommentsSection workId={id} />
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          <Card className="sticky top-4">
            <CardHeader>
              <CardTitle>Apoie Este Projeto</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              {campaign ? (
                <>
                  <div>
                    <div className="flex justify-between items-baseline mb-2">
                      <span className="text-3xl font-bold text-verde-600 dark:text-verde-300">
                        {formatCurrency(raisedAmount)}
                      </span>
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        de {formatCurrency(goalAmount)}
                      </span>
                    </div>
                    <Progress value={progress} className="h-3 mb-2" />
                    <p className="text-sm text-gray-600 dark:text-gray-300">{Math.round(progress)}% alcançado</p>
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div className="flex items-center space-x-2 text-gray-600 dark:text-gray-300">
                      <Users className="w-4 h-4" />
                      <div>
                        <p className="font-semibold">{backersCount}</p>
                        <p className="text-xs">apoiadores</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2 text-gray-600 dark:text-gray-300">
                      <Calendar className="w-4 h-4" />
                      <div>
                        <p className="font-semibold">{daysLeft}</p>
                        <p className="text-xs">dias restantes</p>
                      </div>
                    </div>
                  </div>

                  <div className="border-t pt-4 space-y-3">
                    <div>
                      <label className="text-sm font-medium mb-2 block">Valor da Doação (R$)</label>
                      <Input
                        type="number"
                        placeholder={`Mínimo: ${formatCurrency(minPledge)}`}
                        value={donationAmount}
                        onChange={(e) => setDonationAmount(e.target.value)}
                        min={minPledge / 100}
                        data-testid="donation-input"
                      />
                    </div>
                    <Button
                      onClick={handleDonate}
                      disabled={loading}
                      className="w-full bg-gradient-to-r from-verde-700 to-verde-600 hover:from-verde-700 hover:to-blue-700"
                      data-testid="donate-btn"
                    >
                      {loading ? 'Processando...' : 'Apoiar com Cartão'}
                    </Button>
                    <Button
                      onClick={handleDonatePix}
                      disabled={loading}
                      variant="outline"
                      className="w-full border-verde-300 text-verde-700 dark:text-verde-200 hover:bg-verde-50 dark:hover:bg-verde-900"
                      data-testid="donate-pix-btn"
                    >
                      {loading ? 'Processando...' : 'Pagar com PIX'}
                    </Button>
                    <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
                      Cartão via Stripe · PIX via Asaas
                    </p>
                    <PixPaymentDialog
                      open={showPix}
                      onOpenChange={setShowPix}
                      pixData={pixData}
                      onPaid={() => loadWork(id)}
                    />
                  </div>

                  {user && work?.autor?.id === user.id && campaign.status === 'ACTIVE' && (
                    <div className="border-t pt-4 space-y-2" data-testid="extend-deadline">
                      <label className="text-sm font-medium flex items-center gap-2">
                        <Calendar className="w-4 h-4" /> Prolongar prazo (só você vê)
                      </label>
                      <div className="flex gap-2">
                        <Input
                          type="date"
                          value={extendDate}
                          onChange={(e) => setExtendDate(e.target.value)}
                          data-testid="extend-date-input"
                        />
                        <Button variant="outline" onClick={handleExtend} disabled={extending} data-testid="extend-btn">
                          {extending ? '...' : 'Prolongar'}
                        </Button>
                      </div>
                      <p className="text-xs text-gray-400">A nova data precisa ser posterior ao prazo atual.</p>
                    </div>
                  )}
                </>
              ) : (
                <div className="text-center py-6">
                  <p className="text-gray-500 dark:text-gray-400">Esta obra não possui campanha ativa no momento.</p>
                  <p className="text-sm text-gray-400 mt-2">Volte em breve para apoiar!</p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Campaign Sub-Goals */}
          {campaign && <CampaignGoals campaignId={campaign.id} />}
        </div>
      </div>
    </div>
  );
};

export default WorkDetail;
