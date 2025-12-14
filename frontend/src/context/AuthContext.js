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

  // Configure axios to always send the dev auth header
  useEffect(() => {
    const savedEmail = localStorage.getItem('mecenas_user_email');
    if (savedEmail) {
      setUser({ email: savedEmail });
      axios.defaults.headers.common['X-Dev-Email'] = savedEmail;
    }
    setLoading(false);
  }, []);

  const login = (email, role) => {
    localStorage.setItem('mecenas_user_email', email);
    localStorage.setItem('mecenas_user_role', role);
    setUser({ email, role });
    axios.defaults.headers.common['X-Dev-Email'] = email;
  };

  const logout = () => {
    localStorage.removeItem('mecenas_user_email');
    localStorage.removeItem('mecenas_user_role');
    setUser(null);
    delete axios.defaults.headers.common['X-Dev-Email'];
  };

  const value = {
    user,
    login,
    logout,
    loading,
    isAuthor: () => user && localStorage.getItem('mecenas_user_role') === 'AUTHOR',
    isPartner: () => user && localStorage.getItem('mecenas_user_role') === 'PARTNER',
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
