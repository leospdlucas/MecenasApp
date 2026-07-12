import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { 
  TrendingUp, DollarSign, Users, Target, Calendar, 
  BarChart3, PieChart, Award, ArrowUp, ArrowDown
} from 'lucide-react';
import api from '../api/mecenas';

const AuthorMetrics = () => {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState('month');

  useEffect(() => {
    loadMetrics();
  }, [period]);

  const loadMetrics = async () => {
    setLoading(true);
    try {
      const response = await api.get(`/author/metrics?period=${period}`);
      setMetrics(response.data);
    } catch (error) {
      console.error('Erro ao carregar métricas:', error);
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

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' });
  };

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  if (!metrics) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-gray-500 dark:text-gray-400">
          <BarChart3 className="w-12 h-12 mx-auto mb-2 text-gray-300" />
          <p>Erro ao carregar métricas</p>
        </CardContent>
      </Card>
    );
  }

  const { summary, timeline, top_donors, by_campaign, by_category } = metrics;

  // Calcular max para o gráfico
  const maxAmount = Math.max(...timeline.map(t => t.amount_brl), 1);

  return (
    <div className="space-y-6">
      {/* Period Selector */}
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-bold flex items-center">
          <BarChart3 className="w-6 h-6 mr-2 text-verde-600 dark:text-verde-300" />
          Métricas e Analytics
        </h2>
        <div className="flex space-x-2">
          {['week', 'month', 'year', 'all'].map((p) => (
            <Button
              key={p}
              variant={period === p ? 'default' : 'outline'}
              size="sm"
              onClick={() => setPeriod(p)}
            >
              {p === 'week' ? '7 dias' : p === 'month' ? '30 dias' : p === 'year' ? '1 ano' : 'Tudo'}
            </Button>
          ))}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card className="bg-gradient-to-br from-green-50 to-green-100 border-green-200">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-green-600 dark:text-green-300 font-medium">Total Arrecadado</p>
                <p className="text-2xl font-bold text-green-700 dark:text-green-200">
                  {formatCurrency(summary.total_raised_brl)}
                </p>
              </div>
              <DollarSign className="w-8 h-8 text-green-500" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-blue-50 to-blue-100 border-blue-200">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-blue-600 dark:text-blue-300 font-medium">Total de Apoiadores</p>
                <p className="text-2xl font-bold text-blue-700 dark:text-blue-200">{summary.total_donors}</p>
              </div>
              <Users className="w-8 h-8 text-blue-500" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-verde-50 to-verde-100 border-verde-200">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-verde-600 dark:text-verde-300 font-medium">Campanhas Ativas</p>
                <p className="text-2xl font-bold text-verde-700 dark:text-verde-200">{summary.active_campaigns}</p>
              </div>
              <Target className="w-8 h-8 text-verde-500" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-br from-orange-50 to-orange-100 border-orange-200">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-orange-600 dark:text-orange-300 font-medium">Média por Doação</p>
                <p className="text-2xl font-bold text-orange-700 dark:text-orange-200">
                  {formatCurrency(summary.average_donation_brl)}
                </p>
              </div>
              <TrendingUp className="w-8 h-8 text-orange-500" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Timeline Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Evolução de Doações</CardTitle>
            <CardDescription>Histórico de arrecadação no período</CardDescription>
          </CardHeader>
          <CardContent>
            {timeline.length > 0 ? (
              <div className="space-y-2">
                {/* Simple bar chart */}
                <div className="flex items-end space-x-1 h-40">
                  {timeline.slice(-14).map((day) => (
                    <div
                      key={day.date}
                      className="flex-1 flex flex-col items-center"
                    >
                      <div
                        className="w-full bg-gradient-to-t from-verde-600 to-verde-400 rounded-t"
                        style={{
                          height: `${(day.amount_brl / maxAmount) * 100}%`,
                          minHeight: day.amount_brl > 0 ? '4px' : '0'
                        }}
                        title={`${formatCurrency(day.amount_brl)} - ${day.count} doações`}
                      />
                    </div>
                  ))}
                </div>
                <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 px-1">
                  {timeline.slice(-14).filter((_, i) => i % 3 === 0).map((day) => (
                    <span key={day.date}>{formatDate(day.date)}</span>
                  ))}
                </div>
                <div className="flex justify-between items-center pt-2 border-t">
                  <span className="text-sm text-gray-500 dark:text-gray-400">
                    {timeline.reduce((sum, d) => sum + d.count, 0)} doações no período
                  </span>
                  <span className="text-sm font-medium text-green-600 dark:text-green-300">
                    {formatCurrency(timeline.reduce((sum, d) => sum + d.amount_brl, 0))}
                  </span>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <BarChart3 className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                <p>Nenhuma doação no período</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Top Donors */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center">
              <Award className="w-5 h-5 mr-2 text-yellow-500" />
              Top Apoiadores
            </CardTitle>
            <CardDescription>Seus maiores apoiadores</CardDescription>
          </CardHeader>
          <CardContent>
            {top_donors.length > 0 ? (
              <div className="space-y-3">
                {top_donors.slice(0, 5).map((donor, index) => (
                  <div
                    key={donor.user_id}
                    className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-900 rounded-lg"
                  >
                    <div className="flex items-center space-x-3">
                      <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-white ${
                        index === 0 ? 'bg-yellow-500' :
                        index === 1 ? 'bg-gray-400' :
                        index === 2 ? 'bg-amber-600' : 'bg-verde-500'
                      }`}>
                        {index + 1}
                      </div>
                      <div>
                        <p className="font-medium">{donor.name || donor.email?.split('@')[0] || 'Anônimo'}</p>
                        <p className="text-sm text-gray-500 dark:text-gray-400">{donor.count} doações</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-green-600 dark:text-green-300">{formatCurrency(donor.total_brl)}</p>
                      <Badge variant="outline" className="text-xs">
                        {donor.reputation_level || 'standard'}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <Users className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                <p>Nenhum apoiador ainda</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* By Campaign */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Desempenho por Campanha</CardTitle>
        </CardHeader>
        <CardContent>
          {by_campaign.length > 0 ? (
            <div className="space-y-4">
              {by_campaign.map((campaign) => (
                <div key={campaign.campaign_id} className="border rounded-lg p-4">
                  <div className="flex justify-between items-start mb-3">
                    <div>
                      <h4 className="font-medium">{campaign.work_title || 'Campanha'}</h4>
                      <Badge variant={campaign.status === 'ACTIVE' ? 'default' : 'secondary'}>
                        {campaign.status}
                      </Badge>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-gray-500 dark:text-gray-400">Meta: {formatCurrency(campaign.meta_brl)}</p>
                      <p className="font-semibold text-green-600 dark:text-green-300">{formatCurrency(campaign.raised_brl)}</p>
                    </div>
                  </div>
                  <div className="space-y-2">
                    <div className="flex justify-between text-sm">
                      <span>{campaign.donors_count} apoiadores</span>
                      <span className="font-medium">{campaign.progress_percent}%</span>
                    </div>
                    <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2.5">
                      <div
                        className="bg-gradient-to-r from-verde-700 to-verde-600 h-2.5 rounded-full transition-all"
                        style={{ width: `${Math.min(campaign.progress_percent, 100)}%` }}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500 dark:text-gray-400">
              <Target className="w-12 h-12 mx-auto mb-2 text-gray-300" />
              <p>Nenhuma campanha encontrada</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* By Category */}
      {by_category.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center">
              <PieChart className="w-5 h-5 mr-2 text-verde-600 dark:text-verde-300" />
              Por Categoria
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {by_category.map((cat) => (
                <div key={cat.category} className="text-center p-4 bg-gray-50 dark:bg-gray-900 rounded-lg">
                  <p className="font-medium">{cat.category}</p>
                  <p className="text-2xl font-bold text-verde-600 dark:text-verde-300">{cat.works_count}</p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">obras</p>
                  <p className="text-sm font-medium text-green-600 dark:text-green-300 mt-2">
                    {formatCurrency(cat.raised_brl)}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default AuthorMetrics;
