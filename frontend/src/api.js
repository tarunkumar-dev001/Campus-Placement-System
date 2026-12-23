import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || (
    import.meta.env.DEV ? 'http://localhost:8000/api/' : ''
);
if (!API_URL) {
    throw new Error('Set VITE_API_URL to the deployed API base URL before building for production.');
}
const BACKEND_URL = API_URL.replace(/\/api\/?$/, '').replace(/\/$/, '');

const api = axios.create({
    baseURL: API_URL,
});

api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

let refreshRequest;

api.interceptors.response.use(
    (response) => response,
    async (error) => {
        const request = error.config;
        const isAuthRequest = request?.url?.includes('auth/login/')
            || request?.url?.includes('auth/refresh/');
        const refreshToken = localStorage.getItem('refresh_token');
        if (error.response?.status !== 401 || !request || request._retry || isAuthRequest || !refreshToken) {
            return Promise.reject(error);
        }

        request._retry = true;
        try {
            if (!refreshRequest) {
                refreshRequest = api.post('auth/refresh/', { refresh: refreshToken })
                    .then((response) => {
                        localStorage.setItem('access_token', response.data.access);
                        return response.data.access;
                    })
                    .finally(() => {
                        refreshRequest = null;
                    });
            }
            const accessToken = await refreshRequest;
            request.headers = request.headers || {};
            request.headers.Authorization = `Bearer ${accessToken}`;
            return api(request);
        } catch (refreshError) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('refresh_token');
            return Promise.reject(refreshError);
        }
    },
);

export { BACKEND_URL };
export const getResults = (data) => (Array.isArray(data) ? data : data?.results || []);
export const getPageCount = (data) => (Array.isArray(data) ? 1 : data?.num_pages || 1);
export default api;
