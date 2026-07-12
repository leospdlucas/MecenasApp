import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Heart, ExternalLink, X } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const formatBRL = (cents) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);

const STATUS_LABEL = {
  ACTIVE: { label: 'Ativa', class: 'bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200' },
  CANCELED: { label: 'Cancelada', class: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200' },
  PAST_DUE: { label: 'Pagamento pendente', class: 'bg-orange-100 dark:bg-orange-900 text-orange-700 dark:text-orange-200' },
  PAUSED: { label: 'Pausada', class: 'bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-200' },
  INCOMPLETE: { label: 'Aguardando pagamento', class: 'bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-200' },
};

const MySponsorshipsPage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [sponsorships, setSponsorships] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      setLoading(true);
      const { data } = await api.get('/sponsorships/me');
      setSponsorships(data || []);
    } catch (error) {
      toast.error('Erro ao carregar patronagens');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  // Notification de retorno do Stripe Checkout
  useEffect(() => {
    const status = searchParams.get('status');
    if (status === 'success') {
      toast.success('Patronagem ativada com sucesso! 🎉');
      setSearchParams({});
    } else if (status === 'cancel') {
      toast.info('Checkout cancelado');
      setSearchParams({});
    }
  }, []);

  const handleCancel = async (sponsorshipId) => {
    if (!window.confirm('Cancelar esta patronagem? Você continua tendo acesso até o final do ciclo atual.')) return;
    try {
      await api.delete(`/sponsorships/${sponsorshipId}`);
      toast.info('Patronagem cancelada');
      load();
    } catch (error) {
      toast.error('Erro ao cancelar');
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
    <div className="max-w-4xl mx-auto space-y-6 px-4 py-6" data-testid="my-sponsorships-page">
      <div>
        <h1 className="text-3xl font-bold flex items-center gap-2">
          <Heart className="w-7 h-7 text-pink-600 dark:text-pink-300" /> Minhas patronagens
        </h1>
        <p className="text-gray-600 dark:text-gray-300">Apoios mensais que você faz para artistas</p>
      </div>

      {sponsorships.length === 0 ? (
        <Card>
          <CardContent className="py-16 text-center">
            <Heart className="w-16 h-16 mx-auto mb-4 text-gray-300" />
            <p className="text-gray-500 dark:text-gray-400 text-lg">Você ainda não apadrinha nenhum artista</p>
            <p className="text-gray-400 text-sm mt-2">Encontre artistas no Explorar e torne-se padrinho deles</p>
            <Link to="/explore">
              <Button className="mt-4">Explorar artistas</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {sponsorships.map((s) => {
            const cfg = STATUS_LABEL[s.status] || STATUS_LABEL.INCOMPLETE;
            return (
              <Card key={s.id}>
                <CardContent className="py-4">
                  <div className="flex justify-between items-start gap-3 flex-wrap">
                    <div className="flex-1 min-w-[200px]">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="font-semibold text-lg">{s.author?.name}</h3>
                        <Badge className={cfg.class}>{cfg.label}</Badge>
                      </div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">{s.tier?.name}</p>
                      <p className="text-xs text-gray-400 mt-1">
                        Iniciada em {new Date(s.started_at).toLocaleDateString('pt-BR')}
                        {s.current_period_end && ` • Próxima cobrança: ${new Date(s.current_period_end).toLocaleDateString('pt-BR')}`}
                      </p>
                    </div>

                    <div className="text-right">
                      <p className="text-2xl font-bold text-verde-600 dark:text-verde-300">{formatBRL(s.amount_brl_monthly)}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">/mês</p>
                    </div>
                  </div>

                  <div className="flex gap-2 mt-3 flex-wrap">
                    {s.author?.handle && (
                      <Link to={`/@${s.author.handle}`}>
                        <Button variant="outline" size="sm">
                          <ExternalLink className="w-3 h-3 mr-1" /> Ver perfil
                        </Button>
                      </Link>
                    )}
                    {s.status === 'ACTIVE' && (
                      <Button
                        variant="outline"
                        size="sm"
                        className="text-red-600 dark:text-red-300"
                        onClick={() => handleCancel(s.id)}
                        data-testid={`cancel-sponsorship-${s.id}`}
                      >
                        <X className="w-3 h-3 mr-1" /> Cancelar
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default MySponsorshipsPage;
