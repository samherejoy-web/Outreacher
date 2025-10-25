import React, { createContext, useState, useContext, useEffect } from 'react';
import api from '../utils/api';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is logged in
    const token = localStorage.getItem('token');
    const savedUser = localStorage.getItem('user');
    
    if (token && savedUser) {
      setUser(JSON.parse(savedUser));
    }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    try {
      const response = await api.post('/auth/login', { email, password });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(userData));
      setUser(userData);
      
      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || 'Login failed',
      };
    }
  };

  // DEPRECATED: Legacy register function - Use OTP-based registration in Register.js page
  // const register = async (email, password) => {
  //   try {
  //     const response = await api.post('/auth/register', { email, password });
  //     const { access_token, user: userData } = response.data;
  //     
  //     localStorage.setItem('token', access_token);
  //     localStorage.setItem('user', JSON.stringify(userData));
  //     setUser(userData);
  //     
  //     return { success: true };
  //   } catch (error) {
  //     return {
  //       success: false,
  //       error: error.response?.data?.detail || 'Registration failed',
  //     };
  //   }
  // };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
  };

  const refreshUser = async () => {
    try {
      const response = await api.get('/auth/me');
      setUser(response.data);
      localStorage.setItem('user', JSON.stringify(response.data));
    } catch (error) {
      console.error('Failed to refresh user:', error);
    }
  };

  // Helper function for OTP-based registration to set token
  const setToken = (token) => {
    localStorage.setItem('token', token);
  };

  const value = {
    user,
    loading,
    login,
    // register, // DEPRECATED: Use OTP-based registration in Register.js
    logout,
    setUser,
    setToken,
    refreshUser,
    isAuthenticated: !!user,
    isAdmin: user?.role === 'admin',
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};