import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Plus, Heart, TrendingUp, Users } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import { TierCard } from '../components/TierCard';
import { TierEditor } from '../components/TierEditor';

const formatBRL = (cents) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);

const StatCard = ({ icon: Icon, label, value, accent }) => (
  <Card>
    <CardContent className="p-4">
      <div className="flex items-center gap-3">
        <div className={`w-12 h-12 rounded-full flex items-center justify-center ${accent}`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
          <div className="text-2xl font-bold">{value}</div>
        </div>
      </div>
    </CardContent>
  </Card>
);

const MyTiersPage = () => {
  const { user } = useAuth();
  const [tiers, setTiers] = useState([]);
  const [stats, setStats] = useState(null);
  const [patrons, setPatrons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showEditor, setShowEditor] = useState(false);
  const [editing, setEditing] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    if (!user) return;
    try {
      setLoading(true);
      const [tiersRes, statsRes, patronsRes] = await Promise.all([
        api.get(`/authors/${user.id}/tiers`),
        api.get('/me/sponsorship-stats'),
        api.get('/me/sponsors'),
      ]);
      setTiers(tiersRes.data || []);
      setStats(statsRes.data);
      setPatrons(patronsRes.data || []);
    } catch (error) {
      toast.error('Erro ao carregar dados de patronagem');
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => { load(); }, [load]);

  const handleNew = () => { setEditing(null); setShowEditor(true); };
  const handleEdit = (tier) => { setEditing(tier); setShowEditor(true); };

  const handleSubmit = async (payload) => {
    try {
      setSubmitting(true);
      if (editing) {
        const { name, description, perks } = payload;
        await api.patch(`/me/tiers/${editing.id}`, { name, description, perks });
        toast.success('Tier atualizado');
      } else {
        await api.post('/me/tiers', payload);
        toast.success('Tier criado!');
      }
      setShowEditor(false);
      setEditing(null);
      load();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao salvar');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeactivate = async (tierId) => {
    if (!window.confirm('Desativar este tier? Padrinhos atuais continuam, mas novos não poderão assinar.')) return;
    try {
      await api.delete(`/me/tiers/${tierId}`);
      toast.info('Tier desativado');
      load();
    } catch (error) {
      toast.error('Erro ao desativar');
    }
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto py-20 flex justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6 px-4 py-6" data-testid="my-tiers-page">
      <div className="flex justify-between items-center flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Heart className="w-7 h-7 text-pink-600 dark:text-pink-300" /> Padrinhos do artista
          </h1>
          <p className="text-gray-600 dark:text-gray-300">Gerencie tiers de patronagem mensal e veja seus apoiadores recorrentes</p>
        </div>
        <Button onClick={handleNew} data-testid="new-tier-btn">
          <Plus className="w-4 h-4 mr-2" /> Novo tier
        </Button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <StatCard icon={Users} label="Padrinhos ativos" value={stats.active_patrons} accent="bg-pink-500" />
          <StatCard icon={TrendingUp} label="Receita mensal (MRR)" value={formatBRL(stats.mrr_brl)} accent="bg-verde-500" />
          <StatCard icon={TrendingUp} label="Receita anual estimada" value={formatBRL(stats.annual_run_rate_brl)} accent="bg-blue-500" />
          <StatCard icon={Heart} label="Total recebido" value={formatBRL(stats.total_received_brl)} accent="bg-green-500" />
        </div>
      )}

      {/* Tiers grid */}
      <section>
        <h2 className="text-xl font-semibold mb-3">Meus tiers</h2>
        {tiers.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <Heart className="w-16 h-16 mx-auto mb-4 text-gray-300" />
              <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhum tier criado ainda</p>
              <p className="text-gray-400 text-sm mt-2">Crie níveis de patronagem para receber apoios mensais</p>
              <Button onClick={handleNew} className="mt-4">
                <Plus className="w-4 h-4 mr-2" /> Criar primeiro tier
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {tiers.map((tier) => (
              <TierCard
                key={tier.id}
                tier={tier}
                isAuthor={true}
                onEdit={handleEdit}
                onDeactivate={handleDeactivate}
              />
            ))}
          </div>
        )}
      </section>

      {/* Patrons */}
      <section>
        <h2 className="text-xl font-semibold mb-3">Meus padrinhos ({patrons.length})</h2>
        {patrons.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center text-gray-500 dark:text-gray-400">
              <Users className="w-12 h-12 mx-auto mb-2 text-gray-300" />
              <p>Ainda sem padrinhos. Compartilhe seu perfil público!</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {patrons.map((p) => (
              <Card key={p.id}>
                <CardContent className="py-3 flex items-center justify-between">
                  <div>
                    <p className="font-medium">
                      {p.sponsor?.name || p.sponsor?.email?.split('@')[0] || 'Apoiador'}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">{p.tier?.name}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-verde-600 dark:text-verde-300">{formatBRL(p.amount_brl_monthly)}/mês</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">desde {new Date(p.started_at).toLocaleDateString('pt-BR')}</p>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </section>

      <TierEditor
        open={showEditor}
        onOpenChange={(v) => { setShowEditor(v); if (!v) setEditing(null); }}
        initial={editing}
        onSubmit={handleSubmit}
        loading={submitting}
      />
    </div>
  );
};

export default MyTiersPage;
