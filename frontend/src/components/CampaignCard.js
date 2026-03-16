import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Progress } from './ui/progress';
import { Calendar, Target, TrendingUp } from 'lucide-react';
import { format } from 'date-fns';
import { ptBR } from 'date-fns/locale';

const CampaignCard = ({ work, campaign }) => {
  const navigate = useNavigate();

  // Real data from API (handle both camelCase and snake_case)
  const metaBrl = campaign.meta_brl || campaign.metaBrl || 0;
  const minPledgeBrl = campaign.min_pledge_brl || campaign.minPledgeBrl || 0;
  const raisedAmount = campaign.raised_brl || 0;
  const progress = metaBrl > 0 ? (raisedAmount / metaBrl) * 100 : 0;
  const deadlineAt = campaign.deadline_at || campaign.deadlineAt;
  const daysLeft = deadlineAt 
    ? Math.max(0, Math.ceil((new Date(deadlineAt) - new Date()) / (1000 * 60 * 60 * 24)))
    : 0;

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  return (
    <Card className="hover:shadow-xl transition-shadow duration-300 cursor-pointer group" data-testid="campaign-card">
      <CardHeader onClick={() => navigate(`/works/${work.id}`)}>
        <div className="w-full h-48 bg-gradient-to-br from-purple-400 to-blue-500 rounded-lg mb-4 flex items-center justify-center group-hover:scale-105 transition-transform duration-300">
          <span className="text-white text-6xl">🎭</span>
        </div>
        <CardTitle className="text-xl group-hover:text-purple-600 transition-colors">
          {work.titulo}
        </CardTitle>
        <CardDescription className="line-clamp-2">{work.descricao}</CardDescription>
        <div className="flex items-center space-x-2 text-sm text-gray-500 mt-2">
          <span className="px-2 py-1 bg-purple-100 text-purple-700 rounded-full text-xs font-medium">
            {work.categoria}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <div>
              <p className="text-2xl font-bold text-purple-600">
                {formatCurrency(raisedAmount)}
              </p>
              <p className="text-sm text-gray-500">de {formatCurrency(campaign.metaBrl)}</p>
            </div>
            <div className="text-right">
              <p className="text-2xl font-bold text-blue-600">{Math.round(progress)}%</p>
              <p className="text-sm text-gray-500">alcançado</p>
            </div>
          </div>

          <Progress value={progress} className="h-2" />

          <div className="grid grid-cols-2 gap-2 text-sm">
            <div className="flex items-center space-x-2 text-gray-600">
              <Calendar className="w-4 h-4" />
              <span>{daysLeft} dias restantes</span>
            </div>
            <div className="flex items-center space-x-2 text-gray-600">
              <Target className="w-4 h-4" />
              <span>Min: {formatCurrency(campaign.minPledgeBrl)}</span>
            </div>
          </div>
        </div>
      </CardContent>
      <CardFooter>
        <Button
          onClick={() => navigate(`/works/${work.id}`)}
          className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
          data-testid="view-campaign-btn"
        >
          Ver Campanha
        </Button>
      </CardFooter>
    </Card>
  );
};

export default CampaignCard;
