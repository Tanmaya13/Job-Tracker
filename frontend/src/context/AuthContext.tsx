import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ensureCsrf, setUnauthorizedHandler } from "../api";
import { logout } from "../auth";
import type { Me } from "../types";

export type AuthValue = {
  me: Me | null;
  loading: boolean;
  justSignedOut: boolean; // true after the user pressed Sign out, so sign-in is not given a ?next=
  refreshMe: () => Promise<void>;
  signOut: () => Promise<void>;
};

// Exported so tests can supply a fixed value without the provider's network calls.
export const AuthContext = createContext<AuthValue | null>(null);

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [justSignedOut, setJustSignedOut] = useState(false);

  // A 401 from the API means we are signed out. RequireAuth then sends the user to sign-in.
  const refreshMe = useCallback(async () => {
    try {
      setMe(await api.get<Me>("me"));
      setJustSignedOut(false);
    } catch {
      setMe(null);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => setMe(null));
    async function start() {
      try {
        await ensureCsrf();
      } catch {
        // If this fails, "me" below fails too and we show the sign-in page.
      }
      await refreshMe();
      setLoading(false);
    }
    start();
  }, [refreshMe]);

  async function signOut() {
    try {
      await logout();
    } finally {
      // Even if logout fails, clear the user. RequireAuth then sends them to /sign-in.
      setJustSignedOut(true);
      setMe(null);
    }
  }

  return <AuthContext.Provider value={{ me, loading, justSignedOut, refreshMe, signOut }}>{children}</AuthContext.Provider>;
}
