import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { ShieldCheck, MapPin, Trophy, Users, DollarSign, Megaphone, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import { TierCard } from '../components/TierCard';
import { ShareProfileButton } from '../components/ShareProfileButton';

const formatBRL = (cents) =>
  new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);

const formatDate = (iso) => {
  try {
    return new Date(iso).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' });
  } catch {
    return iso;
  }
};

const StatBox = ({ icon: Icon, label, value, accent }) => (
  <div className="flex flex-col items-center gap-1 px-4 py-3 rounded-lg bg-white/80 backdrop-blur">
    <Icon className={`w-5 h-5 ${accent || 'text-gray-500 dark:text-gray-400'}`} />
    <div className="text-2xl font-bold">{value}</div>
    <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
  </div>
);

const AuthorPublicProfile = () => {
  const { atHandle } = useParams();
  const handle = atHandle?.startsWith('@') ? atHandle.slice(1) : null;
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    if (!handle) {
      setLoading(false);
      setProfile(null);
      return;
    }
    try {
      setLoading(true);
      const { data } = await api.get(`/profiles/by-handle/${handle}`);
      setProfile(data);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Perfil não encontrado');
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, [handle]);

  useEffect(() => { load(); }, [load]);

  const handleSponsor = async (tier) => {
    if (!user) {
      toast.error('Faça login para se tornar padrinho');
      return;
    }
    if (user.id === profile?.user?.id) {
      toast.error('Você não pode patrocinar a si mesmo');
      return;
    }
    try {
      setSubmitting(true);
      const { data } = await api.post('/sponsorships/checkout', {
        tier_id: tier.id,
        origin_url: window.location.origin,
      });
      if (data.dev_mode) {
        toast.success('Patronagem ativada (modo dev)!');
        load();
      } else if (data.url) {
        window.location.href = data.url;
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao iniciar checkout');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto py-20 flex justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }
  if (!profile) {
    return (
      <div className="max-w-4xl mx-auto py-20 text-center" data-testid="profile-not-found">
        <p className="text-gray-500 dark:text-gray-400">Perfil não encontrado.</p>
        <Link to="/" className="text-verde-600 dark:text-verde-300 underline mt-4 inline-block">Voltar para o início</Link>
      </div>
    );
  }

  const u = profile.user;
  const stats = profile.stats;
  const isAuthor = u.roles.includes('AUTHOR');

  return (
    <div className="max-w-5xl mx-auto pb-12" data-testid="author-public-profile">
      {/* Cover */}
      <div
        className="h-48 md:h-64 rounded-b-2xl bg-gradient-to-br from-verde-700 via-verde-500 to-ouro-400"
        style={u.cover_url ? { backgroundImage: `url(${u.cover_url})`, backgroundSize: 'cover', backgroundPosition: 'center' } : {}}
      />

      {/* Header */}
      <div className="px-4 -mt-16 relative">
        <div className="flex items-end gap-4 flex-wrap">
          <div className="w-32 h-32 rounded-full border-4 border-white bg-gradient-to-br from-verde-700 to-verde-600 flex items-center justify-center shadow-lg overflow-hidden">
            {u.avatar_url ? (
              <img src={u.avatar_url} alt={u.name} className="w-full h-full object-cover" />
            ) : (
              <span className="text-white text-4xl font-bold">{u.name[0].toUpperCase()}</span>
            )}
          </div>

          <div className="flex-1 min-w-[200px] pb-2">
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-3xl font-bold">{u.name}</h1>
              {u.is_kyc_verified && (
                <Badge className="bg-blue-600 hover:bg-blue-700">
                  <ShieldCheck className="w-3 h-3 mr-1" />
                  Verificado
                </Badge>
              )}
              {u.reputation_level && u.reputation_level !== 'standard' && (
                <Badge variant="outline" className="capitalize">
                  <Trophy className="w-3 h-3 mr-1" />
                  {u.reputation_level}
                </Badge>
              )}
            </div>
            <p className="text-gray-500 dark:text-gray-400">@{u.handle}</p>
          </div>

          <div className="pb-2">
            <ShareProfileButton handle={u.handle} authorName={u.name} />
          </div>
        </div>

        {/* Bio + Social */}
        {u.bio && (
          <p className="text-gray-700 dark:text-gray-200 max-w-2xl mt-4 leading-relaxed">{u.bio}</p>
        )}

        {u.social_links && Object.keys(u.social_links).length > 0 && (
          <div className="flex gap-3 mt-3">
            {Object.entries(u.social_links).map(([platform, url]) => (
              <a key={platform} href={url} target="_blank" rel="noopener noreferrer"
                className="text-sm text-verde-600 dark:text-verde-300 hover:underline flex items-center gap-1">
                {platform} <ExternalLink className="w-3 h-3" />
              </a>
            ))}
          </div>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-6">
          <StatBox icon={Megaphone} label="obras" value={stats.works_count} accent="text-verde-600 dark:text-verde-300" />
          <StatBox icon={Users} label="seguidores" value={stats.followers_count} accent="text-blue-600 dark:text-blue-300" />
          <StatBox icon={DollarSign} label="arrecadado" value={formatBRL(stats.total_raised_brl)} accent="text-green-600 dark:text-green-300" />
          <StatBox icon={Trophy} label="padrinhos ativos" value={stats.active_patrons} accent="text-pink-600 dark:text-pink-300" />
        </div>
      </div>

      {/* Tiers */}
      {isAuthor && profile.tiers.length > 0 && (
        <section className="mt-10 px-4" data-testid="profile-tiers-section">
          <h2 className="text-2xl font-bold mb-4">💖 Apoie mensalmente</h2>
          <p className="text-gray-600 dark:text-gray-300 mb-4">
            Torne-se padrinho de {u.name} e contribua todos os meses para sustentar a arte.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {profile.tiers.map((tier) => (
              <TierCard
                key={tier.id}
                tier={tier}
                onSponsor={() => !submitting && handleSponsor(tier)}
                isAuthor={false}
              />
            ))}
          </div>
        </section>
      )}

      {/* Works */}
      {isAuthor && profile.works.length > 0 && (
        <section className="mt-10 px-4">
          <h2 className="text-2xl font-bold mb-4">🎨 Obras</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {profile.works.map((work) => (
              <Link key={work.id} to={`/works/${work.id}`}>
                <Card className="hover:shadow-lg transition-shadow h-full">
                  <CardContent className="pt-4">
                    <Badge variant="outline" className="mb-2">{work.categoria}</Badge>
                    <h3 className="font-semibold text-lg mb-1 line-clamp-2">{work.titulo}</h3>
                    {work.cidade && (
                      <p className="text-sm text-gray-500 dark:text-gray-400 flex items-center gap-1">
                        <MapPin className="w-3 h-3" />{work.cidade}/{work.estado}
                      </p>
                    )}
                    {work.campaign && (
                      <div className="mt-3 pt-3 border-t">
                        <div className="flex justify-between text-sm">
                          <span className="text-green-600 dark:text-green-300 font-medium">{formatBRL(work.campaign.raised_brl || 0)}</span>
                          <span className="text-gray-500 dark:text-gray-400">de {formatBRL(work.campaign.meta_brl)}</span>
                        </div>
                        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 mt-2">
                          <div className="bg-verde-600 h-2 rounded-full"
                            style={{ width: `${Math.min(100, (work.campaign.raised_brl / work.campaign.meta_brl) * 100)}%` }} />
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Recent Updates */}
      {profile.recent_updates && profile.recent_updates.length > 0 && (
        <section className="mt-10 px-4">
          <h2 className="text-2xl font-bold mb-4">📣 Últimas atualizações</h2>
          <div className="space-y-3">
            {profile.recent_updates.slice(0, 5).map((u) => (
              <Card key={u.id}>
                <CardContent className="py-3">
                  <p className="text-xs text-gray-500 dark:text-gray-400">{formatDate(u.created_at)}</p>
                  <h3 className="font-semibold">{u.title}</h3>
                  <p className="text-sm text-gray-700 dark:text-gray-200 line-clamp-2">{u.content}</p>
                  <Link to={`/works/${u.work_id}?tab=updates`} className="text-xs text-verde-600 dark:text-verde-300 hover:underline mt-1 inline-block">
                    Ler mais →
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      )}
    </div>
  );
};

export default AuthorPublicProfile;
