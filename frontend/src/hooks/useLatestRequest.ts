// Schutz vor Wettlaeufen beim Laden:
// - useLatestRequest: nur die Antwort der zuletzt gestarteten Anfrage wird uebernommen;
//   nach dem Aushaengen der Komponente werden keine Zustaende mehr gesetzt.
// - usePolling: wiederholt eine Abfrage, startet die naechste aber erst nach Ende der vorigen
//   (setInterval wuerde bei langsamem Server Anfragen stapeln).
import { useCallback, useEffect, useRef } from "react";

export function useLatestRequest() {
  const seq = useRef(0);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; };
  }, []);
  return useCallback(<T,>(promise: Promise<T>, onOk: (value: T) => void, onError?: (err: unknown) => void): Promise<void> => {
    const mine = ++seq.current;
    const current = () => alive.current && mine === seq.current;
    return promise.then(
      (value) => { if (current()) onOk(value); },
      (err) => { if (current()) onError?.(err); },
    );
  }, []);
}

export function usePolling(active: boolean, intervalMs: number, fn: () => Promise<unknown>): void {
  const fnRef = useRef(fn);
  fnRef.current = fn;
  useEffect(() => {
    if (!active) return;
    let stopped = false;
    let timer: number | undefined;
    const tick = () => {
      timer = window.setTimeout(async () => {
        try { await fnRef.current(); } catch { /* Fehler zeigt der Aufrufer an */ }
        if (!stopped) tick();
      }, intervalMs);
    };
    tick();
    return () => { stopped = true; window.clearTimeout(timer); };
  }, [active, intervalMs]);
}
