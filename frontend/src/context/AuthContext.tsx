import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { AuthAPI, User } from "../lib/api";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState>(null!);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("as_token");
    if (!token) { setLoading(false); return; }
    AuthAPI.me()
      .then(setUser)
      .catch(() => localStorage.removeItem("as_token"))
      .finally(() => setLoading(false));
  }, []);

  const persist = (data: { access_token: string; user: User }) => {
    localStorage.setItem("as_token", data.access_token);
    setUser(data.user);
  };

  const login = async (email: string, password: string) =>
    persist(await AuthAPI.login(email, password));

  const register = async (email: string, password: string, fullName: string) =>
    persist(await AuthAPI.register(email, password, fullName));

  const logout = () => {
    localStorage.removeItem("as_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
