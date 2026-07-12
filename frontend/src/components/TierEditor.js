import React, { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Textarea } from './ui/textarea';
import { Label } from './ui/label';
import { X, Plus } from 'lucide-react';
import { toast } from 'sonner';

export const TierEditor = ({ open, onOpenChange, initial, onSubmit, loading }) => {
  const [name, setName] = useState('');
  const [priceCents, setPriceCents] = useState(2500);
  const [description, setDescription] = useState('');
  const [perks, setPerks] = useState([]);
  const [perkInput, setPerkInput] = useState('');

  useEffect(() => {
    if (open) {
      setName(initial?.name || '');
      setPriceCents(initial?.price_brl_monthly || 2500);
      setDescription(initial?.description || '');
      setPerks(initial?.perks || []);
      setPerkInput('');
    }
  }, [open, initial]);

  const addPerk = () => {
    if (!perkInput.trim()) return;
    setPerks([...perks, perkInput.trim()]);
    setPerkInput('');
  };

  const removePerk = (idx) => setPerks(perks.filter((_, i) => i !== idx));

  const handleSubmit = () => {
    if (!name.trim() || !description.trim()) {
      toast.error('Preencha nome e descrição');
      return;
    }
    if (priceCents < 500) {
      toast.error('Valor mínimo: R$ 5,00');
      return;
    }
    onSubmit({
      name: name.trim(),
      price_brl_monthly: priceCents,
      description: description.trim(),
      perks,
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg" data-testid="tier-editor-dialog">
        <DialogHeader>
          <DialogTitle>{initial ? 'Editar tier' : 'Novo tier de patronagem'}</DialogTitle>
          <DialogDescription>
            Defina valores mensais e recompensas para seus padrinhos.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          <div className="space-y-2">
            <Label>Nome do tier</Label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Ex: Apoiador Ouro"
              data-testid="tier-name-input"
            />
          </div>

          {!initial && (
            <div className="space-y-2">
              <Label>Valor mensal (R$)</Label>
              <Input
                type="number"
                min={5}
                step={5}
                value={priceCents / 100}
                onChange={(e) => setPriceCents(Math.round(parseFloat(e.target.value || 0) * 100))}
                placeholder="25"
                data-testid="tier-price-input"
              />
              <p className="text-xs text-gray-500 dark:text-gray-400">Mínimo R$ 5,00 por mês.</p>
            </div>
          )}

          <div className="space-y-2">
            <Label>Descrição</Label>
            <Textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="O que esse tier oferece?"
              rows={3}
              data-testid="tier-description-input"
            />
          </div>

          <div className="space-y-2">
            <Label>Recompensas (perks)</Label>
            <div className="flex gap-2">
              <Input
                value={perkInput}
                onChange={(e) => setPerkInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addPerk())}
                placeholder="Ex: Acesso antecipado a novidades"
                data-testid="tier-perk-input"
              />
              <Button type="button" onClick={addPerk} variant="outline" size="icon">
                <Plus className="w-4 h-4" />
              </Button>
            </div>
            {perks.length > 0 && (
              <ul className="space-y-1">
                {perks.map((p, i) => (
                  <li key={`perk-${i}`} className="flex items-center justify-between bg-gray-50 dark:bg-gray-900 px-3 py-2 rounded text-sm">
                    <span>{p}</span>
                    <button onClick={() => removePerk(i)} className="text-red-500 hover:text-red-700">
                      <X className="w-4 h-4" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => onOpenChange(false)} disabled={loading}>
              Cancelar
            </Button>
            <Button onClick={handleSubmit} disabled={loading} data-testid="tier-submit-btn">
              {loading ? 'Salvando...' : initial ? 'Salvar' : 'Criar tier'}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};
