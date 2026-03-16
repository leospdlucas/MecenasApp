import React from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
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
import AuthCallback from './pages/AuthCallback';
import KYCVerification from './pages/KYCVerification';
import ReputationPage from './pages/ReputationPage';
import GamificationPage from './pages/GamificationPage';
import FacetedSearchPage from './pages/FacetedSearchPage';
import { Toaster } from 'sonner';
import './App.css';

// Router component that handles OAuth callback detection
function AppRouter() {
  const location = useLocation();
  
  // Check URL fragment (not query params) for session_id - must be synchronous!
  // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
  if (location.hash?.includes('session_id=')) {
    return <AuthCallback />;
  }
  
  return (
    <>
      <Navbar />
      <main className="container mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/works/:id" element={<WorkDetail />} />
          <Route path="/create-work" element={<CreateWork />} />
          <Route path="/author/dashboard" element={<AuthorDashboard />} />
          <Route path="/partner/dashboard" element={<PartnerDashboard />} />
          <Route path="/sponsor/dashboard" element={<SponsorDashboard />} />
          <Route path="/admin/dashboard" element={<AdminDashboard />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/chat/:userId" element={<Chat />} />
          <Route path="/lives" element={<Lives />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/matching" element={<Matching />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/explore" element={<FacetedSearchPage />} />
          <Route path="/kyc" element={<KYCVerification />} />
          <Route path="/reputation" element={<ReputationPage />} />
          <Route path="/reputation/:userId" element={<ReputationPage />} />
          <Route path="/achievements" element={<GamificationPage />} />
        </Routes>
      </main>
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50">
          <AppRouter />
          <Toaster position="top-right" richColors />
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
