import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Eye, FileText, PlusCircle } from 'lucide-react';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

const getProgress = (campaign) => {
  if (!campaign.meta_brl) return 0;
  return Math.min(100, Math.round((campaign.raised_brl / campaign.meta_brl) * 100));
};

const WorkCard = ({ work, campaign, onView }) => {
  const progress = campaign ? getProgress(campaign) : 0;
  return (
    <Card>
      <CardContent className="py-4">
        <div className="flex justify-between items-start">
          <div className="flex-1">
            <div className="flex items-center space-x-2">
              <h3 className="font-semibold text-lg">{work.titulo}</h3>
              <Badge variant={work.status === 'ACTIVE' ? 'default' : 'secondary'}>
                {work.status}
              </Badge>
            </div>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {work.categoria} {work.subcategoria && `• ${work.subcategoria}`}
            </p>

            {campaign && (
              <div className="mt-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500 dark:text-gray-400">Progresso da Campanha</span>
                  <span className="font-medium">{progress}%</span>
                </div>
                <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                  <div
                    className="bg-gradient-to-r from-verde-700 to-verde-600 h-2 rounded-full transition-all"
                    style={{ width: `${progress}%` }}
                  />
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-green-600 dark:text-green-300 font-medium">
                    {formatCurrency(campaign.raised_brl || 0)} arrecadado
                  </span>
                  <span className="text-gray-500 dark:text-gray-400">
                    Meta: {formatCurrency(campaign.meta_brl)}
                  </span>
                </div>
              </div>
            )}
          </div>
          <div className="flex space-x-2 ml-4">
            <Button variant="outline" size="sm" onClick={onView}>
              <Eye className="w-4 h-4 mr-2" />
              Ver
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

export const AuthorWorksTab = ({ works, campaigns }) => {
  const navigate = useNavigate();

  if (works.length === 0) {
    return (
      <Card data-testid="author-works-empty">
        <CardContent className="py-12 text-center">
          <FileText className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma obra publicada</p>
          <p className="text-gray-400 text-sm mt-2">Crie sua primeira obra para começar</p>
          <Button onClick={() => navigate('/create-work')} className="mt-4">
            <PlusCircle className="w-4 h-4 mr-2" />
            Criar Obra
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="grid gap-4" data-testid="author-works-tab">
      {works.map((work) => (
        <WorkCard
          key={work.id}
          work={work}
          campaign={campaigns.find((c) => c.work_id === work.id)}
          onView={() => navigate(`/works/${work.id}`)}
        />
      ))}
    </div>
  );
};
