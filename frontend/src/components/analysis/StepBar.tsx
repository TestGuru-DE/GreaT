// Schritt-Leiste der Laufseite: nummerierte Schritte mit Haken, wenn erledigt, und optionale Reiter daneben
// (z. B. KI-Dialog). Pfeiltasten wechseln zwischen den Eintraegen (Tablist-Muster).
import type { KeyboardEvent, ReactNode } from "react";
import { Check } from "lucide-react";

export interface StepItem<K extends string> {
  key: K;
  label: string;
  /** Nummerierter Schritt (sonst Reiter ohne Nummer). */
  number?: number;
  done?: boolean;
  icon?: ReactNode;
  badge?: string | number;
  disabled?: boolean;
}

interface Props<K extends string> {
  items: StepItem<K>[];
  active: K;
  onSelect: (key: K) => void;
  label: string;
}

export default function StepBar<K extends string>({ items, active, onSelect, label }: Props<K>) {
  const enabled = items.filter((i) => !i.disabled);
  const onKey = (e: KeyboardEvent) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const i = enabled.findIndex((x) => x.key === active);
    const next = enabled[(i + (e.key === "ArrowRight" ? 1 : enabled.length - 1)) % enabled.length];
    if (next) { e.preventDefault(); onSelect(next.key); }
  };
  return (
    <nav aria-label={label} className="mb-4 sticky top-0 z-20 -mx-1 px-1 py-2 bg-theme-bg">
      <div role="tablist" aria-label={label} onKeyDown={onKey}
        className="flex items-center gap-1 p-1 rounded-2xl bg-theme-surface-2 overflow-x-auto">
        {items.map((it, idx) => {
          const isActive = it.key === active;
          const sep = idx > 0 && it.number != null && items[idx - 1].number != null;
          return (
            <div key={it.key} className={`flex items-center ${it.number == null && idx > 0 && items[idx - 1].number != null ? "ml-auto pl-2" : ""}`}>
              {sep && <span className="w-4 h-px bg-theme-border-strong mx-0.5 hidden sm:block" aria-hidden="true" />}
              <button type="button" role="tab" aria-selected={isActive} tabIndex={isActive ? 0 : -1} disabled={it.disabled}
                data-testid={`step-${it.key}`} onClick={() => onSelect(it.key)}
                className={`flex items-center gap-2 whitespace-nowrap rounded-xl px-3 py-1.5 text-sm font-medium transition-colors
                  disabled:opacity-40 disabled:cursor-not-allowed
                  ${isActive ? "bg-theme-surface text-theme-text shadow-sm" : "text-theme-text-secondary hover:text-theme-text"}`}>
                {it.number != null ? (
                  <span className={`flex items-center justify-center w-5 h-5 rounded-full text-xs font-semibold
                    ${it.done ? "bg-theme-success-fill text-white" : isActive ? "bg-theme-accent text-theme-accent-text" : "bg-theme-surface text-theme-text-secondary border border-theme-border"}`}>
                    {it.done ? <Check className="w-3 h-3" aria-hidden="true" /> : it.number}
                  </span>
                ) : it.icon}
                <span>{it.label}</span>
                {it.badge != null && <span className="badge text-xs">{it.badge}</span>}
                {it.done && <span className="sr-only">✓</span>}
              </button>
            </div>
          );
        })}
      </div>
    </nav>
  );
}
