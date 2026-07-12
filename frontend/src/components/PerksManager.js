import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Badge } from './ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Gift, Plus, Trash2, Save, Award } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const DEFAULT_TIERS = [
  { tier_name: 'Bronze', min_amount_brl: 5000, rewards: ['Agradecimento público no site'], badge_emoji: '🥉', color: '#CD7F32' },
  { tier_name: 'Prata', min_amount_brl: 10000, rewards: ['Nome nos créditos', 'Acesso antecipado ao conteúdo'], badge_emoji: '🥈', color: '#C0C0C0' },
  { tier_name: 'Ouro', min_amount_brl: 25000, rewards: ['Todos anteriores', 'Cópia autografada da obra'], badge_emoji: '🥇', color: '#FFD700' },
  { tier_name: 'Diamante', min_amount_brl: 50000, rewards: ['Todos anteriores', 'Encontro virtual com o autor'], badge_emoji: '💎', color: '#B9F2FF' },
];

const PerksManager = ({ campaignId, initialPerks = [], onUpdate }) => {
  const [perks, setPerks] = useState(initialPerks.length > 0 ? initialPerks : []);
  const [showDialog, setShowDialog] = useState(false);
  const [saving, setSaving] = useState(false);
  const [newTier, setNewTier] = useState({
    tier_name: '',
    min_amount_brl: '',
    rewards: [''],
    badge_emoji: '🎁',
    color: '#0A5C33'
  });

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const handleAddReward = () => {
    setNewTier(prev => ({
      ...prev,
      rewards: [...prev.rewards, '']
    }));
  };

  const handleRemoveReward = (index) => {
    setNewTier(prev => ({
      ...prev,
      rewards: prev.rewards.filter((_, i) => i !== index)
    }));
  };

  const handleRewardChange = (index, value) => {
    setNewTier(prev => ({
      ...prev,
      rewards: prev.rewards.map((r, i) => i === index ? value : r)
    }));
  };

  const handleAddTier = () => {
    if (!newTier.tier_name || !newTier.min_amount_brl) {
      toast.error('Preencha nome e valor mínimo');
      return;
    }

    const tierData = {
      ...newTier,
      min_amount_brl: parseInt(newTier.min_amount_brl) * 100,
      rewards: newTier.rewards.filter(r => r.trim())
    };

    setPerks(prev => [...prev, tierData].sort((a, b) => a.min_amount_brl - b.min_amount_brl));
    setNewTier({
      tier_name: '',
      min_amount_brl: '',
      rewards: [''],
      badge_emoji: '🎁',
      color: '#0A5C33'
    });
    setShowDialog(false);
  };

  const handleRemoveTier = (index) => {
    setPerks(prev => prev.filter((_, i) => i !== index));
  };

  const handleSavePerks = async () => {
    setSaving(true);
    try {
      const response = await api.post(`/campaigns/${campaignId}/perks`, { perks });
      toast.success('Recompensas salvas com sucesso!');
      if (onUpdate) onUpdate(response.data.perks);
    } catch (error) {
      console.error('Erro ao salvar perks:', error);
      toast.error('Erro ao salvar recompensas');
    } finally {
      setSaving(false);
    }
  };

  const handleLoadDefaults = () => {
    setPerks(DEFAULT_TIERS);
    toast.info('Tiers padrão carregados. Clique em Salvar para aplicar.');
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle className="flex items-center">
              <Gift className="w-5 h-5 mr-2 text-verde-600 dark:text-verde-300" />
              Recompensas por Tier
            </CardTitle>
            <CardDescription>
              Configure as recompensas para diferentes níveis de doação
            </CardDescription>
          </div>
          <div className="flex space-x-2">
            {perks.length === 0 && (
              <Button variant="outline" size="sm" onClick={handleLoadDefaults}>
                Carregar Padrão
              </Button>
            )}
            <Dialog open={showDialog} onOpenChange={setShowDialog}>
              <DialogTrigger asChild>
                <Button size="sm" className="bg-verde-600">
                  <Plus className="w-4 h-4 mr-2" />
                  Adicionar Tier
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Novo Tier de Recompensa</DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Nome do Tier</Label>
                      <Input
                        placeholder="Ex: Bronze, Prata, Ouro"
                        value={newTier.tier_name}
                        onChange={(e) => setNewTier(prev => ({ ...prev, tier_name: e.target.value }))}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Valor Mínimo (R$)</Label>
                      <Input
                        type="number"
                        placeholder="50"
                        value={newTier.min_amount_brl}
                        onChange={(e) => setNewTier(prev => ({ ...prev, min_amount_brl: e.target.value }))}
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Emoji</Label>
                      <Input
                        placeholder="🎁"
                        value={newTier.badge_emoji}
                        onChange={(e) => setNewTier(prev => ({ ...prev, badge_emoji: e.target.value }))}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>Cor</Label>
                      <Input
                        type="color"
                        value={newTier.color}
                        onChange={(e) => setNewTier(prev => ({ ...prev, color: e.target.value }))}
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label>Recompensas</Label>
                    {newTier.rewards.map((reward, index) => (
                      <div key={`reward-${index}-${reward}`} className="flex space-x-2">
                        <Input
                          placeholder="Descreva a recompensa"
                          value={reward}
                          onChange={(e) => handleRewardChange(index, e.target.value)}
                        />
                        {newTier.rewards.length > 1 && (
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleRemoveReward(index)}
                          >
                            <Trash2 className="w-4 h-4 text-red-500" />
                          </Button>
                        )}
                      </div>
                    ))}
                    <Button variant="outline" size="sm" onClick={handleAddReward}>
                      <Plus className="w-4 h-4 mr-2" />
                      Adicionar Recompensa
                    </Button>
                  </div>
                  <Button onClick={handleAddTier} className="w-full">
                    Adicionar Tier
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {perks.length > 0 ? (
          <>
            <div className="grid gap-3">
              {perks.map((perk, index) => (
                <div
                  key={perk.tier_name || `perk-${index}`}
                  className="flex items-center justify-between p-4 border rounded-lg"
                  style={{ borderLeftColor: perk.color, borderLeftWidth: '4px' }}
                >
                  <div className="flex items-center space-x-4">
                    <span className="text-2xl">{perk.badge_emoji}</span>
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-semibold">{perk.tier_name}</span>
                        <Badge variant="outline">
                          {formatCurrency(perk.min_amount_brl)}+
                        </Badge>
                      </div>
                      <ul className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                        {perk.rewards.map((reward, i) => (
                          <li key={`${reward}-${i}`}>• {reward}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => handleRemoveTier(index)}
                  >
                    <Trash2 className="w-4 h-4 text-red-500" />
                  </Button>
                </div>
              ))}
            </div>
            <Button
              onClick={handleSavePerks}
              disabled={saving}
              className="w-full bg-gradient-to-r from-verde-700 to-verde-600"
            >
              <Save className="w-4 h-4 mr-2" />
              {saving ? 'Salvando...' : 'Salvar Recompensas'}
            </Button>
          </>
        ) : (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <Gift className="w-12 h-12 mx-auto mb-2 text-gray-300" />
            <p>Nenhum tier configurado</p>
            <p className="text-sm">Adicione tiers de recompensa para incentivar doações maiores</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

// Componente para exibir perks para doadores
export const PerksBadge = ({ amount, perks = [] }) => {
  if (!perks.length) return null;

  const earnedTier = [...perks]
    .sort((a, b) => b.min_amount_brl - a.min_amount_brl)
    .find(p => amount >= p.min_amount_brl);

  if (!earnedTier) return null;

  return (
    <Badge
      style={{ backgroundColor: earnedTier.color, color: '#000' }}
      className="flex items-center space-x-1"
    >
      <span>{earnedTier.badge_emoji}</span>
      <span>{earnedTier.tier_name}</span>
    </Badge>
  );
};

export default PerksManager;
