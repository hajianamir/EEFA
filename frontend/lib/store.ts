import { create } from "zustand";
import { TECHNOLOGIES, type CarrierKey } from "./techMeta";

export interface AuthUser {
  username: string;
  role: string;
}

const TOKEN_KEY = "eefa.access_token";

function readToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

interface EefaState {
  technology: string;
  carrier: CarrierKey;
  /** Current signed-in user from the verified JWT (Phase B/C, D19/D27).
      Null when signed out. Role authority comes from the token only. */
  user: AuthUser | null;
  token: string | null;
  dark: boolean;
  projectId: string;
  projectName: string;
  setTechnology: (k: string) => void;
  setCarrier: (c: CarrierKey) => void;
  setAuth: (token: string, user: AuthUser) => void;
  clearAuth: () => void;
  setProject: (id: string, name: string) => void;
  toggleDark: () => void;
}

export const useStore = create<EefaState>((set, get) => ({
  technology: "solar_pv",
  carrier: "electricity",
  user: null,
  token: readToken(),
  dark: false,
  projectId: "",
  projectName: "Riverside Solar Park",
  setTechnology: (k) => set({ technology: k, carrier: TECHNOLOGIES[k]?.primary_carrier || get().carrier }),
  setCarrier: (c) => set({ carrier: c }),
  setAuth: (token, user) => {
    try {
      window.localStorage.setItem(TOKEN_KEY, token);
    } catch {
      /* private mode: keep in-memory only */
    }
    set({ token, user });
  },
  clearAuth: () => {
    try {
      window.localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* ignore */
    }
    set({ token: null, user: null });
  },
  setProject: (id, name) => set({ projectId: id, projectName: name }),
  toggleDark: () => set((s) => ({ dark: !s.dark })),
}));
