import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { 
  Trophy, Star, TrendingUp, Heart, Target, ArrowLeft,
  Award, Crown, Gem, Medal, Shield
} from 'lucide-react';
import { toast } from 'sonner';
import { usersAPI } from '../api/mecenas';

const REPUTATION_LEVELS = [
  { 
    id: 'standard', 
    name: 'Standard', 
    icon: Shield, 
    color: 'text-gray-500 dark:text-gray-400',
    bgColor: 'bg-gray-100 dark:bg-gray-800',
    borderColor: 'border-gray-300 dark:border-gray-600',
    minDonated: 0,
    minCampaigns: 0
  },
  { 
    id: 'bronze', 
    name: 'Bronze', 
    icon: Medal, 
    color: 'text-amber-600 dark:text-amber-300',
    bgColor: 'bg-amber-100 dark:bg-amber-900',
    borderColor: 'border-amber-300',
    minDonated: 100000, // R$ 1.000
    minCampaigns: 3
  },
  { 
    id: 'silver', 
    name: 'Silver', 
    icon: Star, 
    color: 'text-slate-500',
    bgColor: 'bg-slate-100',
    borderColor: 'border-slate-300',
    minDonated: 500000, // R$ 5.000
    minCampaigns: 10
  },
  { 
    id: 'gold', 
    name: 'Gold', 
    icon: Crown, 
    color: 'text-yellow-600 dark:text-yellow-300',
    bgColor: 'bg-yellow-100 dark:bg-yellow-900',
    borderColor: 'border-yellow-300',
    minDonated: 2000000, // R$ 20.000
    minCampaigns: 25
  },
  { 
    id: 'diamond', 
    name: 'Diamond', 
    icon: Gem, 
    color: 'text-blue-500',
    bgColor: 'bg-blue-100 dark:bg-blue-900',
    borderColor: 'border-blue-300',
    minDonated: 5000000, // R$ 50.000
    minCampaigns: 50
  },
];

