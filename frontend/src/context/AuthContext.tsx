"use client";

import {
  ReactNode,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import { authApi } from "@/api/auth";
import { ApiError } from "@/api/client";
import type { User } from "@/types/domain";

type AuthContextValue = {
  user: User | null;
  loading: boolean;
  refreshUser: () => Promise<User | null>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const PUBLIC_ROUTES = ["/", "/login", "/signin", "/signup", "/jobs"];

function isPublicRoute(pathname: string) {
  return PUBLIC_ROUTES.some((route) =>
    route === "/" ? pathname === "/" : pathname === route || pathname.startsWith(`${route}/`),
  );
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const generation = useRef(0);
  const [unavailable, setUnavailable] = useState(false);
  const publicPage = isPublicRoute(pathname);
  const entry = ["/", "/login", "/signin", "/signup"].includes(pathname);

  const refreshUser = useCallback(async () => {
    const id = ++generation.current;
    setLoading(true);
    setUnavailable(false);
    try {
      const current = await authApi.me();
      if (generation.current === id) setUser(current);
      return current;
    } catch (error) {
      if (generation.current === id) {
        setUser(null);
        setUnavailable(!(error instanceof ApiError && error.status === 401));
      }
      return null;
    } finally {
      if (generation.current === id) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
    const restore = (event: PageTransitionEvent) => {
      if (event.persisted) void refreshUser();
    };
    const expire = () => setUser(null);
    window.addEventListener("pageshow", restore);
    window.addEventListener("hirelens:expired", expire);
    return () => {
      window.removeEventListener("pageshow", restore);
      window.removeEventListener("hirelens:expired", expire);
    };
  }, [refreshUser]);

  useEffect(() => {
    if (loading || unavailable) return;
    if (user && entry) router.replace("/dashboard");
    if (!user && !publicPage) router.replace("/login?next=" + encodeURIComponent(pathname));
  }, [user, entry, publicPage, pathname, loading, unavailable, router]);

  const signOut = useCallback(async () => {
    try {
      await authApi.logout();
    } catch (error) {
      // The local auth state must still be cleared if the server session is already gone.
      console.warn("Sign out request failed; clearing local auth state.", error);
    } finally {
      generation.current++;
      setLoading(false);
      setUser(null);
      router.replace("/login");
      router.refresh();
    }
  }, [router]);

  if (!publicPage && unavailable)
    return (
      <div role="alert">
        Unable to check your session. <button onClick={() => void refreshUser()}>Retry</button>
      </div>
    );
  if (entry && (loading || user))
    return (
      <div role="status" style={{ padding: 32 }}>
        Opening HireLens...
      </div>
    );
  return (
    <AuthContext.Provider value={{ user, loading, refreshUser, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
