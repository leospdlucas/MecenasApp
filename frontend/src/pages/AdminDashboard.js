import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../components/ui/dialog';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { 
  Shield, Users, Book, DollarSign, TrendingUp, AlertTriangle,
  CheckCircle, XCircle, Eye, Ban, ArrowLeft, Search, FileText
} from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';

const AdminDashboard = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading, isAdmin } = useAuth();
  const [loading, setLoading] = useState(true);
  const [dashboardData, setDashboardData] = useState(null);
  const [users, setUsers] = useState([]);
  const [works, setWorks] = useState([]);
  const [pendingKYC, setPendingKYC] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedItem, setSelectedItem] = useState(null);
  const [showModerationDialog, setShowModerationDialog] = useState(false);
  const [moderationReason, setModerationReason] = useState('');
  const [moderationType, setModerationType] = useState('');

  useEffect(() => {
    if (authLoading) return;
    
    if (!user) {
      toast.error('Faça login para acessar');
      navigate('/');
      return;
    }
    
    // Check admin role
    const checkAdmin = async () => {
      try {
        await loadDashboard();
      } catch (error) {
        if (error.response?.status === 403) {
          toast.error('Acesso restrito a administradores');
          navigate('/');
        }
      }
    };
    checkAdmin();
  }, [user, authLoading, navigate]);

  const loadDashboard = async () => {
    try {
      const response = await api.get('/admin/dashboard');
      setDashboardData(response.data);
    } catch (error) {
      console.error('Erro ao carregar dashboard:', error);
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const loadUsers = async (search = '') => {
    try {
      const response = await api.get('/admin/users', { params: { search, limit: 50 } });
      setUsers(response.data.users || []);
    } catch (error) {
      console.error('Erro ao carregar usuários:', error);
    }
  };

  const loadWorks = async () => {
    try {
      const response = await api.get('/admin/works', { params: { limit: 50 } });
      setWorks(response.data.works || []);
    } catch (error) {
      console.error('Erro ao carregar obras:', error);
    }
  };

  const loadPendingKYC = async () => {
    try {
      const response = await api.get('/admin/kyc/pending');
      setPendingKYC(response.data.users || []);
    } catch (error) {
      console.error('Erro ao carregar KYC pendentes:', error);
    }
  };

  const handleModerateUser = async (userId, action) => {
    try {
      await api.post(`/admin/users/${userId}/moderate?action=${action}`, {
        reason: moderationReason
      });
      toast.success(`Usuário ${action === 'ban' ? 'banido' : action === 'suspend' ? 'suspenso' : 'ativado'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadUsers();
    } catch (error) {
      console.error('Erro ao moderar usuário:', error);
      toast.error('Erro ao moderar usuário');
    }
  };

  const handleModerateWork = async (workId, action) => {
    try {
      await api.post(`/admin/works/${workId}/moderate?action=${action}`, {
        reason: moderationReason
      });
      toast.success(`Obra ${action === 'approve' ? 'aprovada' : action === 'suspend' ? 'suspensa' : 'rejeitada'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadWorks();
    } catch (error) {
      console.error('Erro ao moderar obra:', error);
      toast.error('Erro ao moderar obra');
    }
  };

  const handleReviewKYC = async (userId, action) => {
    try {
      await api.post(`/admin/kyc/${userId}/review?action=${action}`, {
        reason: moderationReason
      });
      toast.success(`KYC ${action === 'approve' ? 'aprovado' : 'rejeitado'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadPendingKYC();
      await loadDashboard();
    } catch (error) {
      console.error('Erro ao revisar KYC:', error);
      toast.error('Erro ao revisar KYC');
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
    }).format(value / 100);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('pt-BR');
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-purple-600"></div>
      </div>
    );
  }

  const stats = dashboardData?.stats || {};

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-red-100 rounded-lg">
            <Shield className="w-8 h-8 text-red-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold">Admin Dashboard</h1>
            <p className="text-gray-600">Gerenciamento da plataforma Mecenas</p>
          </div>
        </div>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total de Usuários</CardTitle>
            <Users className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.users?.total || 0}</div>
            <p className="text-xs text-gray-500">
              {stats.users?.authors || 0} autores, {stats.users?.partners || 0} parceiros
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Obras Cadastradas</CardTitle>
            <Book className="h-4 w-4 text-purple-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.content?.works || 0}</div>
            <p className="text-xs text-gray-500">
              {stats.content?.active_campaigns || 0} campanhas ativas
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Arrecadado</CardTitle>
            <DollarSign className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {formatCurrency(stats.financial?.total_raised_brl || 0)}
            </div>
            <p className="text-xs text-gray-500">
              {stats.financial?.total_donations || 0} doações
            </p>
          </CardContent>
        </Card>

        <Card className={stats.moderation?.pending_kyc > 0 ? 'border-orange-300 bg-orange-50' : ''}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">KYC Pendentes</CardTitle>
            <AlertTriangle className={`h-4 w-4 ${stats.moderation?.pending_kyc > 0 ? 'text-orange-600' : 'text-gray-400'}`} />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.moderation?.pending_kyc || 0}</div>
            <p className="text-xs text-gray-500">Aguardando revisão</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="overview" className="w-full" onValueChange={(value) => {
        if (value === 'users') loadUsers();
        if (value === 'works') loadWorks();
        if (value === 'kyc') loadPendingKYC();
      }}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">Visão Geral</TabsTrigger>
          <TabsTrigger value="users">Usuários</TabsTrigger>
          <TabsTrigger value="works">Obras</TabsTrigger>
          <TabsTrigger value="kyc">KYC Pendentes</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>Obras Recentes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {dashboardData?.recent_works?.slice(0, 5).map((work) => (
                    <div key={work.id} className="flex justify-between items-center py-2 border-b">
                      <div>
                        <p className="font-medium">{work.titulo}</p>
                        <p className="text-sm text-gray-500">{work.categoria}</p>
                      </div>
                      <Badge variant="outline">{work.status}</Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Campanhas Recentes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {dashboardData?.recent_campaigns?.slice(0, 5).map((campaign) => (
                    <div key={campaign.id} className="flex justify-between items-center py-2 border-b">
                      <div>
                        <p className="font-medium">Campanha</p>
                        <p className="text-sm text-gray-500">
                          Meta: {formatCurrency(campaign.meta_brl)}
                        </p>
                      </div>
                      <div className="text-right">
                        <Badge variant={campaign.status === 'ACTIVE' ? 'default' : 'secondary'}>
                          {campaign.status}
                        </Badge>
                        <p className="text-sm text-green-600">
                          {formatCurrency(campaign.raised_brl)} arrecadado
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Users Tab */}
        <TabsContent value="users" className="space-y-4">
          <div className="flex items-center space-x-4">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
              <Input
                placeholder="Buscar usuários..."
                value={searchTerm}
                onChange={(e) => {
                  setSearchTerm(e.target.value);
                  loadUsers(e.target.value);
                }}
                className="pl-10"
              />
            </div>
          </div>

          <Card>
            <CardContent className="p-0">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Email</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Roles</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">KYC</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Status</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Ações</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {users.map((u) => (
                      <tr key={u.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <div>
                            <p className="font-medium">{u.email}</p>
                            <p className="text-sm text-gray-500">{u.full_name || '-'}</p>
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex flex-wrap gap-1">
                            {u.roles?.map((role) => (
                              <Badge key={role} variant="outline" className="text-xs">
                                {role}
                              </Badge>
                            ))}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={u.kyc_status === 'approved' ? 'default' : 'secondary'}>
                            {u.kyc_status || 'pending'}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <Badge 
                            variant={u.account_status === 'banned' ? 'destructive' : 'outline'}
                          >
                            {u.account_status || 'active'}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex space-x-2">
                            <Button 
                              size="sm" 
                              variant="ghost"
                              onClick={() => {
                                setSelectedItem({ type: 'user', data: u });
                                setModerationType('user');
                                setShowModerationDialog(true);
                              }}
                            >
                              <Eye className="w-4 h-4" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Works Tab */}
        <TabsContent value="works" className="space-y-4">
          <Card>
            <CardContent className="p-0">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Título</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Autor</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Categoria</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Status</th>
                      <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">Ações</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {works.map((work) => (
                      <tr key={work.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <p className="font-medium">{work.titulo}</p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-sm">{work.author?.email || '-'}</p>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant="outline">{work.categoria}</Badge>
                        </td>
                        <td className="px-4 py-3">
                          <Badge variant={work.status === 'ACTIVE' ? 'default' : 'secondary'}>
                            {work.status}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex space-x-2">
                            <Button 
                              size="sm" 
                              variant="ghost"
                              onClick={() => {
                                setSelectedItem({ type: 'work', data: work });
                                setModerationType('work');
                                setShowModerationDialog(true);
                              }}
                            >
                              <Eye className="w-4 h-4" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* KYC Tab */}
        <TabsContent value="kyc" className="space-y-4">
          {pendingKYC.length > 0 ? (
            <div className="grid gap-4">
              {pendingKYC.map((u) => (
                <Card key={u.id}>
                  <CardContent className="py-4">
                    <div className="flex justify-between items-start">
                      <div className="space-y-2">
                        <p className="font-medium">{u.email}</p>
                        <div className="text-sm text-gray-500 space-y-1">
                          <p>Nome: {u.full_name || '-'}</p>
                          <p>CPF: {u.cpf || '-'}</p>
                          <p>CNPJ: {u.cnpj || '-'}</p>
                          <p>Razão Social: {u.company_name || '-'}</p>
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        <Button
                          variant="outline"
                          className="text-green-600 border-green-600"
                          onClick={() => {
                            setSelectedItem({ type: 'kyc', data: u });
                            setModerationType('kyc_approve');
                            handleReviewKYC(u.id, 'approve');
                          }}
                        >
                          <CheckCircle className="w-4 h-4 mr-2" />
                          Aprovar
                        </Button>
                        <Button
                          variant="outline"
                          className="text-red-600 border-red-600"
                          onClick={() => {
                            setSelectedItem({ type: 'kyc', data: u });
                            setModerationType('kyc_reject');
                            setShowModerationDialog(true);
                          }}
                        >
                          <XCircle className="w-4 h-4 mr-2" />
                          Rejeitar
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <CheckCircle className="w-16 h-16 mx-auto mb-4 text-green-500" />
                <p className="text-gray-500 text-lg">Nenhum KYC pendente</p>
                <p className="text-gray-400 text-sm mt-2">Todos os KYCs foram revisados</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>

      {/* Moderation Dialog */}
      <Dialog open={showModerationDialog} onOpenChange={setShowModerationDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {moderationType === 'user' && 'Moderar Usuário'}
              {moderationType === 'work' && 'Moderar Obra'}
              {moderationType === 'kyc_reject' && 'Rejeitar KYC'}
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            {selectedItem && (
              <div className="bg-gray-50 p-4 rounded-lg">
                {selectedItem.type === 'user' && (
                  <>
                    <p><strong>Email:</strong> {selectedItem.data.email}</p>
                    <p><strong>Roles:</strong> {selectedItem.data.roles?.join(', ')}</p>
                    <p><strong>Status:</strong> {selectedItem.data.account_status || 'active'}</p>
                  </>
                )}
                {selectedItem.type === 'work' && (
                  <>
                    <p><strong>Título:</strong> {selectedItem.data.titulo}</p>
                    <p><strong>Categoria:</strong> {selectedItem.data.categoria}</p>
                    <p><strong>Status:</strong> {selectedItem.data.status}</p>
                  </>
                )}
                {selectedItem.type === 'kyc' && (
                  <>
                    <p><strong>Email:</strong> {selectedItem.data.email}</p>
                    <p><strong>Nome:</strong> {selectedItem.data.full_name}</p>
                  </>
                )}
              </div>
            )}

            <div className="space-y-2">
              <Label>Motivo (opcional)</Label>
              <Textarea
                value={moderationReason}
                onChange={(e) => setModerationReason(e.target.value)}
                placeholder="Descreva o motivo da ação..."
                rows={3}
              />
            </div>

            {moderationType === 'user' && (
              <div className="flex space-x-2">
                <Button 
                  variant="outline" 
                  className="flex-1"
                  onClick={() => handleModerateUser(selectedItem.data.id, 'activate')}
                >
                  Ativar
                </Button>
                <Button 
                  variant="outline" 
                  className="flex-1 text-orange-600"
                  onClick={() => handleModerateUser(selectedItem.data.id, 'suspend')}
                >
                  Suspender
                </Button>
                <Button 
                  variant="destructive" 
                  className="flex-1"
                  onClick={() => handleModerateUser(selectedItem.data.id, 'ban')}
                >
                  Banir
                </Button>
              </div>
            )}

            {moderationType === 'work' && (
              <div className="flex space-x-2">
                <Button 
                  variant="outline" 
                  className="flex-1 text-green-600"
                  onClick={() => handleModerateWork(selectedItem.data.id, 'approve')}
                >
                  Aprovar
                </Button>
                <Button 
                  variant="outline" 
                  className="flex-1 text-orange-600"
                  onClick={() => handleModerateWork(selectedItem.data.id, 'suspend')}
                >
                  Suspender
                </Button>
                <Button 
                  variant="destructive" 
                  className="flex-1"
                  onClick={() => handleModerateWork(selectedItem.data.id, 'reject')}
                >
                  Rejeitar
                </Button>
              </div>
            )}

            {moderationType === 'kyc_reject' && (
              <Button 
                variant="destructive" 
                className="w-full"
                onClick={() => handleReviewKYC(selectedItem.data.id, 'reject')}
              >
                Confirmar Rejeição
              </Button>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
