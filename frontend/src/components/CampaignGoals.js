import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Target, Check } from 'lucide-react';
import { subgoalsAPI } from '../api/mecenas';

const formatCurrency = (v) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format((v || 0) / 100);

const CampaignGoals = ({ campaignId }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (campaignId) loadGoals();
  }, [campaignId]);

  const loadGoals = async () => {
    try {
      const res = await subgoalsAPI.list(campaignId);
      setData(res.data);
    } catch (err) {
      console.error('Error loading goals', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return null;
  if (!data || !data.goals || data.goals.length === 0) return null;

  return (
    <Card data-testid="campaign-goals">
      <CardHeader className="pb-3">
        <CardTitle className="text-base flex items-center gap-2">
          <Target className="w-4 h-4 text-verde-600 dark:text-verde-300" />
          Sub-Metas da Campanha
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {data.goals.map((g, idx) => (
          <div key={g.id} className="relative" data-testid="campaign-goal-item">
            <div className="flex items-start gap-3">
              <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 text-xs font-bold
                ${g.reached ? 'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200' : 'bg-gray-100 dark:bg-gray-800 text-gray-500 dark:text-gray-400'}`}>
                {g.reached ? <Check className="w-4 h-4" /> : idx + 1}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <span className={`font-medium text-sm ${g.reached ? 'text-green-700 dark:text-green-200' : 'text-gray-800 dark:text-gray-100'}`}>
                    {g.title}
                  </span>
                  <span className="text-xs text-gray-500 dark:text-gray-400 shrink-0">{formatCurrency(g.amount_brl)}</span>
                </div>
                {g.description && <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{g.description}</p>}
                <div className="mt-1.5 h-1.5 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all ${g.reached ? 'bg-green-500' : 'bg-verde-500'}`}
                    style={{ width: `${g.progress}%` }}
                  />
                </div>
              </div>
            </div>
            {idx < data.goals.length - 1 && (
              <div className="absolute left-[13px] top-7 w-px h-4 bg-gray-200 dark:bg-gray-700" />
            )}
          </div>
        ))}
        <div className="pt-2 border-t text-xs text-gray-500 dark:text-gray-400 flex justify-between">
          <span>Total arrecadado: <strong className="text-green-600 dark:text-green-300">{formatCurrency(data.total_raised)}</strong></span>
          <span>Meta total: {formatCurrency(data.total_goal)}</span>
        </div>
      </CardContent>
    </Card>
  );
};

export default CampaignGoals;
