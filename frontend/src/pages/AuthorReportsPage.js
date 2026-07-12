import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { 
  BarChart3, TrendingUp, Users, DollarSign, FileText, 
  ArrowLeft, Calendar, Target, Award
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { reportsAPI } from '../api/mecenas';

const formatCurrency = (v) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format((v || 0) / 100);

const AuthorReportsPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user) loadReports();
  }, [user]);

  const loadReports = async () => {
    try {
      const res = await reportsAPI.getAuthorReports();
      setData(res.data);
    } catch (err) {
      toast.error('Erro ao carregar relatórios');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-10 h-10 border-4 border-verde-200 border-t-verde-600 rounded-full animate-spin" />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500 dark:text-gray-400">Nenhum dado disponível.</p>
      </div>
    );
  }

  const { summary, campaigns, monthly_revenue } = data;
  const maxRevenue = Math.max(...(monthly_revenue || []).map(m => m.amount), 1);

  return (
    <div className="space-y-6 max-w-6xl mx-auto" data-testid="author-reports-page">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate('/author/dashboard')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Relatórios & Analytics</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">Visão geral do desempenho das suas campanhas</p>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4" data-testid="reports-summary">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400 text-sm mb-1">
              <DollarSign className="w-4 h-4" />
              <span>Total Arrecadado</span>
            </div>
            <p className="text-xl font-bold text-green-600 dark:text-green-300">{formatCurrency(summary.total_raised)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400 text-sm mb-1">
              <Target className="w-4 h-4" />
              <span>Progresso Geral</span>
            </div>
            <p className="text-xl font-bold text-verde-600 dark:text-verde-300">{summary.overall_progress}%</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400 text-sm mb-1">
              <Users className="w-4 h-4" />
              <span>Apoiadores</span>
            </div>
            <p className="text-xl font-bold text-blue-600 dark:text-blue-300">{summary.unique_backers}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-gray-500 dark:text-gray-400 text-sm mb-1">
              <Users className="w-4 h-4" />
              <span>Seguidores</span>
            </div>
            <p className="text-xl font-bold text-amber-600 dark:text-amber-300">{summary.followers}</p>
          </CardContent>
        </Card>
      </div>

      {/* Overview Row */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        {[
          { label: 'Obras', value: summary.total_works, icon: FileText },
          { label: 'Campanhas', value: summary.total_campaigns, icon: BarChart3 },
          { label: 'Ativas', value: summary.active_campaigns, icon: TrendingUp },
          { label: 'Concluídas', value: summary.completed_campaigns, icon: Award },
          { label: 'Comentários', value: summary.total_comments, icon: FileText },
        ].map(({ label, value, icon: Icon }) => (
          <Card key={label}>
            <CardContent className="p-3 flex items-center gap-3">
              <Icon className="w-5 h-5 text-gray-400" />
              <div>
                <p className="text-lg font-semibold">{value}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Monthly Revenue Chart */}
      {monthly_revenue && monthly_revenue.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <TrendingUp className="w-5 h-5" />
              Arrecadação Mensal
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-end gap-2 h-40">
              {monthly_revenue.map(m => (
                <div key={m.month} className="flex-1 flex flex-col items-center gap-1">
                  <span className="text-[10px] text-gray-500 dark:text-gray-400">{formatCurrency(m.amount)}</span>
                  <div
                    className="w-full bg-gradient-to-t from-verde-700 to-verde-500 rounded-t"
                    style={{ height: `${Math.max((m.amount / maxRevenue) * 100, 4)}%` }}
                  />
                  <span className="text-[10px] text-gray-500 dark:text-gray-400">{m.month.slice(5)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Campaigns Table */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Campanhas</CardTitle>
        </CardHeader>
        <CardContent>
          {campaigns.length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400 text-sm">Nenhuma campanha encontrada.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm" data-testid="campaigns-table">
                <thead>
                  <tr className="border-b text-gray-500 dark:text-gray-400 text-left">
                    <th className="py-2 pr-4">Obra</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4 text-right">Meta</th>
                    <th className="py-2 pr-4 text-right">Arrecadado</th>
                    <th className="py-2 pr-4 text-right">Progresso</th>
                    <th className="py-2 text-right">Apoiadores</th>
                  </tr>
                </thead>
                <tbody>
                  {campaigns.map(c => (
                    <tr key={c.id} className="border-b last:border-0 hover:bg-gray-50 dark:hover:bg-gray-800">
                      <td className="py-2 pr-4 font-medium">{c.work_title}</td>
                      <td className="py-2 pr-4">
                        <Badge variant={c.status === 'ACTIVE' ? 'default' : 'secondary'}>
                          {c.status}
                        </Badge>
                      </td>
                      <td className="py-2 pr-4 text-right">{formatCurrency(c.goal)}</td>
                      <td className="py-2 pr-4 text-right text-green-600 dark:text-green-300">{formatCurrency(c.raised)}</td>
                      <td className="py-2 pr-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <div className="w-16 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                            <div className="h-full bg-verde-600 rounded-full" style={{ width: `${Math.min(c.progress, 100)}%` }} />
                          </div>
                          <span className="text-xs">{c.progress}%</span>
                        </div>
                      </td>
                      <td className="py-2 text-right">{c.backers}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default AuthorReportsPage;
