import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { Building2, Send, CreditCard, FileText } from 'lucide-react';
import { toast } from 'sonner';
import { offersAPI, subscriptionsAPI } from '../api/mecenas';

const PartnerDashboard = () => {
  const navigate = useNavigate();
  const { user, isPartner } = useAuth();
  const [showOfferDialog, setShowOfferDialog] = useState(false);
  const [offerForm, setOfferForm] = useState({
    workId: '',
    amount: '',
    terms: '',
  });

  // Auth is handled by ProtectedRoute in App.js

  // Mock data
  const myOffers = [
    {
      id: 1,
      work: 'Romance das Estações',
      author: 'Maria Silva',
      amount: 50000000,
      status: 'SENT',
      createdAt: '2025-12-01',
    },
  ];

  const subscriptionStatus = {
    active: true,
    plan: 'monthly',
    price: 9900,
    nextBilling: '2026-01-15',
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const handleCreateOffer = async () => {
    if (!offerForm.workId || !offerForm.amount) {
      toast.error('Preencha todos os campos obrigatórios');
      return;
    }

    try {
      await offersAPI.create({
        workId: parseInt(offerForm.workId),
        termos: { amount: parseInt(offerForm.amount) * 100, terms: offerForm.terms },
      });
      toast.success('Oferta enviada com sucesso!');
      setShowOfferDialog(false);
      setOfferForm({ workId: '', amount: '', terms: '' });
    } catch (error) {
      console.error('Erro ao criar oferta:', error);
      toast.error('Erro ao enviar oferta. Tente novamente.');
    }
  };

  const handleSubscribe = async (plan) => {
    try {
      const response = await subscriptionsAPI.createCheckout(plan);
      if (response.data.url) {
        window.location.href = response.data.url;
      }
    } catch (error) {
      console.error('Erro ao criar assinatura:', error);
      toast.error('Erro ao processar assinatura.');
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Dashboard do Parceiro</h1>
          <p className="text-gray-600 dark:text-gray-300 mt-1">Gerencie suas ofertas e assinaturas</p>
        </div>
        <Dialog open={showOfferDialog} onOpenChange={setShowOfferDialog}>
          <DialogTrigger asChild>
            <Button className="bg-gradient-to-r from-verde-700 to-verde-600 hover:from-verde-700 hover:to-blue-700" data-testid="create-offer-btn">
              <Send className="w-4 h-4 mr-2" />
              Nova Oferta
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Enviar Nova Oferta</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="workId">ID da Obra *</Label>
                <Input
                  id="workId"
                  type="number"
                  placeholder="1"
                  value={offerForm.workId}
                  onChange={(e) => setOfferForm({ ...offerForm, workId: e.target.value })}
                  data-testid="offer-work-id-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="amount">Valor da Oferta (R$) *</Label>
                <Input
                  id="amount"
                  type="number"
                  placeholder="50000"
                  value={offerForm.amount}
                  onChange={(e) => setOfferForm({ ...offerForm, amount: e.target.value })}
                  data-testid="offer-amount-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="terms">Termos da Oferta</Label>
                <Textarea
                  id="terms"
                  placeholder="Descreva os termos e condições da parceria..."
                  value={offerForm.terms}
                  onChange={(e) => setOfferForm({ ...offerForm, terms: e.target.value })}
                  rows={4}
                />
              </div>
              <Button onClick={handleCreateOffer} className="w-full" data-testid="submit-offer-btn">
                Enviar Oferta
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ofertas Enviadas</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{myOffers.length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ofertas Aceitas</CardTitle>
            <Building2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {myOffers.filter((o) => o.status === 'ACCEPTED').length}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Assinatura</CardTitle>
            <CreditCard className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {subscriptionStatus.active ? 'Ativa' : 'Inativa'}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="offers" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="offers">Minhas Ofertas</TabsTrigger>
          <TabsTrigger value="subscription">Assinatura</TabsTrigger>
        </TabsList>

        <TabsContent value="offers" className="space-y-4">
          {myOffers.map((offer) => (
            <Card key={offer.id}>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg">{offer.work}</CardTitle>
                    <CardDescription>Por: {offer.author}</CardDescription>
                  </div>
                  <Badge variant={offer.status === 'SENT' ? 'default' : offer.status === 'ACCEPTED' ? 'success' : 'secondary'}>
                    {offer.status === 'SENT' ? 'Pendente' : offer.status === 'ACCEPTED' ? 'Aceita' : 'Rejeitada'}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Valor da Oferta</p>
                    <p className="text-2xl font-bold text-verde-600 dark:text-verde-300">{formatCurrency(offer.amount)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Data de Envio</p>
                    <p className="text-sm">{new Date(offer.createdAt).toLocaleDateString('pt-BR')}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
          {myOffers.length === 0 && (
            <Card>
              <CardContent className="py-12 text-center">
                <p className="text-gray-500 dark:text-gray-400">Nenhuma oferta enviada ainda</p>
                <Button className="mt-4" onClick={() => setShowOfferDialog(true)}>
                  Enviar Primeira Oferta
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="subscription">
          <Card>
            <CardHeader>
              <CardTitle>Gerenciar Assinatura</CardTitle>
              <CardDescription>
                Mantenha sua assinatura ativa para continuar fazendo ofertas
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {subscriptionStatus.active ? (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-950 border border-green-200 rounded-lg">
                    <div>
                      <p className="font-semibold text-green-800 dark:text-green-200">Assinatura Ativa</p>
                      <p className="text-sm text-green-600 dark:text-green-300">
                        Plano {subscriptionStatus.plan === 'monthly' ? 'Mensal' : 'Anual'}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-2xl font-bold text-green-600 dark:text-green-300">
                        {formatCurrency(subscriptionStatus.price)}
                      </p>
                      <p className="text-xs text-green-600 dark:text-green-300">por mês</p>
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Próxima cobrança</p>
                    <p className="font-semibold">
                      {new Date(subscriptionStatus.nextBilling).toLocaleDateString('pt-BR')}
                    </p>
                  </div>
                  <Button variant="outline" className="w-full">
                    Cancelar Assinatura
                  </Button>
                </div>
              ) : (
                <div className="space-y-4">
                  <p className="text-gray-600 dark:text-gray-300">Escolha um plano para começar a fazer ofertas:</p>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <Card className="border-2">
                      <CardHeader>
                        <CardTitle className="text-lg">Semanal</CardTitle>
                        <CardDescription>R$ 29,90/semana</CardDescription>
                      </CardHeader>
                      <CardContent>
                        <Button onClick={() => handleSubscribe('weekly')} className="w-full" data-testid="subscribe-weekly-btn">
                          Assinar
                        </Button>
                      </CardContent>
                    </Card>
                    <Card className="border-2 border-verde-500">
                      <CardHeader>
                        <CardTitle className="text-lg">Mensal</CardTitle>
                        <CardDescription>R$ 99,00/mês</CardDescription>
                        <Badge className="w-fit">Mais Popular</Badge>
                      </CardHeader>
                      <CardContent>
                        <Button onClick={() => handleSubscribe('monthly')} className="w-full bg-verde-600 hover:bg-verde-700" data-testid="subscribe-monthly-btn">
                          Assinar
                        </Button>
                      </CardContent>
                    </Card>
                    <Card className="border-2">
                      <CardHeader>
                        <CardTitle className="text-lg">Anual</CardTitle>
                        <CardDescription>R$ 999,00/ano</CardDescription>
                        <Badge variant="secondary" className="w-fit">
                          Economize 16%
                        </Badge>
                      </CardHeader>
                      <CardContent>
                        <Button onClick={() => handleSubscribe('annual')} className="w-full" data-testid="subscribe-annual-btn">
                          Assinar
                        </Button>
                      </CardContent>
                    </Card>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default PartnerDashboard;
