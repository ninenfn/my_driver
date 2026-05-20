import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';



// ===== Geocoding =====
export const geoAPI = {
  suggest: (address: string) =>
    apiClient.get('/api/geocode/suggest', { params: { address } }),
  search: (address: string) =>
    apiClient.get('/api/geocode/search', { params: { address } }),
  route: (lat1: number, lon1: number, lat2: number, lon2: number) =>
    apiClient.get('/api/geocode/route', { params: { lat1, lon1, lat2, lon2 } }),
};

const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Перехватчик запроса — добавляем токен
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Перехватчик ответа — обновление токена при 401
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            return apiClient(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const { data } = await axios.post(`${API_URL}/api/auth/refresh`, {
            refresh_token: refreshToken,
          });
          localStorage.setItem('access_token', data.access_token);
          localStorage.setItem('refresh_token', data.refresh_token);
          apiClient.defaults.headers.Authorization = `Bearer ${data.access_token}`;
          originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
          processQueue(null, data.access_token);
          return apiClient(originalRequest);
        } catch (refreshError) {
          processQueue(refreshError, null);
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
          return Promise.reject(refreshError);
        } finally {
          isRefreshing = false;
        }
      } else {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
      }
    }

    return Promise.reject(error);
  }
);

// ===== Auth API =====
export const authAPI = {
  register: (email: string, password: string, role: string) =>
    apiClient.post('/api/auth/register', { email, password, role }),
  login: (email: string, password: string) =>
    apiClient.post('/api/auth/login', { email, password }),
  refresh: (refreshToken: string) =>
    apiClient.post('/api/auth/refresh', { refresh_token: refreshToken }),
  me: () => apiClient.get('/api/auth/me'),
  changePassword: (old_password: string, new_password: string) =>
    apiClient.patch('/api/auth/change-password', { old_password, new_password }),
};

