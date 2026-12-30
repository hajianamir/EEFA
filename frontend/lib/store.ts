import { create } from "zustand";
import { TECHNOLOGIES, type CarrierKey } from "./techMeta";

interface EefaState {
  technology: string;
  carrier: CarrierKey;
  role: string;
  projectId: string;
  projectName: string;
  dark: boolean;
  setTechnology: (k: string) => void;
  setCarrier: (c: CarrierKey) => void;
  setRole: (r: string) => void;
  setProject: (id: string, name: string) => void;
  toggleDark: () => void;
}
export const useStore = create<EefaState>((set, get) => ({
  technology: "solar_pv",
  carrier: "electricity",
  role: "analyst",
  projectId: "",
  projectName: "Riverside Solar Park",
  dark: false,
  setTechnology: (k) => set({ technology: k, carrier: TECHNOLOGIES[k]?.primary_carrier || get().carrier }),
  setCarrier: (c) => set({ carrier: c }),
  setRole: (r) => set({ role: r }),
  setProject: (id, name) => set({ projectId: id, projectName: name }),
  toggleDark: () => set(s => ({ dark: !s.dark })),
}));
