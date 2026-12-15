// REQ-1212: Toast-Benachrichtigungen
// Barrierefreiheit (WCAG 2.2.1, 4.1.3):
// - Die Live-Region ist immer im DOM, damit Screenreader neue Hinweise zuverlässig ansagen
// - Hinweise mit Aktion (z. B. „Rückgängig") schließen nicht von selbst
// - Andere Hinweise pausieren, solange Maus oder Tastaturfokus darauf liegen
// - Schließen über einen Knopf mit Namen statt Klick auf die ganze Fläche
import { create } from "zustand";
import { CircleAlert, CircleCheck, Info, X } from "lucide-react";
import { tr } from "../lib/i18nText";

type ToastType = "success" | "error" | "info";

/** Optionale Aktion im Hinweis, z. B. "Rückgängig" nach dem Löschen */
export interface ToastAction {
  label: string;
  run: () => void;
}

interface Toast {
  id: number;
  message: string;
  type: ToastType;
  action?: ToastAction;
}

interface ToastStore {
  toasts: Toast[];
  add: (message: string, type?: ToastType, duration?: number, action?: ToastAction) => void;
  remove: (id: number) => void;
  /** Ablaufzeit anhalten (Maus/Fokus auf dem Hinweis) */
  pause: (id: number) => void;
  /** Ablaufzeit fortsetzen */
  resume: (id: number) => void;
}

// Höchstens so viele Hinweise mit Aktion gleichzeitig (ältere werden ersetzt)
const MAX_ACTION_TOASTS = 3;

let nextId = 0;
// Laufende Zeitgeber je Hinweis (restliche Zeit für das Pausieren)
const timers = new Map<number, { handle?: ReturnType<typeof setTimeout>; remaining: number; started: number }>();

export const useToastStore = create<ToastStore>((set, get) => {
  const start = (id: number) => {
    const timer = timers.get(id);
    if (!timer || timer.handle) return;
    timer.started = Date.now();
    timer.handle = setTimeout(() => get().remove(id), timer.remaining);
  };
  return {
    toasts: [],
    add: (message, type = "success", duration = 3000, action) => {
      const id = ++nextId;
      set((s) => {
        let toasts = [...s.toasts, { id, message, type, action }];
        const withAction = toasts.filter((t) => t.action);
        if (withAction.length > MAX_ACTION_TOASTS) {
          const drop = new Set(withAction.slice(0, withAction.length - MAX_ACTION_TOASTS).map((t) => t.id));
          drop.forEach((d) => timers.delete(d));
          toasts = toasts.filter((t) => !drop.has(t.id));
        }
        return { toasts };
      });
      if (!action) {
        timers.set(id, { remaining: type === "error" ? Math.max(duration, 8000) : duration, started: 0 });
        start(id);
      }
    },
    remove: (id) => {
      const timer = timers.get(id);
      if (timer?.handle) clearTimeout(timer.handle);
      timers.delete(id);
      set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
    },
    pause: (id) => {
      const timer = timers.get(id);
      if (!timer?.handle) return;
      clearTimeout(timer.handle);
      timer.handle = undefined;
      timer.remaining = Math.max(1000, timer.remaining - (Date.now() - timer.started));
    },
    resume: (id) => start(id),
  };
});

export function ToastContainer() {
  const { toasts, remove, pause, resume } = useToastStore();
  return (
    // Immer vorhanden: Region mit Live-Bereich (auch ohne Hinweise)
    <div role="region" aria-label={tr("toast.region", "Benachrichtigungen")}
      className="fixed bottom-4 right-4 z-50 max-w-sm">
      <div aria-live="polite" aria-relevant="additions text" className="flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            data-toast
            onMouseEnter={() => pause(t.id)}
            onMouseLeave={() => resume(t.id)}
            onFocus={() => pause(t.id)}
            onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) resume(t.id); }}
            // Redesign: Toast als Karte mit Rand und farbigem Statussymbol (wie im Beispiel)
            className="card flex items-start gap-3 px-4 py-3 text-sm font-medium text-theme-text shadow-[var(--shadow-pop)]"
            role={t.type === "error" ? "alert" : undefined}
          >
            {t.type === "success" ? (
              <CircleCheck className="w-5 h-5 shrink-0 text-theme-success" aria-label={tr("toast.success", "Erfolg")} />
            ) : t.type === "error" ? (
              <CircleAlert className="w-5 h-5 shrink-0 text-theme-danger" aria-label={tr("toast.error", "Fehler")} />
            ) : (
              <Info className="w-5 h-5 shrink-0 text-theme-link" aria-label={tr("toast.info", "Hinweis")} />
            )}
            <span className="flex-1">{t.message}</span>
            {t.action && (
              <button type="button"
                onClick={() => { t.action!.run(); remove(t.id); }}
                className="shrink-0 text-theme-link font-semibold hover:underline">
                {t.action.label}
              </button>
            )}
            <button type="button" onClick={() => remove(t.id)}
              aria-label={tr("toast.close", "Hinweis schließen")}
              title={tr("toast.close", "Hinweis schließen")}
              className="shrink-0 -mr-1 p-0.5 rounded text-theme-text-muted hover:text-theme-text">
              <X className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
