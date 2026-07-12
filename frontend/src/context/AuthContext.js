import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

import { BACKEND_URL } from '../api/mecenas';

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Restaura a sessão a partir do token salvo
  useEffect(() => {
    const initAuth = async () => {
      const accessToken = localStorage.getItem('mecenas_access_token');
      if (accessToken) {
        axios.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`;
        await fetchUserData();
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  const fetchUserData = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/auth/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Error fetching user data:', error);
      logout();
    }
  };

  const loginOAuth = async (email, password) => {
    try {
      const formData = new FormData();
      formData.append('username', email);
      formData.append('password', password);

      const response = await axios.post(
        `${BACKEND_URL}/api/auth/login`,
        formData,
        {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        }
      );

      const { access_token, refresh_token } = response.data;

      localStorage.setItem('mecenas_access_token', access_token);
      localStorage.setItem('mecenas_refresh_token', refresh_token);

      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;

      await fetchUserData();

      return { success: true };
    } catch (error) {
      console.error('Login error:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Login failed'
      };
    }
  };

  const registerOAuth = async (email, password, role = 'READER', termsAccepted = false) => {
    try {
      // Pega referral salvo (se veio via link /@handle?ref=...)
      let referral = null;
      try {
        const { getStoredReferral, clearStoredReferral } = await import('../lib/referralTracking');
        referral = getStoredReferral();
        if (referral) clearStoredReferral();
      } catch (err) {
        // Módulo opcional — não bloqueia registro se falhar
        console.warn('Referral tracking module load failed:', err?.message);
      }

      const payload = { email, password, role, terms_accepted: termsAccepted };
      if (referral?.code) {
        payload.referral_code = referral.code;
        payload.source_handle = referral.source;
      }

      const response = await axios.post(
        `${BACKEND_URL}/api/auth/register`,
        payload
      );

      const { access_token, refresh_token } = response.data;

      localStorage.setItem('mecenas_access_token', access_token);
      localStorage.setItem('mecenas_refresh_token', refresh_token);

      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;

      await fetchUserData();

      return { success: true };
    } catch (error) {
      console.error('Register error:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Registration failed'
      };
    }
  };

  const logout = () => {
    localStorage.removeItem('mecenas_access_token');
    localStorage.removeItem('mecenas_refresh_token');
    setUser(null);
    delete axios.defaults.headers.common['Authorization'];
  };

  const refreshAccessToken = async () => {
    try {
      const refreshToken = localStorage.getItem('mecenas_refresh_token');
      if (!refreshToken) {
        logout();
        return false;
      }

      // Token no CORPO do POST — nunca em query string (some de históricos/logs de borda)
      const response = await axios.post(
        `${BACKEND_URL}/api/auth/refresh`,
        new URLSearchParams({ refresh_token: refreshToken })
      );

      const { access_token, refresh_token: new_refresh_token } = response.data;

      localStorage.setItem('mecenas_access_token', access_token);
      localStorage.setItem('mecenas_refresh_token', new_refresh_token);

      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;

      return true;
    } catch (error) {
      console.error('Token refresh error:', error);
      logout();
      return false;
    }
  };

  const hasRole = (role) => !!user && Array.isArray(user.roles) && user.roles.includes(role);

  const isAuthor = () => hasRole('AUTHOR');
  const isPartner = () => hasRole('PARTNER');
  const isSponsor = () => hasRole('SPONSOR');
  const isAdmin = () => hasRole('ADMIN');

  const value = {
    user,
    loading,
    loginOAuth,
    registerOAuth,
    logout,
    refreshAccessToken,
    isAuthor,
    isPartner,
    isSponsor,
    isAdmin,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
};
