import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Avatar, AvatarFallback } from '../components/ui/avatar';
import { 
  Trophy, Star, Medal, Crown, Gem, Shield,
  Heart, Gift, Users, MessageCircle, Video, FileText,
  Target, Flame, Zap, ShieldCheck, ArrowLeft, TrendingUp
} from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const ICON_MAP = {
  'heart': Heart,
  'gift': Gift,
  'crown': Crown,
  'users': Users,
  'message-circle': MessageCircle,
  'video': Video,
  'file-text': FileText,
  'target': Target,
  'star': Star,
  'shield-check': ShieldCheck,
  'flame': Flame,
  'zap': Zap,
};

const CATEGORY_LABELS = {
  'donation': 'Doações',
  'engagement': 'Engajamento',
  'author': 'Artista',
  'account': 'Conta',
  'streak': 'Sequência'
};

const GamificationPage = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [allAchievements, setAllAchievements] = useState([]);
  const [userAchievements, setUserAchievements] = useState(null);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState('all');

  useEffect(() => {
    if (authLoading) return;
    loadData();
  }, [authLoading]);

  const loadData = async () => {
    try {
      // Carregar todas as conquistas
      const achievementsRes = await api.get('/achievements');
      setAllAchievements(achievementsRes.data.achievements || []);

      // Carregar conquistas do usuário (se logado)
      if (user?.id) {
        const userRes = await api.get(`/users/${user.id}/achievements`);
        setUserAchievements(userRes.data);
      }

      // Carregar ranking
      const leaderboardRes = await api.get('/leaderboard?limit=10');
      setLeaderboard(leaderboardRes.data.leaderboard || []);
    } catch (error) {
      console.error('Error loading gamification data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getIcon = (iconName) => {
    const IconComponent = ICON_MAP[iconName] || Trophy;
    return IconComponent;
  };

  const isUnlocked = (achievementId) => {
    if (!userAchievements) return false;
    return userAchievements.achievements.some(a => a.id === achievementId);
  };

  const filteredAchievements = selectedCategory === 'all' 
    ? allAchievements 
    : allAchievements.filter(a => a.category === selectedCategory);

  const getRankBadge = (rank) => {
    if (rank === 1) return { icon: Crown, color: 'text-yellow-500', bg: 'bg-yellow-100 dark:bg-yellow-900' };
    if (rank === 2) return { icon: Medal, color: 'text-gray-400', bg: 'bg-gray-100 dark:bg-gray-800' };
    if (rank === 3) return { icon: Medal, color: 'text-amber-600 dark:text-amber-300', bg: 'bg-amber-100 dark:bg-amber-900' };
    return { icon: Shield, color: 'text-gray-400', bg: 'bg-gray-50 dark:bg-gray-900' };
  };

  const getReputationColor = (level) => {
    const colors = {
      'standard': 'text-gray-500 dark:text-gray-400',
      'bronze': 'text-amber-600 dark:text-amber-300',
      'silver': 'text-slate-500',
      'gold': 'text-yellow-600 dark:text-yellow-300',
      'diamond': 'text-blue-500'
    };
    return colors[level] || colors.standard;
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div>
          <h1 className="text-3xl font-bold flex items-center">
            <Trophy className="w-8 h-8 mr-2 text-verde-600 dark:text-verde-300" />
            Conquistas & Ranking
          </h1>
          <p className="text-gray-600 dark:text-gray-300">Desbloqueie conquistas e suba no ranking!</p>
        </div>
      </div>

      {/* User Stats */}
      {userAchievements && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card className="bg-gradient-to-br from-verde-500 to-verde-600 text-white">
            <CardContent className="pt-6">
              <div className="text-center">
                <p className="text-4xl font-bold">{userAchievements.total_points}</p>
                <p className="text-verde-100">Pontos Totais</p>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-blue-500 to-blue-600 text-white">
            <CardContent className="pt-6">
              <div className="text-center">
                <p className="text-4xl font-bold">{userAchievements.progress.unlocked}</p>
                <p className="text-blue-100">Conquistas</p>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-orange-500 to-orange-600 text-white">
            <CardContent className="pt-6">
              <div className="text-center">
                <p className="text-4xl font-bold">{userAchievements.streak_days}</p>
                <p className="text-orange-100">Dias de Sequência</p>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-green-500 to-green-600 text-white">
            <CardContent className="pt-6">
              <div className="text-center">
                <p className="text-4xl font-bold">{userAchievements.progress.percentage}%</p>
                <p className="text-green-100">Progresso Total</p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      <Tabs defaultValue="achievements" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="achievements">
            <Trophy className="w-4 h-4 mr-2" />
            Conquistas
          </TabsTrigger>
          <TabsTrigger value="leaderboard">
            <TrendingUp className="w-4 h-4 mr-2" />
            Ranking
          </TabsTrigger>
        </TabsList>

        <TabsContent value="achievements" className="space-y-6">
          {/* Category Filter */}
          <div className="flex flex-wrap gap-2">
            <Button
              variant={selectedCategory === 'all' ? 'default' : 'outline'}
              size="sm"
              onClick={() => setSelectedCategory('all')}
            >
              Todas
            </Button>
            {Object.entries(CATEGORY_LABELS).map(([key, label]) => (
              <Button
                key={key}
                variant={selectedCategory === key ? 'default' : 'outline'}
                size="sm"
                onClick={() => setSelectedCategory(key)}
              >
                {label}
              </Button>
            ))}
          </div>

          {/* Achievements Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredAchievements.map((achievement) => {
              const Icon = getIcon(achievement.icon);
              const unlocked = isUnlocked(achievement.id);
              
              return (
                <Card 
                  key={achievement.id}
                  className={`transition-all ${
                    unlocked 
                      ? 'border-green-300 bg-green-50 dark:bg-green-950' 
                      : 'opacity-60 grayscale'
                  }`}
                >
                  <CardContent className="pt-6">
                    <div className="flex items-start space-x-4">
                      <div className={`w-14 h-14 rounded-full flex items-center justify-center ${
                        unlocked ? 'bg-green-100 dark:bg-green-900' : 'bg-gray-100 dark:bg-gray-800'
                      }`}>
                        <Icon className={`w-7 h-7 ${unlocked ? 'text-green-600 dark:text-green-300' : 'text-gray-400'}`} />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <h3 className="font-semibold">{achievement.name}</h3>
                          <Badge variant={unlocked ? 'default' : 'secondary'}>
                            +{achievement.points}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                          {achievement.description}
                        </p>
                        <Badge variant="outline" className="mt-2 text-xs">
                          {CATEGORY_LABELS[achievement.category]}
                        </Badge>
                        {unlocked && (
                          <Badge className="ml-2 mt-2 bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200 text-xs">
                            ✓ Desbloqueado
                          </Badge>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </TabsContent>

        <TabsContent value="leaderboard" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Top 10 Mecenas</CardTitle>
              <CardDescription>
                Os usuários com mais pontos na plataforma
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {leaderboard.map((entry) => {
                  const rankBadge = getRankBadge(entry.rank);
                  const RankIcon = rankBadge.icon;
                  const isCurrentUser = user?.id === entry.user_id;
                  
                  return (
                    <div 
                      key={entry.user_id}
                      className={`flex items-center justify-between p-4 rounded-lg transition-all ${
                        isCurrentUser 
                          ? 'bg-verde-50 dark:bg-verde-950 border-2 border-verde-300' 
                          : 'bg-gray-50 dark:bg-gray-900 hover:bg-gray-100 dark:hover:bg-gray-800'
                      }`}
                    >
                      <div className="flex items-center space-x-4">
                        <div className={`w-10 h-10 rounded-full ${rankBadge.bg} flex items-center justify-center`}>
                          {entry.rank <= 3 ? (
                            <RankIcon className={`w-5 h-5 ${rankBadge.color}`} />
                          ) : (
                            <span className="font-bold text-gray-500 dark:text-gray-400">{entry.rank}</span>
                          )}
                        </div>
                        
                        <Avatar>
                          <AvatarFallback className="bg-verde-100 dark:bg-verde-900 text-verde-600 dark:text-verde-300">
                            {entry.name?.substring(0, 2).toUpperCase() || 'U'}
                          </AvatarFallback>
                        </Avatar>
                        
                        <div>
                          <p className="font-medium flex items-center">
                            {entry.name}
                            {isCurrentUser && (
                              <Badge className="ml-2 bg-verde-100 dark:bg-verde-900 text-verde-700 dark:text-verde-200">Você</Badge>
                            )}
                          </p>
                          <div className="flex items-center space-x-2 text-sm text-gray-500 dark:text-gray-400">
                            <span className={getReputationColor(entry.reputation_level)}>
                              {entry.reputation_level}
                            </span>
                            <span>•</span>
                            <span>{entry.achievements_count} conquistas</span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="text-right">
                        <p className="text-2xl font-bold text-verde-600 dark:text-verde-300">{entry.points}</p>
                        <p className="text-xs text-gray-500 dark:text-gray-400">pontos</p>
                      </div>
                    </div>
                  );
                })}

                {leaderboard.length === 0 && (
                  <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                    <Trophy className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                    <p>Nenhum participante ainda</p>
                    <p className="text-sm">Seja o primeiro a conquistar pontos!</p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* How to earn points */}
          <Card>
            <CardHeader>
              <CardTitle>Como Ganhar Pontos?</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                <div className="flex items-center space-x-3">
                  <Heart className="w-5 h-5 text-red-500" />
                  <span>Faça doações para campanhas</span>
                </div>
                <div className="flex items-center space-x-3">
                  <Users className="w-5 h-5 text-blue-500" />
                  <span>Siga artistas</span>
                </div>
                <div className="flex items-center space-x-3">
                  <MessageCircle className="w-5 h-5 text-green-500" />
                  <span>Converse com artistas</span>
                </div>
                <div className="flex items-center space-x-3">
                  <Video className="w-5 h-5 text-verde-500" />
                  <span>Participe de lives</span>
                </div>
                <div className="flex items-center space-x-3">
                  <Flame className="w-5 h-5 text-orange-500" />
                  <span>Mantenha uma sequência diária</span>
                </div>
                <div className="flex items-center space-x-3">
                  <ShieldCheck className="w-5 h-5 text-teal-500" />
                  <span>Verifique sua identidade (KYC)</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default GamificationPage;
