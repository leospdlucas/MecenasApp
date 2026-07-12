import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { DollarSign, FileText, TrendingUp, Gift } from 'lucide-react';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

export const AuthorStatsCards = ({ totalRaised, worksCount, activeCampaigns, pendingOffers }) => (
  <div className="grid grid-cols-1 md:grid-cols-4 gap-4" data-testid="author-stats-cards">
    <Card className="bg-gradient-to-br from-green-50 to-green-100 border-green-200">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-green-700 dark:text-green-200">Total Arrecadado</CardTitle>
        <DollarSign className="h-4 w-4 text-green-600 dark:text-green-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold text-green-700 dark:text-green-200">{formatCurrency(totalRaised)}</div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Obras Publicadas</CardTitle>
        <FileText className="h-4 w-4 text-verde-600 dark:text-verde-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{worksCount}</div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Campanhas Ativas</CardTitle>
        <TrendingUp className="h-4 w-4 text-blue-600 dark:text-blue-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{activeCampaigns}</div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">Ofertas Pendentes</CardTitle>
        <Gift className="h-4 w-4 text-orange-600 dark:text-orange-300" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{pendingOffers}</div>
      </CardContent>
    </Card>
  </div>
);