// ===== Profile API =====
export const profileAPI = {
  // Клиент
  getClientProfile: () => apiClient.get('/api/profile/client'),
  createClientProfile: (data: unknown) => apiClient.post('/api/profile/client', data),
  updateClientProfile: (data: unknown) => apiClient.patch('/api/profile/client', data),
  // Водитель
  getDriverByUserId: (userId: string) => apiClient.get(`/api/drivers/by-user/${userId}`),
  getDriverProfile: () => apiClient.get('/api/profile/driver'),
  createDriverProfile: (data: unknown) => apiClient.post('/api/profile/driver', data),
  updateDriverProfile: (data: unknown) => apiClient.patch('/api/profile/driver', data),
  updateLocation: (latitude: number, longitude: number) =>
    apiClient.patch('/api/profile/driver/location', { latitude, longitude }),
  updateAvailability: (is_available: boolean) =>
    apiClient.patch('/api/profile/driver/availability', { is_available }),
  // Документы
  uploadDocument: (formData: FormData) =>
    apiClient.post('/api/profile/driver/documents', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  getDocuments: () => apiClient.get('/api/profile/driver/documents'),
  deleteDocument: (id: string) => apiClient.delete(`/api/profile/driver/documents/${id}`),
};

// ===== Drivers API =====
export const driversAPI = {
  getDrivers: (params?: Record<string, string | number | boolean>) =>
    apiClient.get('/api/drivers', { params }),
  getNearbyDrivers: (lat: number, lng: number, radius?: number) =>
    apiClient.get('/api/drivers/nearby', { params: { latitude: lat, longitude: lng, radius_km: radius } }),
  getTopRated: (limit?: number) =>
    apiClient.get('/api/drivers/top-rated', { params: { limit } }),
  getDriver: (id: string) => apiClient.get(`/api/drivers/${id}`),
  getDriverReviews: (id: string, page?: number) =>
    apiClient.get(`/api/drivers/${id}/reviews`, { params: { page } }),
	getDriverByUserId: (userId: string) => apiClient.get(`/api/drivers/by-user/${userId}`),
};

// ===== Orders API =====
export const ordersAPI = {
  createOrder: (data: unknown) => apiClient.post('/api/orders', data),
  getOrders: (params?: Record<string, string | number>) => apiClient.get('/api/orders', { params }),
  getOrder: (id: string) => apiClient.get(`/api/orders/${id}`),
  getAvailable: () => apiClient.get('/api/orders/available'),
  updateStatus: (id: string, status: string, reason?: string) => apiClient.patch(`/api/orders/${id}/status`, { status, cancellation_reason: reason }),
  assignDriver: (orderId: string, driverId: string) => apiClient.post(`/api/orders/${orderId}/assign/${driverId}`),
  accept: (id: string) => apiClient.post(`/api/orders/${id}/accept`),
  respond: (id: string) => apiClient.post(`/api/orders/${id}/respond`),       
  hire: (id: string) => apiClient.post(`/api/orders/${id}/hire`),          
  rejectDriver: (id: string) => apiClient.post(`/api/orders/${id}/reject-driver`), 
  reject: (id: string) => apiClient.post(`/api/orders/${id}/reject`),
  cancel: (id: string, reason?: string) => apiClient.post(`/api/orders/${id}/cancel`, null, { params: { reason } }),
  start: (id: string) => apiClient.post(`/api/orders/${id}/start`),
  complete: (id: string) => apiClient.post(`/api/orders/${id}/complete`),
  calculateRoute: (id: string) => apiClient.post(`/api/orders/${id}/route/calculate`),
  getRoute: (id: string) => apiClient.get(`/api/orders/${id}/route`),
  updateOrder: (id: string, data: unknown) => apiClient.patch(`/api/orders/${id}`, data),
  getResponses: (orderId: string) => apiClient.get(`/api/orders/${orderId}/responses`),
choose: (orderId: string, driverId: string) => apiClient.post(`/api/orders/${orderId}/choose/${driverId}`),
hasResponded: (orderId: string) => apiClient.get(`/api/orders/${orderId}/has-responded`),

};

// ===== Messages API =====
export const messagesAPI = {
  getMessages: (orderId: string, page?: number, driverId?: string) =>
    apiClient.get(`/api/orders/${orderId}/messages`, { params: { page, driver_id: driverId } }),
  sendMessage: (orderId: string, text: string) =>
    apiClient.post(`/api/orders/${orderId}/messages`, { text }),
  markRead: (orderId: string, messageId: string) =>
    apiClient.patch(`/api/orders/${orderId}/messages/${messageId}/read`),
};

// ===== Reviews API =====
export const reviewsAPI = {
  createReview: (orderId: string, rating: number, comment?: string) =>
    apiClient.post('/api/reviews', { order_id: orderId, rating, comment }),
  getAboutMe: (page?: number) => apiClient.get('/api/reviews/about-me', { params: { page } }),
  getWrittenByMe: (page?: number) => apiClient.get('/api/reviews/written-by-me', { params: { page } }),
  getByOrder: (orderId: string) => apiClient.get(`/api/reviews/order/${orderId}`),
  getStats: (userId: string) => apiClient.get(`/api/reviews/stats/${userId}`),
};

// ===== Notifications API =====
export const notificationsAPI = {
  getNotifications: (unreadOnly?: boolean, page?: number) =>
    apiClient.get('/api/notifications', { params: { unread_only: unreadOnly, page } }),
  getUnreadCount: () => apiClient.get('/api/notifications/unread-count'),
  markRead: (id: string) => apiClient.patch(`/api/notifications/${id}/read`),
  markAllRead: () => apiClient.patch('/api/notifications/read-all'),
  delete: (id: string) => apiClient.delete(`/api/notifications/${id}`),
};

// ===== Payments API =====
export const paymentsAPI = {
  createPayment: (orderId: string, method?: string) =>
    apiClient.post(`/api/payments/order/${orderId}`, { payment_method: method || 'card' }),
  pay: (paymentId: string) => apiClient.post(`/api/payments/${paymentId}/pay`),
  getPayment: (id: string) => apiClient.get(`/api/payments/${id}`),
  getMyPayments: (page?: number) => apiClient.get('/api/payments', { params: { page } }),
};

// ===== Admin API =====
export const adminAPI = {
  getPendingDrivers: () => apiClient.get('/api/admin/drivers/pending'),
  getDriverDocuments: (driverId: string) =>
    apiClient.get(`/api/admin/drivers/${driverId}/documents`),
  verifyDriver: (driverId: string) =>
    apiClient.patch(`/api/admin/drivers/${driverId}/verify`),
  rejectDriver: (driverId: string, comment: string) =>
    apiClient.patch(`/api/admin/drivers/${driverId}/reject`, null, { params: { comment } }),
  getUsers: (params?: Record<string, string | number>) =>
    apiClient.get('/api/admin/users', { params }),
  blockUser: (userId: string) => apiClient.patch(`/api/admin/users/${userId}/block`),
  unblockUser: (userId: string) => apiClient.patch(`/api/admin/users/${userId}/unblock`),
  getStatistics: () => apiClient.get('/api/admin/statistics'),
  getOrders: (params?: Record<string, string | number>) =>
    apiClient.get('/api/admin/orders', { params }),
  getLogs: (level?: string, lines?: number) =>
    apiClient.get('/api/admin/logs', { params: { level, lines } }),
};

export default apiClient;