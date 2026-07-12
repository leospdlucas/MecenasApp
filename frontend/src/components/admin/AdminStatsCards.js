import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Users, Book, DollarSign, AlertTriangle } from 'lucide-react';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

export const AdminStatsCards = ({ stats }) => (
  <div className="grid grid-cols-1 md:grid-cols-4 gap-4" data-testid="admin-stats-cards">
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Total de Usuários</CardTitle>
        <Users className="h-4 w-4 text-blue-600 dark:text-blue-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold" data-testid="stat-users-total">{stats.users?.total || 0}</div>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          {stats.users?.authors || 0} autores, {stats.users?.partners || 0} parceiros
        </p>
      </CardContent>
    </Card>

    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Obras Cadastradas</CardTitle>
        <Book className="h-4 w-4 text-verde-600 dark:text-verde-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold" data-testid="stat-works-total">{stats.content?.works || 0}</div>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          {stats.content?.active_campaigns || 0} campanhas ativas
        </p>
      </CardContent>
    </Card>

    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Total Arrecadado</CardTitle>
        <DollarSign className="h-4 w-4 text-green-600 dark:text-green-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold text-green-600 dark:text-green-300" data-testid="stat-total-raised">
          {formatCurrency(stats.financial?.total_raised_brl || 0)}
        </div>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          {stats.financial?.total_donations || 0} doações
        </p>
      </CardContent>
    </Card>

    <Card className={stats.moderation?.pending_kyc > 0 ? 'border-orange-300 bg-orange-50 dark:bg-orange-950' : ''}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">KYC Pendentes</CardTitle>
        <AlertTriangle className={`h-4 w-4 ${stats.moderation?.pending_kyc > 0 ? 'text-orange-600 dark:text-orange-300' : 'text-gray-400'}`} />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold" data-testid="stat-pending-kyc">{stats.moderation?.pending_kyc || 0}</div>
        <p className="text-xs text-gray-500 dark:text-gray-400">Aguardando revisão</p>
      </CardContent>
    </Card>
  </div>
);
