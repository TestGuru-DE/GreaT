// REQ-3054: Pfeiltasten-Navigation und Fokus-Management für Office-ähnliche UX
// Barrierefreiheit: Der Hook hängt keinen globalen Listener mehr an window. Er liefert einen
// onKeyDown-Handler für den Listen-Container und reagiert nur auf Tasten, die auf einem
// Navigationselement (data-nav-item) gedrückt werden. Enter und Leertaste bleiben beim
// fokussierten Knopf (Standardverhalten), Eingabefelder werden nie abgefangen.
import { useState, useCallback } from "react";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";
import { isEditableTarget } from "./useKeyboardShortcuts";

export interface NavigableItem {
  id: number | string;
  onSelect?: () => void;
  onDelete?: () => void;
  onRename?: () => void;
  /** Alt+Pfeil nach oben: Element nach oben verschieben */
  onMoveUp?: () => void;
  /** Alt+Pfeil nach unten: Element nach unten verschieben */
  onMoveDown?: () => void;
  /** Menütaste oder Umschalt+F10: Kontextmenü am Element öffnen */
  onMenu?: (anchor: HTMLElement) => void;
}

/**
 * Hook für Office-ähnliche Tastaturnavigation in Listen.
 * Pfeiltasten/Pos1/Ende verschieben den Fokus zwischen den Elementen mit
 * data-nav-item="<group>", Entf löscht, F2 benennt um, Alt+Pfeil verschiebt,
 * Menütaste/Umschalt+F10 öffnet das Kontextmenü.
 *
 * @param items - Elemente in derselben Reihenfolge wie die data-nav-item-Elemente im DOM
 * @param enabled - ob Navigation aktiv ist
 * @param group - Wert von data-nav-item, auf den der Handler reagiert
 * @returns focusedIndex, setFocusedIndex, onKeyDown (für den Listen-Container)
 */
export function useKeyboardNav<T extends NavigableItem>(
  items: T[],
  enabled = true,
  group = "item",
) {
  const [focusedIndex, setFocusedIndex] = useState(-1);

  const onKeyDown = useCallback((e: ReactKeyboardEvent<HTMLElement>) => {
    if (!enabled || items.length === 0 || isEditableTarget(e.target)) return;
    const target = e.target as HTMLElement;
    if (target.getAttribute?.("data-nav-item") !== group) return;
    const nodes = Array.from(e.currentTarget.querySelectorAll<HTMLElement>(`[data-nav-item="${group}"]`));
    const index = nodes.indexOf(target);
    if (index < 0 || index >= items.length) return;
    const item = items[index];
    const focusAt = (i: number) => {
      setFocusedIndex(i);
      nodes[i]?.focus();
    };
    const run = (fn?: () => void) => {
      if (!fn) return;
      e.preventDefault();
      fn();
    };

    if (e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
      run(e.key === "ArrowUp" ? item.onMoveUp : item.onMoveDown);
      return;
    }
    switch (e.key) {
      case "ArrowDown":
        e.preventDefault();
        focusAt(Math.min(index + 1, nodes.length - 1));
        break;
      case "ArrowUp":
        e.preventDefault();
        focusAt(Math.max(index - 1, 0));
        break;
      case "Home":
        e.preventDefault();
        focusAt(0);
        break;
      case "End":
        e.preventDefault();
        focusAt(nodes.length - 1);
        break;
      case "Delete":
        run(item.onDelete);
        break;
      case "F2":
        run(item.onRename);
        break;
      case "ContextMenu":
        run(item.onMenu && (() => item.onMenu!(target)));
        break;
      case "F10":
        if (e.shiftKey) run(item.onMenu && (() => item.onMenu!(target)));
        break;
    }
  }, [enabled, items, group]);

  return {
    focusedIndex,
    setFocusedIndex,
    onKeyDown,
  };
}
