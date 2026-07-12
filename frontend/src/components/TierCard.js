import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Check, Heart } from 'lucide-react';

const formatBRL = (cents) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);

export const TierCard = ({ tier, onSponsor, isAuthor, onEdit, onDeactivate }) => (
  <Card
    className="relative border-2 border-transparent hover:border-verde-300 transition-all"
    data-testid={`tier-card-${tier.id}`}
  >
    <CardHeader className="pb-3">
      <div className="flex items-start justify-between">
        <CardTitle className="text-lg">{tier.name}</CardTitle>
        {!tier.is_active && <Badge variant="secondary">Inativo</Badge>}
      </div>
      <div className="flex items-baseline gap-1 pt-2">
        <span className="text-3xl font-bold text-verde-600 dark:text-verde-300">
          {formatBRL(tier.price_brl_monthly)}
        </span>
        <span className="text-sm text-gray-500 dark:text-gray-400">/mês</span>
      </div>
    </CardHeader>
    <CardContent className="space-y-4">
      <p className="text-gray-700 dark:text-gray-200 text-sm leading-relaxed">{tier.description}</p>

      {tier.perks && tier.perks.length > 0 && (
        <ul className="space-y-2">
          {tier.perks.map((perk, idx) => (
            <li key={`${tier.id}-perk-${idx}`} className="flex items-start gap-2 text-sm">
              <Check className="w-4 h-4 text-green-600 dark:text-green-300 flex-shrink-0 mt-0.5" />
              <span>{perk}</span>
            </li>
          ))}
        </ul>
      )}

      {isAuthor ? (
        <div className="flex gap-2 pt-2">
          <Button variant="outline" size="sm" className="flex-1" onClick={() => onEdit(tier)}>
            Editar
          </Button>
          {tier.is_active && (
            <Button variant="outline" size="sm" className="text-red-600 dark:text-red-300" onClick={() => onDeactivate(tier.id)}>
              Desativar
            </Button>
          )}
        </div>
      ) : (
        <Button
          onClick={() => onSponsor(tier)}
          className="w-full bg-gradient-to-r from-verde-700 to-verde-500 hover:from-verde-700 hover:to-pink-700"
          data-testid={`sponsor-tier-btn-${tier.id}`}
        >
          <Heart className="w-4 h-4 mr-2" />
          Tornar-se padrinho
        </Button>
      )}
    </CardContent>
  </Card>
);
