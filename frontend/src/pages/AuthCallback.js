import React, { useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../api/mecenas';

/**
 * AuthCallback Component
 * Handles the Google OAuth callback with session_id in URL fragment
 * 
 * REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
 */
const AuthCallback = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUserFromGoogle } = useAuth();
  const hasProcessed = useRef(false);

  useEffect(() => {
    // Prevent double processing (React StrictMode)
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processSession = async () => {
      try {
        // Extract session_id from URL hash
        const hash = location.hash;
        const sessionIdMatch = hash.match(/session_id=([^&]+)/);
        
        if (!sessionIdMatch) {
          console.error('No session_id found in URL');
          navigate('/', { replace: true });
          return;
        }

        const sessionId = sessionIdMatch[1];
        console.log('Processing Google OAuth session...');

        // Call backend to validate session and get user data
        const response = await api.post(`/auth/google/session?session_id=${sessionId}`);
        
        if (response.data) {
          const { access_token, refresh_token, session_token, user } = response.data;
          
          // Store tokens
          localStorage.setItem('mecenas_access_token', access_token);
          localStorage.setItem('mecenas_refresh_token', refresh_token);
          localStorage.setItem('mecenas_google_session', session_token);
          
          // Update auth context
          if (setUserFromGoogle) {
            setUserFromGoogle(user);
          }
          
          console.log('Google OAuth successful:', user.email);
          
          // Redirect to home/dashboard
          navigate('/', { replace: true, state: { user } });
        }
      } catch (error) {
        console.error('Error processing Google OAuth:', error);
        navigate('/', { replace: true });
      }
    };

    processSession();
  }, [location, navigate, setUserFromGoogle]);

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center">
        <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-purple-600 mx-auto mb-4"></div>
        <p className="text-gray-600">Processando login com Google...</p>
      </div>
    </div>
  );
};

export default AuthCallback;
