import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Share2, Copy, Check, Users, TrendingUp, DollarSign, Gift } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const formatBRL = (cents) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);

const StatCard = ({ icon: Icon, label, value, accent }) => (
  <Card>
    <CardContent className="p-4 flex items-center gap-3">
      <div className={`w-11 h-11 rounded-full flex items-center justify-center ${accent}`}>
        <Icon className="w-5 h-5 text-white" />
      </div>
      <div>
        <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
        <div className="text-xl font-bold">{value}</div>
      </div>
    </CardContent>
  </Card>
);

const InvitesPage = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [referrals, setReferrals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    try {
      setLoading(true);
      const [statsRes, refsRes] = await Promise.all([
        api.get('/referrals/stats'),
        api.get('/referrals/me'),
      ]);
      setStats(statsRes.data);
      setReferrals(refsRes.data || []);
    } catch (error) {
      toast.error('Erro ao carregar dados de convites');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const inviteLinkRoot = stats?.referral_code
    ? `${window.location.origin}/?ref=${stats.referral_code}&utm_source=referral&utm_medium=invite-page`
    : '';

  const authorHandle = user?.handle;
  const inviteLinkProfile = stats?.referral_code && authorHandle
    ? `${window.location.origin}/@${authorHandle}?ref=${stats.referral_code}&utm_source=referral&utm_medium=invite-page`
    : '';

  const handleCopy = async (link) => {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      toast.success('Link copiado!');
      setTimeout(() => setCopied(false), 2500);
    } catch (err) {
      console.error('Clipboard write failed:', err);
      toast.error('Falha ao copiar');
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto py-20 flex justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 px-4 py-6" data-testid="invites-page">
      <div>
        <h1 className="text-3xl font-bold flex items-center gap-2">
          <Share2 className="w-7 h-7 text-verde-600 dark:text-verde-300" /> Convide um amigo
        </h1>
        <p className="text-gray-600 dark:text-gray-300">
          Compartilhe seu link pessoal. Quando alguém apoiar um projeto via ele, você ganha a conquista "Embaixador" 🎉
        </p>
      </div>

      {/* Link pessoal */}
      <Card className="border-2 border-verde-200 bg-gradient-to-br from-verde-50 to-ouro-50">
        <CardContent className="p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Gift className="w-5 h-5 text-verde-600 dark:text-verde-300" />
            <span className="font-semibold text-verde-900 dark:text-verde-100">Seu link pessoal</span>
          </div>
          <div className="flex gap-2">
            <Input value={inviteLinkRoot} readOnly className="font-mono text-sm" data-testid="invite-link-input" />
            <Button onClick={() => handleCopy(inviteLinkRoot)} variant="default" data-testid="copy-invite-link-btn">
              {copied ? <Check className="w-4 h-4 mr-1" /> : <Copy className="w-4 h-4 mr-1" />}
              {copied ? 'Copiado' : 'Copiar'}
            </Button>
          </div>

          {inviteLinkProfile && (
            <>
              <div className="flex items-center gap-2 pt-3 border-t">
                <Share2 className="w-5 h-5 text-verde-600 dark:text-verde-300" />
                <span className="font-semibold text-verde-900 dark:text-verde-100">Link do seu perfil público</span>
              </div>
              <div className="flex gap-2">
                <Input value={inviteLinkProfile} readOnly className="font-mono text-sm" data-testid="invite-profile-link-input" />
                <Button onClick={() => handleCopy(inviteLinkProfile)} variant="outline" data-testid="copy-invite-profile-link-btn">
                  <Copy className="w-4 h-4 mr-1" />
                  Copiar
                </Button>
              </div>
            </>
          )}

          <p className="text-xs text-gray-600 dark:text-gray-300">
            Quando alguém se cadastrar via seu link e fizer sua primeira doação ou assinar uma patronagem, você é
            premiado com pontos de reputação e uma conquista especial.
          </p>
        </CardContent>
      </Card>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <StatCard icon={Users} label="Convidados" value={stats.total_invited} accent="bg-blue-500" />
          <StatCard icon={Check} label="Converteram" value={stats.total_converted} accent="bg-green-500" />
          <StatCard icon={TrendingUp} label="Taxa de conversão" value={`${stats.conversion_rate}%`} accent="bg-verde-500" />
          <StatCard icon={DollarSign} label="R$ gerados" value={formatBRL(stats.total_generated_brl)} accent="bg-pink-500" />
        </div>
      )}

      {/* Lista de convidados */}
      <section>
        <h2 className="text-xl font-semibold mb-3">Meus convidados ({referrals.length})</h2>
        {referrals.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-gray-500 dark:text-gray-400">
              <Users className="w-12 h-12 mx-auto mb-2 text-gray-300" />
              <p>Ainda sem convidados. Compartilhe seu link!</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-2">
            {referrals.map((r) => {
              const u = r.referred_user;
              const name = u?.full_name || u?.name || u?.email?.split('@')[0] || 'Convidado';
              return (
                <Card key={r.id}>
                  <CardContent className="py-3 flex justify-between items-center flex-wrap gap-2">
                    <div className="flex items-center gap-3 flex-1 min-w-[200px]">
                      <div className="w-10 h-10 rounded-full bg-gradient-to-br from-verde-500 to-verde-300 flex items-center justify-center text-white font-bold">
                        {name[0].toUpperCase()}
                      </div>
                      <div>
                        <p className="font-medium">{name}</p>
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                          Convidado em {new Date(r.created_at).toLocaleDateString('pt-BR')}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      {r.status === 'CONVERTED' ? (
                        <>
                          <Badge className="bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200">Converteu</Badge>
                          <p className="text-xs text-green-600 dark:text-green-300 mt-1">
                            {formatBRL(r.first_donation_amount_brl || 0)}
                          </p>
                        </>
                      ) : (
                        <Badge variant="secondary">Pendente</Badge>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
};

export default InvitesPage;