const ReputationPage = () => {
  const navigate = useNavigate();
  const { userId } = useParams();
  const { user, loading: authLoading } = useAuth();
  const [reputation, setReputation] = useState(null);
  const [loading, setLoading] = useState(true);

  const targetUserId = userId || user?.id;

  useEffect(() => {
    if (authLoading) return;
    
    if (!user && !userId) {
      toast.error('Faça login para ver sua reputação');
      navigate('/');
      return;
    }
    
    if (targetUserId) {
      loadReputation();
    }
  }, [user, authLoading, targetUserId, navigate]);

  const loadReputation = async () => {
    try {
      const response = await usersAPI.getReputation(targetUserId);
      setReputation(response.data);
    } catch (error) {
      console.error('Error loading reputation:', error);
      toast.error('Erro ao carregar reputação');
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const getCurrentLevelIndex = () => {
    if (!reputation) return 0;
    return REPUTATION_LEVELS.findIndex(l => l.id === reputation.reputation_level);
  };

  const getNextLevel = () => {
    const currentIndex = getCurrentLevelIndex();
    if (currentIndex >= REPUTATION_LEVELS.length - 1) return null;
    return REPUTATION_LEVELS[currentIndex + 1];
  };

  const getProgressToNextLevel = () => {
    const nextLevel = getNextLevel();
    if (!nextLevel || !reputation) return { donated: 100, campaigns: 100 };

    const donatedProgress = Math.min(100, (reputation.total_donated_brl / nextLevel.minDonated) * 100);
    const campaignsProgress = Math.min(100, (reputation.campaigns_funded / nextLevel.minCampaigns) * 100);

    return { donated: donatedProgress, campaigns: campaignsProgress };
  };

  if (authLoading || loading) {
    return (
      <div className="max-w-4xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  if (!reputation) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <Card>
          <CardContent className="py-12 text-center">
            <Trophy className="w-16 h-16 mx-auto mb-4 text-gray-300" />
            <p className="text-gray-500 dark:text-gray-400">Dados de reputação não encontrados</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const currentLevel = REPUTATION_LEVELS.find(l => l.id === reputation.reputation_level) || REPUTATION_LEVELS[0];
  const CurrentIcon = currentLevel.icon;
  const nextLevel = getNextLevel();
  const progress = getProgressToNextLevel();

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div>
          <h1 className="text-3xl font-bold flex items-center">
            <Trophy className="w-8 h-8 mr-2 text-verde-600 dark:text-verde-300" />
            Sistema de Reputação
          </h1>
          <p className="text-gray-600 dark:text-gray-300">
            {userId ? 'Reputação do usuário' : 'Sua jornada no Mecenas'}
          </p>
        </div>
      </div>

      {/* Current Level Card */}
      <Card className={`border-2 ${currentLevel.borderColor}`}>
        <CardHeader className="text-center">
          <div className={`w-24 h-24 mx-auto rounded-full ${currentLevel.bgColor} flex items-center justify-center mb-4`}>
            <CurrentIcon className={`w-12 h-12 ${currentLevel.color}`} />
          </div>
          <CardTitle className="text-2xl">
            Nível: <span className={currentLevel.color}>{currentLevel.name}</span>
          </CardTitle>
          <CardDescription>
            {reputation.user_email}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-6 text-center">
            <div className="space-y-2">
              <p className="text-3xl font-bold text-verde-600 dark:text-verde-300">
                {formatCurrency(reputation.total_donated_brl)}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400">Total Doado</p>
            </div>
            <div className="space-y-2">
              <p className="text-3xl font-bold text-blue-600 dark:text-blue-300">
                {reputation.campaigns_funded}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400">Campanhas Apoiadas</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Progress to Next Level */}
      {nextLevel && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <TrendingUp className="w-5 h-5 mr-2 text-green-500" />
              Progresso para {nextLevel.name}
            </CardTitle>
            <CardDescription>
              Complete os requisitos abaixo para subir de nível
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="flex items-center">
                  <Heart className="w-4 h-4 mr-2 text-red-500" />
                  Doações
                </span>
                <span>
                  {formatCurrency(reputation.total_donated_brl)} / {formatCurrency(nextLevel.minDonated)}
                </span>
              </div>
              <Progress value={progress.donated} className="h-3" />
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="flex items-center">
                  <Target className="w-4 h-4 mr-2 text-blue-500" />
                  Campanhas Apoiadas
                </span>
                <span>
                  {reputation.campaigns_funded} / {nextLevel.minCampaigns}
                </span>
              </div>
              <Progress value={progress.campaigns} className="h-3" />
            </div>

            <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
              *Apenas uma das condições precisa ser cumprida para subir de nível (exceto Diamond que requer ambas)
            </p>
          </CardContent>
        </Card>
      )}

      {/* All Levels */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Award className="w-5 h-5 mr-2 text-yellow-500" />
            Níveis de Reputação
          </CardTitle>
          <CardDescription>
            Benefícios e requisitos de cada nível
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {REPUTATION_LEVELS.map((level, index) => {
              const LevelIcon = level.icon;
              const isCurrentLevel = level.id === reputation.reputation_level;
              const isUnlocked = index <= getCurrentLevelIndex();

              return (
                <div 
                  key={level.id}
                  className={`p-4 rounded-lg border-2 transition-all ${
                    isCurrentLevel 
                      ? `${level.borderColor} ${level.bgColor}` 
                      : isUnlocked 
                        ? 'border-green-200 bg-green-50 dark:bg-green-950' 
                        : 'border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 opacity-60'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className={`w-10 h-10 rounded-full ${level.bgColor} flex items-center justify-center`}>
                        <LevelIcon className={`w-5 h-5 ${level.color}`} />
                      </div>
                      <div>
                        <p className="font-medium flex items-center">
                          {level.name}
                          {isCurrentLevel && (
                            <Badge className="ml-2 bg-verde-100 dark:bg-verde-900 text-verde-700 dark:text-verde-200">Atual</Badge>
                          )}
                        </p>
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                          {level.minDonated === 0 
                            ? 'Nível inicial'
                            : `${formatCurrency(level.minDonated)}+ OU ${level.minCampaigns}+ campanhas`
                          }
                        </p>
                      </div>
                    </div>
                    {isUnlocked && !isCurrentLevel && (
                      <Badge className="bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200">
                        Desbloqueado
                      </Badge>
                    )}
                  </div>

                  {/* Level Benefits */}
                  <div className="mt-3 ml-13 pl-10">
                    <ul className="text-xs text-gray-600 dark:text-gray-300 space-y-1">
                      {level.id === 'standard' && (
                        <>
                          <li>• Acesso básico à plataforma</li>
                          <li>• Apoiar campanhas</li>
                        </>
                      )}
                      {level.id === 'bronze' && (
                        <>
                          <li>• Badge Bronze no perfil</li>
                          <li>• Prioridade no suporte</li>
                        </>
                      )}
                      {level.id === 'silver' && (
                        <>
                          <li>• Badge Silver exclusivo</li>
                          <li>• Acesso antecipado a novas funcionalidades</li>
                        </>
                      )}
                      {level.id === 'gold' && (
                        <>
                          <li>• Badge Gold premium</li>
                          <li>• Convites para eventos exclusivos</li>
                          <li>• Matching prioritário</li>
                        </>
                      )}
                      {level.id === 'diamond' && (
                        <>
                          <li>• Badge Diamond de elite</li>
                          <li>• Suporte VIP dedicado</li>
                          <li>• Acesso ao Conselho de Mecenas</li>
                          <li>• Taxa reduzida em transações</li>
                        </>
                      )}
                    </ul>
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Call to Action */}
      {!userId && (
        <Card className="bg-gradient-to-r from-verde-700 to-verde-600 text-white">
          <CardContent className="py-8 text-center">
            <h3 className="text-xl font-bold mb-2">Suba de Nível!</h3>
            <p className="text-verde-100 mb-4">
              Apoie artistas e projetos culturais para aumentar sua reputação
            </p>
            <Button 
              variant="secondary"
              onClick={() => navigate('/search')}
            >
              Explorar Projetos
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default ReputationPage;
