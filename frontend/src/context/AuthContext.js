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
      const response = await axios.post(
        `${process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001'}/api/auth/register`,
        { email, password, role }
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

  const loginDev = (email, role) => {
    localStorage.setItem('mecenas_user_email', email);
    localStorage.setItem('mecenas_user_role', role);
    setUser({ email, role, roles: [role] });
    axios.defaults.headers.common['X-Dev-Email'] = email;
    delete axios.defaults.headers.common['Authorization'];
    setUseOAuth(false);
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
    if (useOAuth) {
      return user.roles && user.roles.includes('AUTHOR');
    }
    return user.role === 'AUTHOR';
  };

  const isPartner = () => {
    if (!user) return false;
    if (useOAuth) {
      return user.roles && user.roles.includes('PARTNER');
    }
    return user.role === 'PARTNER';
  };

  const isSponsor = () => {
    if (!user) return false;
    if (useOAuth) {
      return user.roles && user.roles.includes('SPONSOR');
    }
    return user.role === 'SPONSOR';
  };

  const isAdmin = () => {
    if (!user) return false;
    if (useOAuth) {
      return user.roles && user.roles.includes('ADMIN');
    }
    return user.role === 'ADMIN';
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
