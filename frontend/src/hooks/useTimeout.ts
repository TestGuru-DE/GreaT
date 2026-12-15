// Verzögerte Aktion mit Aufräumen: Ein neuer Aufruf ersetzt die offene Aktion, beim Entfernen
// der Komponente wird sie verworfen (kein setState auf einer entfernten Komponente).
import { useCallback, useEffect, useRef } from "react";

export function useTimeout() {
  const handle = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => () => {
    if (handle.current) clearTimeout(handle.current);
  }, []);

  return useCallback((fn: () => void, ms: number) => {
    if (handle.current) clearTimeout(handle.current);
    handle.current = setTimeout(() => {
      handle.current = undefined;
      fn();
    }, ms);
  }, []);
}
