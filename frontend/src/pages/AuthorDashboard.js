import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { PlusCircle, Eye, TrendingUp, Users, DollarSign, FileText, CheckCircle, XCircle } from 'lucide-react';
import { toast } from 'sonner';

const AuthorDashboard = () => {
  const navigate = useNavigate();
  const { user, isAuthor } = useAuth();

  React.useEffect(() => {
    if (!user || !isAuthor()) {
      toast.error('Acesso negado');
      navigate('/');
    }
  }, [user, isAuthor, navigate]);

  // Mock data
  const myWorks = [
    {
      id: 1,
      titulo: 'Romance das Estações',
      categoria: 'Literatura',
      status: 'ACTIVE',
      campaign: {
        metaBrl: 20000000,
        raisedBrl: 5000000,
        backersCount: 42,
        daysLeft: 30,
      },
    },
  ];

  const offers = [
    {
      id: 1,
      work: 'Romance das Estações',
      partner: 'Editora Cultural S.A.',
      status: 'SENT',
      amount: 50000000,
      createdAt: '2025-12-01',
    },
  ];

  const totalRaised = myWorks.reduce((sum, work) => sum + (work.campaign?.raisedBrl || 0), 0);
  const totalBackers = myWorks.reduce((sum, work) => sum + (work.campaign?.backersCount || 0), 0);

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const handleAcceptOffer = (offerId) => {
    toast.success('Oferta aceita!');
  };

  const handleRejectOffer = (offerId) => {
    toast.info('Oferta rejeitada');
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Dashboard do Autor</h1>
          <p className="text-gray-600 mt-1">Gerencie suas obras e acompanhe o progresso</p>
        </div>
        <Button
          onClick={() => navigate('/create-work')}
          className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
          data-testid="create-work-btn"
        >
          <PlusCircle className="w-4 h-4 mr-2" />
          Nova Obra
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Arrecadado</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(totalRaised)}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Apoiadores</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalBackers}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Obras Publicadas</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{myWorks.length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ofertas Pendentes</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{offers.filter(o => o.status === 'SENT').length}</div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="works" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="works">Minhas Obras</TabsTrigger>
          <TabsTrigger value="offers">Ofertas Recebidas</TabsTrigger>
        </TabsList>

        <TabsContent value="works" className="space-y-4">
          {myWorks.map((work) => {
            const progress = (work.campaign.raisedBrl / work.campaign.metaBrl) * 100;
            return (
              <Card key={work.id}>
                <CardHeader>
                  <div className="flex justify-between items-start">
                    <div>
                      <CardTitle>{work.titulo}</CardTitle>
                      <CardDescription className="mt-2">
                        <Badge variant="secondary">{work.categoria}</Badge>
                        <Badge variant="outline" className="ml-2">
                          {work.status}
                        </Badge>
                      </CardDescription>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => navigate(`/works/${work.id}`)}
                      data-testid={`view-work-${work.id}-btn`}
                    >
                      <Eye className="w-4 h-4 mr-2" />
                      Ver Página
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm mb-2">
                        <span className="font-medium">{formatCurrency(work.campaign.raisedBrl)}</span>
                        <span className="text-gray-500">de {formatCurrency(work.campaign.metaBrl)}</span>
                      </div>
                      <Progress value={progress} className="h-2" />
                      <p className="text-sm text-gray-500 mt-2">{Math.round(progress)}% alcançado</p>
                    </div>

                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-gray-500">Apoiadores</p>
                        <p className="font-semibold">{work.campaign.backersCount}</p>
                      </div>
                      <div>
                        <p className="text-gray-500">Dias Restantes</p>
                        <p className="font-semibold">{work.campaign.daysLeft}</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </TabsContent>

        <TabsContent value="offers" className="space-y-4">
          {offers.map((offer) => (
            <Card key={offer.id}>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg">{offer.partner}</CardTitle>
                    <CardDescription>Oferta para: {offer.work}</CardDescription>
                  </div>
                  <Badge
                    variant={offer.status === 'SENT' ? 'default' : 'secondary'}
                  >
                    {offer.status === 'SENT' ? 'Pendente' : offer.status}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <p className="text-sm text-gray-500">Valor da Oferta</p>
                    <p className="text-2xl font-bold text-green-600">{formatCurrency(offer.amount)}</p>
                  </div>
                  {offer.status === 'SENT' && (
                    <div className="flex space-x-2">
                      <Button
                        onClick={() => handleAcceptOffer(offer.id)}
                        className="flex-1 bg-green-600 hover:bg-green-700"
                        data-testid={`accept-offer-${offer.id}-btn`}
                      >
                        <CheckCircle className="w-4 h-4 mr-2" />
                        Aceitar
                      </Button>
                      <Button
                        onClick={() => handleRejectOffer(offer.id)}
                        variant="outline"
                        className="flex-1"
                        data-testid={`reject-offer-${offer.id}-btn`}
                      >
                        <XCircle className="w-4 h-4 mr-2" />
                        Rejeitar
                      </Button>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
          {offers.length === 0 && (
            <Card>
              <CardContent className="py-12 text-center">
                <p className="text-gray-500">Nenhuma oferta recebida ainda</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default AuthorDashboard;
