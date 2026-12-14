import { create } from "zustand";

type ThemeState = { dark: boolean; toggle: () => void };
export const useTheme = create<ThemeState>((set, get) => ({
  dark: typeof document !== "undefined" && document.documentElement.classList.contains("dark"),
  toggle: () => {
    const dark = !get().dark;
    document.documentElement.classList.toggle("dark", dark);
    try { localStorage.setItem("theme", dark ? "dark" : "light"); } catch { /* ignore */ }
    set({ dark });
  },
}));

type MapState = { metric: number; year: number; mode: "2d" | "3d"; markers: boolean; set: (p: Partial<Omit<MapState, "set">>) => void };
export const useMapState = create<MapState>((set) => ({ metric: 0, year: 2025, mode: "2d", markers: true, set: (p) => set(p) }));
