import React, { useState, useEffect } from 'react';
import api from '../api';
import AuthContext from './AuthContextValue';

const AuthContextProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        let mounted = true;
        const checkAuth = async () => {
            const token = localStorage.getItem('access_token');
            if (!token) {
                if (mounted) setLoading(false);
                return;
            }
            try {
                const response = await api.get('auth/profile/');
                if (mounted) setUser(response.data);
            } catch {
                localStorage.removeItem('access_token');
                localStorage.removeItem('refresh_token');
            } finally {
                if (mounted) setLoading(false);
            }
        };
        checkAuth();
        return () => {
            mounted = false;
        };
    }, []);

    const login = async (username, password) => {
        const response = await api.post('auth/login/', { username, password });
        localStorage.setItem('access_token', response.data.access);
        localStorage.setItem('refresh_token', response.data.refresh);
        try {
            const profileResponse = await api.get('auth/profile/');
            setUser(profileResponse.data);
            return profileResponse.data;
        } catch (error) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('refresh_token');
            throw error;
        }
    };

    const logout = () => {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, login, logout, loading }}>
            {children}
        </AuthContext.Provider>
    );
};

export const AuthProvider = AuthContextProvider;
