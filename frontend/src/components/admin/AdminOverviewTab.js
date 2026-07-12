import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Badge } from '../ui/badge';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

export const AdminOverviewTab = ({ recentWorks = [], recentCampaigns = [] }) => (
  <div className="grid grid-cols-1 md:grid-cols-2 gap-4" data-testid="admin-overview-tab">
    <Card>
      <CardHeader>
        <CardTitle>Obras Recentes</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {recentWorks.slice(0, 5).map((work) => (
            <div key={work.id} className="flex justify-between items-center py-2 border-b">
              <div>
                <p className="font-medium">{work.titulo}</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">{work.categoria}</p>
              </div>
              <Badge variant="outline">{work.status}</Badge>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader>
        <CardTitle>Campanhas Recentes</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {recentCampaigns.slice(0, 5).map((campaign) => (
            <div key={campaign.id} className="flex justify-between items-center py-2 border-b">
              <div>
                <p className="font-medium">Campanha</p>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Meta: {formatCurrency(campaign.meta_brl)}
                </p>
              </div>
              <div className="text-right">
                <Badge variant={campaign.status === 'ACTIVE' ? 'default' : 'secondary'}>
                  {campaign.status}
                </Badge>
                <p className="text-sm text-green-600 dark:text-green-300">
                  {formatCurrency(campaign.raised_brl)} arrecadado
                </p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  </div>
);
