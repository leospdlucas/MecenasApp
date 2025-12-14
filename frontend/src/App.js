import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import WorkDetail from './pages/WorkDetail';
import CreateWork from './pages/CreateWork';
import AuthorDashboard from './pages/AuthorDashboard';
import PartnerDashboard from './pages/PartnerDashboard';
import { Toaster } from 'sonner';
import './App.css';

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50">
          <Navbar />
          <main className="container mx-auto px-4 py-8">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/works/:id" element={<WorkDetail />} />
              <Route path="/create-work" element={<CreateWork />} />
              <Route path="/author/dashboard" element={<AuthorDashboard />} />
              <Route path="/partner/dashboard" element={<PartnerDashboard />} />
            </Routes>
          </main>
          <Toaster position="top-right" richColors />
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
