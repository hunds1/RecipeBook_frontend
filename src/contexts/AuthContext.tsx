import { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import { authApi, getToken, setToken, type AuthUser } from '../services/api';

interface AuthContextType {
  user: AuthUser | null;
  login: (username: string, password: string) => Promise<{ ok: boolean; message?: string }>;
  register: (username: string, password: string) => Promise<{ ok: boolean; message?: string }>;
  logout: () => Promise<void>;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);

  // При монтировании: если токен есть — проверяем через /auth/me
  useEffect(() => {
    if (!getToken()) return;
    authApi.me().then((res) => {
      if (res.success) {
        setUser(res.data.user);
      } else {
        setToken(null);
        setUser(null);
      }
    });
  }, []);

  const login = async (username: string, password: string) => {
    const res = await authApi.login(username, password);
    if (res.success) {
      setToken(res.data.token);
      setUser(res.data.user);
      return { ok: true };
    }
    return { ok: false, message: res.message };
  };

  const register = async (username: string, password: string) => {
    const res = await authApi.register(username, password);
    if (res.success) {
      setToken(res.data.token);
      setUser(res.data.user);
      return { ok: true };
    }
    return { ok: false, message: res.message };
  };

  const logout = async () => {
    await authApi.logout();
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        register,
        logout,
        isAuthenticated: !!user,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
