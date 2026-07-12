import React from 'react';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { Gift } from 'lucide-react';
import PerksManager from '../PerksManager';

export const AuthorPerksTab = ({ campaigns, works, selectedCampaignId, setSelectedCampaignId, onUpdatePerks }) => {
  if (campaigns.length === 0) {
    return (
      <Card data-testid="author-perks-empty">
        <CardContent className="py-12 text-center">
          <Gift className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma campanha ativa</p>
          <p className="text-gray-400 text-sm mt-2">
            Crie uma obra com campanha para configurar recompensas
          </p>
        </CardContent>
      </Card>
    );
  }

  const activeCampaign = campaigns.find((c) => c.id === selectedCampaignId);

  return (
    <div data-testid="author-perks-tab">
      {campaigns.length > 1 && (
        <div className="flex space-x-2 mb-4">
          {campaigns.map((campaign) => {
            const work = works.find((w) => w.id === campaign.work_id);
            return (
              <Button
                key={campaign.id}
                variant={selectedCampaignId === campaign.id ? 'default' : 'outline'}
                size="sm"
                onClick={() => setSelectedCampaignId(campaign.id)}
              >
                {work?.titulo || 'Campanha'}
              </Button>
            );
          })}
        </div>
      )}

      {selectedCampaignId && (
        <PerksManager
          campaignId={selectedCampaignId}
          initialPerks={activeCampaign?.perks || []}
          onUpdate={onUpdatePerks}
        />
      )}
    </div>
  );
};
