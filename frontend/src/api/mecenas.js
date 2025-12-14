import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const worksAPI = {
  getById: (id) => api.get(`/works/${id}`),
  create: (data) => api.post('/works', data),
};

export const campaignsAPI = {
  list: (status) => api.get('/campaigns', { params: { status } }),
  getById: (id) => api.get(`/campaigns/${id}`),
  create: (data) => api.post('/campaigns', data),
  createCheckout: (id, amountBrl) => api.post(`/campaigns/${id}/pledges/checkout`, { amountBrl }),
};

export const offersAPI = {
  create: (data) => api.post('/offers', data),
  accept: (id) => api.post(`/offers/${id}/accept`),
  reject: (id) => api.post(`/offers/${id}/reject`),
};

export const subscriptionsAPI = {
  createCheckout: (plan) => api.post('/subscriptions/checkout', { plan }),
};

export const demosAPI = {
  presign: (key, contentType) => api.post('/demos/presign', { key, contentType }),
};

export default api;
