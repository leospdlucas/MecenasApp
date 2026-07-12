import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import WorkDetail from './pages/WorkDetail';
import CreateWork from './pages/CreateWork';
import AuthorDashboard from './pages/AuthorDashboard';
import PartnerDashboard from './pages/PartnerDashboard';
import SponsorDashboard from './pages/SponsorDashboard';
import AdminDashboard from './pages/AdminDashboard';
import Chat from './pages/Chat';
import Lives from './pages/Lives';
import Notifications from './pages/Notifications';
import Matching from './pages/Matching';
import SearchPage from './pages/SearchPage';
import KYCVerification from './pages/KYCVerification';
import ReputationPage from './pages/ReputationPage';
import GamificationPage from './pages/GamificationPage';
import FacetedSearchPage from './pages/FacetedSearchPage';
import AuthorReportsPage from './pages/AuthorReportsPage';
import GalleriesPage from './pages/GalleriesPage';
import AuthorPublicProfile from './pages/AuthorPublicProfile';
import MyTiersPage from './pages/MyTiersPage';
import MySponsorshipsPage from './pages/MySponsorshipsPage';
import InvitesPage from './pages/InvitesPage';
import VerifyEmail from './pages/VerifyEmail';
import ResetPassword from './pages/ResetPassword';
import TermsOfUse from './pages/TermsOfUse';
import PrivacyPolicy from './pages/PrivacyPolicy';
import AccountSettings from './pages/AccountSettings';
import VerifyEmailBanner from './components/VerifyEmailBanner';
import { captureReferralFromUrl } from './lib/referralTracking';
import { initTheme } from './lib/theme';
import { Toaster } from 'sonner';
import './App.css';

// Captura ?ref= da URL assim que o app carrega
captureReferralFromUrl();
// Aplica o tema (claro/escuro) antes do primeiro render, sem "flash"
initTheme();

function AppRouter() {
  return (
    <>
      <Navbar />
      <VerifyEmailBanner />
      <main className="container mx-auto px-4 py-8">
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<Home />} />
          <Route path="/verificar-email" element={<VerifyEmail />} />
          <Route path="/redefinir-senha" element={<ResetPassword />} />
          <Route path="/termos" element={<TermsOfUse />} />
          <Route path="/privacidade" element={<PrivacyPolicy />} />
          <Route path="/conta" element={<ProtectedRoute><AccountSettings /></ProtectedRoute>} />
          <Route path="/works/:id" element={<WorkDetail />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/explore" element={<FacetedSearchPage />} />
          <Route path="/lives" element={<Lives />} />
          <Route path="/galleries" element={<GalleriesPage />} />
          <Route path="/achievements" element={<GamificationPage />} />
          <Route path="/reputation/:userId" element={<ReputationPage />} />

          {/* Protected: any logged-in user */}
          <Route path="/create-work" element={<ProtectedRoute roles={['AUTHOR']}><CreateWork /></ProtectedRoute>} />
          <Route path="/chat" element={<ProtectedRoute><Chat /></ProtectedRoute>} />
          <Route path="/chat/:userId" element={<ProtectedRoute><Chat /></ProtectedRoute>} />
          <Route path="/notifications" element={<ProtectedRoute><Notifications /></ProtectedRoute>} />
          <Route path="/matching" element={<ProtectedRoute><Matching /></ProtectedRoute>} />
          <Route path="/kyc" element={<ProtectedRoute><KYCVerification /></ProtectedRoute>} />
          <Route path="/reputation" element={<ProtectedRoute><ReputationPage /></ProtectedRoute>} />

          {/* Role-specific dashboards */}
          <Route path="/author/dashboard" element={<ProtectedRoute roles={['AUTHOR']}><AuthorDashboard /></ProtectedRoute>} />
          <Route path="/author/reports" element={<ProtectedRoute roles={['AUTHOR']}><AuthorReportsPage /></ProtectedRoute>} />
          <Route path="/partner/dashboard" element={<ProtectedRoute roles={['PARTNER']}><PartnerDashboard /></ProtectedRoute>} />
          <Route path="/sponsor/dashboard" element={<ProtectedRoute><SponsorDashboard /></ProtectedRoute>} />
          <Route path="/admin/dashboard" element={<ProtectedRoute roles={['ADMIN']}><AdminDashboard /></ProtectedRoute>} />

          {/* Patronagem (Padrinho do Artista) */}
          <Route path="/dashboard/tiers" element={<ProtectedRoute roles={['AUTHOR']}><MyTiersPage /></ProtectedRoute>} />
          <Route path="/dashboard/my-patrons" element={<ProtectedRoute roles={['AUTHOR']}><MyTiersPage /></ProtectedRoute>} />
          <Route path="/dashboard/sponsorships" element={<ProtectedRoute><MySponsorshipsPage /></ProtectedRoute>} />

          {/* Convites / Embaixadores */}
          <Route path="/dashboard/invites" element={<ProtectedRoute><InvitesPage /></ProtectedRoute>} />

          {/* Perfil público estilo Instagram (deve vir por último para não capturar outras rotas) */}
          <Route path="/:atHandle" element={<AuthorPublicProfile />} />
        </Routes>
      </main>
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-gradient-to-br from-verde-50 via-white to-blue-50 dark:from-gray-950 dark:via-gray-900 dark:to-gray-950">
          <AppRouter />
          <Toaster position="top-right" richColors />
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
