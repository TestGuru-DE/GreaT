// REQ-1211: Kontextmenue (Rechtsklick, Menütaste, Umschalt+F10 oder Aktionen-Knopf)
// Barrierefreiheit: ARIA-Menü-Muster (role=menu/menuitem), Fokus auf dem ersten Eintrag,
// Pfeiltasten/Pos1/Ende, Escape und Tab schließen, der Fokus geht an den Auslöser zurück.
import { useEffect, useLayoutEffect, useRef } from "react";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";

export interface ContextMenuItem {
  label: string;
  action: () => void;
  danger?: boolean;
  separator?: boolean;
}

interface Props {
  x: number;
  y: number;
  items: ContextMenuItem[];
  onClose: () => void;
  /** Zugänglicher Name des Menüs */
  label?: string;
}

export default function ContextMenu({ x, y, items, onClose, label }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  // Element, das beim Öffnen den Fokus hatte (Auslöser); erhält ihn beim Schließen zurück
  const opener = useRef<HTMLElement | null>(null);

  useLayoutEffect(() => {
    opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    // Menue-Element festhalten: beim Aushaengen ist ref.current schon geloest
    const menu = ref.current;
    menu?.querySelector<HTMLElement>("[role=menuitem]")?.focus();
    return () => {
      const active = document.activeElement;
      const lost = !active || active === document.body || (menu?.contains(active) ?? false);
      if (lost && opener.current && document.contains(opener.current)) opener.current.focus();
    };
  }, []);

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        onClose();
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [onClose]);

  const onKeyDown = (e: ReactKeyboardEvent<HTMLDivElement>) => {
    const entries = Array.from(ref.current?.querySelectorAll<HTMLElement>("[role=menuitem]") ?? []);
    const index = entries.indexOf(document.activeElement as HTMLElement);
    const focusAt = (i: number) => entries[(i + entries.length) % entries.length]?.focus();
    switch (e.key) {
      case "ArrowDown": e.preventDefault(); focusAt(index + 1); break;
      case "ArrowUp": e.preventDefault(); focusAt(index - 1); break;
      case "Home": e.preventDefault(); focusAt(0); break;
      case "End": e.preventDefault(); focusAt(entries.length - 1); break;
      case "Escape": e.preventDefault(); e.stopPropagation(); onClose(); break;
      case "Tab": e.preventDefault(); onClose(); break;
    }
  };

  return (
    <div
      ref={ref}
      role="menu"
      aria-label={label}
      onKeyDown={onKeyDown}
      style={{ position: "fixed", left: x, top: y, zIndex: 1000 }}
      className="bg-theme-surface border border-theme-border rounded-xl shadow-xl py-1 min-w-40 text-sm"
    >
      {items.map((item, i) =>
        item.separator ? (
          <div key={i} role="separator" className="border-t border-theme-border my-1" />
        ) : (
          <button
            key={i}
            type="button"
            role="menuitem"
            tabIndex={-1}
            onClick={() => { item.action(); onClose(); }}
            className={
              "w-full text-left px-4 py-1.5 hover:bg-theme-surface-hover focus:outline-none focus-visible:bg-theme-surface-hover focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-theme-accent " +
              (item.danger ? "text-theme-danger hover:bg-theme-danger-soft" : "text-theme-text")
            }
          >
            {item.label}
          </button>
        )
      )}
    </div>
  );
}
