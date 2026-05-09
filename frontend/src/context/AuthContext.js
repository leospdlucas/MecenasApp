import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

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
  const [useOAuth, setUseOAuth] = useState(false); // Toggle between OAuth and Dev mode

  // Load user from localStorage on mount
  useEffect(() => {
    const initAuth = async () => {
      const accessToken = localStorage.getItem('mecenas_access_token');
      const devEmail = localStorage.getItem('mecenas_user_email');
      
      if (accessToken) {
        // OAuth2 mode
        setUseOAuth(true);
        axios.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`;
        // Fetch user data and wait for it
        await fetchUserData();
      } else if (devEmail) {
        // Dev mode
        const devRole = localStorage.getItem('mecenas_user_role');
        setUser({ email: devEmail, role: devRole, roles: [devRole] });
        axios.defaults.headers.common['X-Dev-Email'] = devEmail;
      }
      setLoading(false);
    };
    
    initAuth();
  }, []);

  const fetchUserData = async () => {
    try {
      const response = await axios.get(`${process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'}/api/auth/me`);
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
        `${process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'}/api/auth/login`,
        formData,
        {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        }
      );

      const { access_token, refresh_token } = response.data;
      
      localStorage.setItem('mecenas_access_token', access_token);
      localStorage.setItem('mecenas_refresh_token', refresh_token);
      
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      delete axios.defaults.headers.common['X-Dev-Email'];
      
      setUseOAuth(true);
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

  const registerOAuth = async (email, password, role = 'READER') => {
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

      const payload = { email, password, role };
      if (referral?.code) {
        payload.referral_code = referral.code;
        payload.source_handle = referral.source;
      }

      const response = await axios.post(
        `${process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'}/api/auth/register`,
        payload
      );

      const { access_token, refresh_token } = response.data;
      
      localStorage.setItem('mecenas_access_token', access_token);
      localStorage.setItem('mecenas_refresh_token', refresh_token);
      
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      delete axios.defaults.headers.common['X-Dev-Email'];
      
      setUseOAuth(true);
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

  const loginDev = async (email, role) => {
    localStorage.setItem('mecenas_user_email', email);
    localStorage.setItem('mecenas_user_role', role);
    axios.defaults.headers.common['X-Dev-Email'] = email;
    delete axios.defaults.headers.common['Authorization'];
    setUseOAuth(false);
    
    // Fetch user data to get the ID
    try {
      const response = await axios.get(`${process.env.REACT_APP_BACKEND_URL}/api/kyc/status`);
      // The backend creates the user if it doesn't exist and returns KYC status
      // We need to call another endpoint to get the user ID
      const userResponse = await axios.get(`${process.env.REACT_APP_BACKEND_URL}/api/auth/me`);
      const userData = userResponse.data;
      setUser({ 
        id: userData.id, 
        email: userData.email || email, 
        role, 
        roles: userData.roles || [role] 
      });
    } catch (error) {
      // If /api/auth/me fails, generate a consistent ID from email
      const id = btoa(email).replace(/[^a-zA-Z0-9]/g, '').substring(0, 36);
      setUser({ id, email, role, roles: [role] });
    }
  };

  const logout = () => {
    localStorage.removeItem('mecenas_access_token');
    localStorage.removeItem('mecenas_refresh_token');
    localStorage.removeItem('mecenas_user_email');
    localStorage.removeItem('mecenas_user_role');
    localStorage.removeItem('mecenas_google_session');
    setUser(null);
    delete axios.defaults.headers.common['Authorization'];
    delete axios.defaults.headers.common['X-Dev-Email'];
    setUseOAuth(false);
  };

  // Google OAuth login - redirects to Emergent Auth
  // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
  const loginWithGoogle = () => {
    const redirectUrl = window.location.origin + '/';
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  // Set user from Google OAuth callback
  const setUserFromGoogle = (userData) => {
    setUser(userData);
    setUseOAuth(true);
    if (userData) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${localStorage.getItem('mecenas_access_token')}`;
    }
  };

  const refreshAccessToken = async () => {
    try {
      const refreshToken = localStorage.getItem('mecenas_refresh_token');
      if (!refreshToken) {
        logout();
        return false;
      }

      const response = await axios.post(
        `${process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'}/api/auth/refresh?refresh_token=${refreshToken}`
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

  const isAuthor = () => {
    if (!user) return false;
    // Check both role (dev mode) and roles array (oauth mode)
    return user.role === 'AUTHOR' || (user.roles && user.roles.includes('AUTHOR'));
  };

  const isPartner = () => {
    if (!user) return false;
    return user.role === 'PARTNER' || (user.roles && user.roles.includes('PARTNER'));
  };

  const isSponsor = () => {
    if (!user) return false;
    return user.role === 'SPONSOR' || (user.roles && user.roles.includes('SPONSOR'));
  };

  const isAdmin = () => {
    if (!user) return false;
    return user.role === 'ADMIN' || (user.roles && user.roles.includes('ADMIN'));
  };

  const value = {
    user,
    loading,
    useOAuth,
    loginOAuth,
    registerOAuth,
    loginDev,
    loginWithGoogle,
    setUserFromGoogle,
    logout,
    refreshAccessToken,
    isAuthor,
    isPartner,
    isSponsor,
    isAdmin,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
};
