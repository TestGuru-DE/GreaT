// Einsteiger-Tour: Fortschritt (vom Server), Lernpfad-Bereich und Lernpunkt-Meldungen.
// complete(id) ist ueberall gefahrlos aufrufbar: vor dem Laden oder fuer erledigte Lektionen passiert nichts.
import { create } from "zustand";
import { tourApi, type TourState } from "../api/authApi";
import { LESSONS, lessonsFor, pointsOf, type LessonId } from "../tour/lessons";
import { useAuthStore } from "./authStore";
import { useToastStore } from "../components/Toast";
import i18n from "i18next";

interface TourStore {
  loaded: boolean;
  seen: boolean;
  dismissed: boolean;
  completed: string[];
  panelOpen: boolean;
  /** Willkommen fuer diese Sitzung geschlossen ("Spaeter") */
  welcomeClosed: boolean;
  /** Zuletzt geoeffnetes Projekt (Ziel fuer "Zeig mir wo") */
  lastProjectId: number | null;

  load: () => Promise<void>;
  complete: (id: LessonId) => void;
  markSeen: (dismissed?: boolean) => Promise<void>;
  reset: () => Promise<void>;
  openPanel: () => void;
  closePanel: () => void;
  closeWelcome: () => void;
  setLastProject: (id: number) => void;
}

// "Später" im Willkommensdialog gilt fuer die laufende Browser-Sitzung (auch nach Neuladen)
const laterKey = () => `great_tour_later_${useAuthStore.getState().user?.user_id ?? ""}`;
function laterInSession(): boolean {
  try { return sessionStorage.getItem(laterKey()) === "1"; } catch { return false; }
}

function apply(state: TourState) {
  return { loaded: true, seen: state.seen, dismissed: state.dismissed, completed: state.completed };
}

export const useTourStore = create<TourStore>((set, get) => ({
  loaded: false,
  seen: true,
  dismissed: false,
  completed: [],
  panelOpen: false,
  welcomeClosed: false,
  lastProjectId: null,

  load: async () => {
    try {
      set({ ...apply(await tourApi.get()), welcomeClosed: laterInSession() });
    } catch {
      set({ loaded: false });
    }
  },

  complete: (id) => {
    const { loaded, completed } = get();
    if (!loaded || completed.includes(id)) return;
    const lesson = LESSONS.find((l) => l.id === id);
    if (!lesson) return;
    const next = [...completed, id];
    set({ completed: next });
    const { done, total } = pointsOf(lessonsFor(useAuthStore.getState().user?.role), next);
    useToastStore.getState().add(
      i18n.t(lesson.points === 1 ? "tour.earnedOne" : "tour.earned",
        { points: lesson.points, title: i18n.t(`tour.lessons.${id}.title`), done, total }),
      "success",
    );
    tourApi.complete(id).catch(() => set({ completed: get().completed.filter((c) => c !== id) }));
  },

  markSeen: async (dismissed) => {
    set({ seen: true, ...(dismissed !== undefined ? { dismissed } : {}) });
    try {
      set(apply(await tourApi.update({ seen: true, ...(dismissed !== undefined ? { dismissed } : {}) })));
    } catch {
      // Ohne Server bleibt es fuer diese Sitzung gesehen
    }
  },

  reset: async () => {
    set(apply(await tourApi.reset()));
    try { sessionStorage.removeItem(laterKey()); } catch { /* ohne sessionStorage */ }
    set({ welcomeClosed: false });
  },

  openPanel: () => set({ panelOpen: true }),
  closePanel: () => set({ panelOpen: false }),
  closeWelcome: () => {
    try { sessionStorage.setItem(laterKey(), "1"); } catch { /* ohne sessionStorage */ }
    set({ welcomeClosed: true });
  },
  setLastProject: (id) => set({ lastProjectId: id }),
}));
