// REQ-1210: Keyboard-Shortcuts Hook
import { useEffect } from "react";

interface ShortcutMap {
  [key: string]: (e: KeyboardEvent) => void;
}

export function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName);
}

/**
 * Registriert Keyboard-Shortcuts.
 * Key-Format: "ctrl+n", "alt+n", "f2", "delete", "escape"
 */
export function useKeyboardShortcuts(shortcuts: ShortcutMap) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      // Schon von einem Element behandelt (z. B. Entf auf einem Wert im Kategorienbaum)
      if (e.defaultPrevented) return;
      // Beim Tippen in Eingabefeldern greifen nur Kuerzel mit Strg (sonst loest z. B. "d" oder Entf aus)
      if (!e.ctrlKey && isEditableTarget(e.target)) return;
      const key = [
        e.ctrlKey ? "ctrl" : "",
        e.altKey ? "alt" : "",
        e.shiftKey ? "shift" : "",
        e.key.toLowerCase(),
      ]
        .filter(Boolean)
        .join("+");
      if (shortcuts[key]) {
        e.preventDefault();
        shortcuts[key](e);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [shortcuts]);
}