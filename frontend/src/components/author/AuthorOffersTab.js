import React from 'react';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { CheckCircle, XCircle, TrendingUp } from 'lucide-react';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

export const AuthorOffersTab = ({ offers, onAccept, onReject }) => {
  if (offers.length === 0) {
    return (
      <Card data-testid="author-offers-empty">
        <CardContent className="py-12 text-center">
          <TrendingUp className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma oferta recebida</p>
          <p className="text-gray-400 text-sm mt-2">Ofertas de parceiros aparecerão aqui</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="grid gap-4" data-testid="author-offers-tab">
      {offers.map((offer) => (
        <Card key={offer.id}>
          <CardContent className="py-4">
            <div className="flex justify-between items-center">
              <div>
                <h4 className="font-medium">{offer.partner}</h4>
                <p className="text-sm text-gray-500 dark:text-gray-400">Para: {offer.work}</p>
                <p className="text-lg font-bold text-green-600 dark:text-green-300 mt-1">
                  {formatCurrency(offer.amount)}
                </p>
              </div>
              <div className="flex items-center space-x-2">
                <Badge variant={offer.status === 'SENT' ? 'secondary' : 'default'}>{offer.status}</Badge>
                {offer.status === 'SENT' && (
                  <div className="flex space-x-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="text-green-600 dark:text-green-300 border-green-600"
                      onClick={() => onAccept(offer.id)}
                    >
                      <CheckCircle className="w-4 h-4 mr-1" />
                      Aceitar
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="text-red-600 dark:text-red-300 border-red-600"
                      onClick={() => onReject(offer.id)}
                    >
                      <XCircle className="w-4 h-4 mr-1" />
                      Recusar
                    </Button>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
};
