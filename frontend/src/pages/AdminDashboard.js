import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Shield, ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';
import api from '../api/mecenas';
import { AdminStatsCards } from '../components/admin/AdminStatsCards';
import { AdminOverviewTab } from '../components/admin/AdminOverviewTab';
import { AdminUsersTab } from '../components/admin/AdminUsersTab';
import { AdminWorksTab } from '../components/admin/AdminWorksTab';
import { AdminKYCTab } from '../components/admin/AdminKYCTab';
import { AdminModerationDialog } from '../components/admin/AdminModerationDialog';

const AdminDashboard = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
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

  const loadDashboard = useCallback(async () => {
    try {
      const response = await api.get('/admin/dashboard');
      setDashboardData(response.data);
    } catch (error) {
      if (error.response?.status === 403) {
        toast.error('Acesso restrito a administradores');
      }
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    loadDashboard().catch(() => {});
  }, [user, loadDashboard]);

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
      await api.post(`/admin/users/${userId}/moderate?action=${action}`, { reason: moderationReason });
      toast.success(`Usuário ${action === 'ban' ? 'banido' : action === 'suspend' ? 'suspenso' : 'ativado'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadUsers();
    } catch (error) {
      toast.error('Erro ao moderar usuário');
    }
  };

  const handleModerateWork = async (workId, action) => {
    try {
      await api.post(`/admin/works/${workId}/moderate?action=${action}`, { reason: moderationReason });
      toast.success(`Obra ${action === 'approve' ? 'aprovada' : action === 'suspend' ? 'suspensa' : 'rejeitada'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadWorks();
    } catch (error) {
      toast.error('Erro ao moderar obra');
    }
  };

  const handleReviewKYC = async (userId, action) => {
    try {
      await api.post(`/admin/kyc/${userId}/review?action=${action}`, { reason: moderationReason });
      toast.success(`KYC ${action === 'approve' ? 'aprovado' : 'rejeitado'}`);
      setShowModerationDialog(false);
      setModerationReason('');
      await loadPendingKYC();
      await loadDashboard();
    } catch (error) {
      toast.error('Erro ao revisar KYC');
    }
  };

  const handleSelectUser = (u) => {
    setSelectedItem({ type: 'user', data: u });
    setModerationType('user');
    setShowModerationDialog(true);
  };

  const handleSelectWork = (work) => {
    setSelectedItem({ type: 'work', data: work });
    setModerationType('work');
    setShowModerationDialog(true);
  };

  const handleApproveKYC = (u) => {
    setSelectedItem({ type: 'kyc', data: u });
    handleReviewKYC(u.id, 'approve');
  };

  const handleRejectKYC = (u) => {
    setSelectedItem({ type: 'kyc', data: u });
    setModerationType('kyc_reject');
    setShowModerationDialog(true);
  };

  const handleSearchUsers = (term) => {
    setSearchTerm(term);
    loadUsers(term);
  };

  const handleTabChange = (value) => {
    if (value === 'users') loadUsers();
    if (value === 'works') loadWorks();
    if (value === 'kyc') loadPendingKYC();
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  const stats = dashboardData?.stats || {};

  return (
    <div className="max-w-7xl mx-auto space-y-6" data-testid="admin-dashboard">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)} data-testid="back-btn">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-red-100 dark:bg-red-900 rounded-lg">
            <Shield className="w-8 h-8 text-red-600 dark:text-red-300" />
          </div>
          <div>
            <h1 className="text-3xl font-bold">Admin Dashboard</h1>
            <p className="text-gray-600 dark:text-gray-300">Gerenciamento da plataforma Mecenas</p>
          </div>
        </div>
      </div>

      <AdminStatsCards stats={stats} />

      <Tabs defaultValue="overview" className="w-full" onValueChange={handleTabChange}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview" data-testid="tab-overview">Visão Geral</TabsTrigger>
          <TabsTrigger value="users" data-testid="tab-users">Usuários</TabsTrigger>
          <TabsTrigger value="works" data-testid="tab-works">Obras</TabsTrigger>
          <TabsTrigger value="kyc" data-testid="tab-kyc">KYC Pendentes</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <AdminOverviewTab
            recentWorks={dashboardData?.recent_works || []}
            recentCampaigns={dashboardData?.recent_campaigns || []}
          />
        </TabsContent>

        <TabsContent value="users" className="space-y-4">
          <AdminUsersTab
            users={users}
            searchTerm={searchTerm}
            onSearch={handleSearchUsers}
            onSelectUser={handleSelectUser}
          />
        </TabsContent>

        <TabsContent value="works" className="space-y-4">
          <AdminWorksTab works={works} onSelectWork={handleSelectWork} />
        </TabsContent>

        <TabsContent value="kyc" className="space-y-4">
          <AdminKYCTab pendingKYC={pendingKYC} onApprove={handleApproveKYC} onReject={handleRejectKYC} />
        </TabsContent>
      </Tabs>

      <AdminModerationDialog
        open={showModerationDialog}
        onOpenChange={setShowModerationDialog}
        selectedItem={selectedItem}
        moderationType={moderationType}
        moderationReason={moderationReason}
        setModerationReason={setModerationReason}
        onModerateUser={handleModerateUser}
        onModerateWork={handleModerateWork}
        onReviewKYC={handleReviewKYC}
      />
    </div>
  );
};

export default AdminDashboard;
