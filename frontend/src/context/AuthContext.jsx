import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import { useTheme } from "./ThemeContext";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { setTheme } = useTheme();
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem("proofly_user");
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);

  const persistAuth = useCallback(
    (token, userData) => {
      localStorage.setItem("proofly_token", token);
      localStorage.setItem("proofly_user", JSON.stringify(userData));
      setUser(userData);
      if (userData?.theme) {
        setTheme(userData.theme);
      }
    },
    [setTheme]
  );

  useEffect(() => {
    const token = localStorage.getItem("proofly_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get("/api/auth/me")
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("proofly_user", JSON.stringify(res.data));
        if (res.data?.theme) {
          setTheme(res.data.theme);
        }
      })
      .catch(() => {
        localStorage.removeItem("proofly_token");
        localStorage.removeItem("proofly_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, [setTheme]);

  const login = async (email, password) => {
    const res = await api.post("/api/auth/login", { email, password });
    persistAuth(res.data.access_token, res.data.user);
    return res.data.user;
  };

  const register = async (fullName, email, password, organization = "") => {
    const res = await api.post("/api/auth/register", {
      full_name: fullName,
      email,
      password,
      organization,
    });
    persistAuth(res.data.access_token, res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await api.post("/api/auth/logout");
    } catch {
      // Ignore logout network issues
    }
    localStorage.removeItem("proofly_token");
    localStorage.removeItem("proofly_user");
    setUser(null);
  };

  const refreshUser = (nextUser) => {
    setUser(nextUser);
    localStorage.setItem("proofly_user", JSON.stringify(nextUser));
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
