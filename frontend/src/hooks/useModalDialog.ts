// Barrierefreiheit: gemeinsames Verhalten aller modalen Dialoge (WCAG 2.1.2, 2.4.3)
// - Beim Öffnen erhält das erste bedienbare Element (oder [data-autofocus]) den Fokus
// - Tab/Umschalt+Tab bleiben im Dialog (Fokusfalle)
// - Escape schließt den Dialog (wenn onClose übergeben wird)
// - Beim Schließen geht der Fokus an das auslösende Element zurück
// Bei verschachtelten Dialogen reagiert nur der oberste.
import { useEffect, useRef, useState } from "react";
import type { RefObject } from "react";

const FOCUSABLE = [
  "a[href]", "button:not([disabled])", "input:not([disabled]):not([type=hidden])",
  "select:not([disabled])", "textarea:not([disabled])", "[tabindex]:not([tabindex='-1'])",
].join(",");

/** Bedienbare Elemente im Dialog in Tab-Reihenfolge (sichtbare zuerst; jsdom kennt kein Layout) */
export function focusableIn(node: HTMLElement): HTMLElement[] {
  return Array.from(node.querySelectorAll<HTMLElement>(FOCUSABLE))
    .filter((el) => !el.closest("[hidden],[aria-hidden='true'],[inert]"));
}

// Stapel der offenen Dialoge (der letzte ist oben)
const stack: HTMLElement[] = [];

export function useModalDialog(ref: RefObject<HTMLElement>, onClose?: () => void, active = true) {
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  // Auslöser beim ersten Rendern merken (vor dem Fokuswechsel in den Dialog)
  const [opener] = useState(() => (typeof document !== "undefined" && document.activeElement instanceof HTMLElement
    ? document.activeElement : null));

  useEffect(() => {
    const node = ref.current;
    if (!active || !node) return;
    const active0 = document.activeElement;
    const returnTo = active0 instanceof HTMLElement && active0 !== document.body && !node.contains(active0)
      ? active0 : opener;
    stack.push(node);
    if (!node.contains(document.activeElement)) {
      const target = node.querySelector<HTMLElement>("[data-autofocus]") ?? focusableIn(node)[0] ?? node;
      if (target === node && !node.hasAttribute("tabindex")) node.setAttribute("tabindex", "-1");
      target.focus();
    }

    const onKey = (e: KeyboardEvent) => {
      if (stack[stack.length - 1] !== node || e.defaultPrevented) return;
      if (e.key === "Escape" && closeRef.current) {
        e.preventDefault();
        closeRef.current();
        return;
      }
      if (e.key !== "Tab") return;
      const list = focusableIn(node);
      if (list.length === 0) { e.preventDefault(); return; }
      const first = list[0];
      const last = list[list.length - 1];
      const current = document.activeElement;
      if (e.shiftKey && (current === first || !node.contains(current))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (current === last || !node.contains(current))) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      const i = stack.lastIndexOf(node);
      if (i >= 0) stack.splice(i, 1);
      if (returnTo && returnTo.isConnected) returnTo.focus();
    };
  }, [ref, active, opener]);
}
