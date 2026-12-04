import axios from 'axios';

export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';
const API_BASE_URL = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to add auth header
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('mecenas_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const worksAPI = {
  getById: (id) => api.get(`/works/${id}`),
  create: (data) => api.post('/works', data),
  setPreferences: (workId, preferences) => api.post(`/works/${workId}/preferences`, preferences),
};

export const campaignsAPI = {
  // filtros opcionais: { q, categoria, sort } (sort: popular | ending_soon | almost_funded | newest | relevance)
  list: (status, filters = {}) => api.get('/campaigns', { params: { status, ...filters } }),
  getById: (id) => api.get(`/campaigns/${id}`),
  create: (data) => api.post('/campaigns', data),
  createCheckout: (id, amountBrl) => api.post(`/campaigns/${id}/pledges/checkout`, { amountBrl }),
  createPix: (id, amountBrl) => api.post(`/campaigns/${id}/pledges/pix`, { amountBrl }),
};

export const pledgesAPI = {
  getStatus: (id) => api.get(`/pledges/${id}`),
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
  list: (workId) => api.get(`/works/${workId}/demos`),
  upload: (workId, formData, isPublic, onProgress) => api.post(
    `/demos/upload?work_id=${workId}&is_public=${isPublic}`,
    formData,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress
    }
  ),
  grantAccess: (demoId, userEmail, expiresInDays) => 
    api.post(`/demos/${demoId}/grant-access?user_email=${userEmail}${expiresInDays ? `&expires_in_days=${expiresInDays}` : ''}`),
};

// Chat API
export const chatAPI = {
  sendMessage: (toUserEmail, message, workId = null) => 
    api.post('/chat/send', { to_user_email: toUserEmail, message, work_id: workId }),
  getConversations: () => api.get('/chat/conversations'),
  getMessages: (otherUserId) => api.get(`/chat/messages/${otherUserId}`),
};

// Notifications API
export const notificationsAPI = {
  list: (limit = 50) => api.get('/notifications', { params: { limit } }),
  markAsRead: (notificationId) => api.post(`/notifications/${notificationId}/read`),
  getUnreadCount: () => api.get('/notifications/unread/count'),
};

// Lives API
export const livesAPI = {
  create: (data) => api.post('/lives/create', null, { params: data }),
  list: (upcomingOnly = true) => api.get('/lives', { params: { upcoming_only: upcomingOnly } }),
  register: (liveId) => api.post(`/lives/${liveId}/register`),
};

// Matching API
export const matchingAPI = {
  getSuggestions: () => api.get('/matching/suggestions'),
  setPartnerInterests: (interests) => api.post('/partners/interests', interests),
};

// KYC API
export const kycAPI = {
  submit: (data) => api.post('/kyc/submit', data),
  getStatus: () => api.get('/kyc/status'),
};

// Users API
export const usersAPI = {
  getReputation: (userId) => api.get(`/users/${userId}/reputation`),
  promote: (email, role) => api.post(`/users/promote?email=${email}&role=${role}`),
  upgradeRole: (targetRole) => api.post(`/users/upgrade-role?target_role=${targetRole}`),
};

// Categories API
export const categoriesAPI = {
  list: () => api.get('/categories'),
  getSubcategories: (categoryType) => api.get(`/categories/${categoryType}/subcategories`),
};

// Sponsors API
export const sponsorsAPI = {
  setPreferences: (preferences) => api.post('/sponsors/preferences', preferences),
  getDashboard: () => api.get('/sponsors/dashboard'),
};

// Plans API
export const plansAPI = {
  getInfo: () => api.get('/plans/info'),
  getMyPlan: () => api.get('/plans/my-plan'),
  createUpgradeCheckout: (planPeriod) => api.post(`/plans/upgrade/checkout?plan_period=${planPeriod}`),
};

// Email Notifications API
export const emailAPI = {
  getPreferences: () => api.get('/notifications/email/preferences'),
  setPreferences: (preferences) => api.post('/notifications/email/preferences', preferences),
  sendTest: () => api.post('/notifications/email/test'),
};

// Featured Projects API
export const featuredAPI = {
  list: () => api.get('/featured'),
  feature: (workId, reason = '', order = 0) => api.post(`/featured?work_id=${workId}&reason=${encodeURIComponent(reason)}&order=${order}`),
  unfeature: (featuredId) => api.delete(`/featured/${featuredId}`),
};

// Comments API
export const commentsAPI = {
  list: (workId, limit = 50) => api.get(`/works/${workId}/comments`, { params: { limit } }),
  create: (workId, content) => api.post(`/works/${workId}/comments?content=${encodeURIComponent(content)}`),
  remove: (commentId) => api.delete(`/comments/${commentId}`),
  like: (commentId) => api.post(`/comments/${commentId}/like`),
};

// Author Reports API
export const reportsAPI = {
  getAuthorReports: () => api.get('/author/reports'),
};

// Galleries API
export const galleriesAPI = {
  list: (params = {}) => api.get('/galleries', { params }),
  get: (id) => api.get(`/galleries/${id}`),
  create: (data) => api.post('/galleries', null, { params: data }),
  createExhibition: (galleryId, data) => api.post(`/galleries/${galleryId}/exhibition`, null, { params: data }),
  states: () => api.get('/galleries/states/list'),
};

// Campaign Sub-Goals API
export const subgoalsAPI = {
  list: (campaignId) => api.get(`/campaigns/${campaignId}/goals`),
  create: (campaignId, data) => api.post(`/campaigns/${campaignId}/goals`, null, { params: data }),
  update: (campaignId, goalId, data) => api.put(`/campaigns/${campaignId}/goals/${goalId}`, null, { params: data }),
  remove: (campaignId, goalId) => api.delete(`/campaigns/${campaignId}/goals/${goalId}`),
};

export default api;
