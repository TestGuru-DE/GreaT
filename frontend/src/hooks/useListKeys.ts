// Stabile Schlüssel für bearbeitbare Listen ohne eigene IDs: Neue Einträge bekommen einen neuen
// Schlüssel, beim Entfernen rücken die übrigen nach und behalten ihren Schlüssel. So baut React
// die Zeilen nicht neu auf, und Fokus und Eingabezustand bleiben erhalten.
import { useRef } from "react";

export function useListKeys(length: number) {
  const next = useRef(0);
  const keys = useRef<number[]>([]);
  while (keys.current.length < length) keys.current.push(next.current++);
  if (keys.current.length > length) keys.current = keys.current.slice(0, length);
  /** Vor dem Entfernen des Eintrags an index aufrufen */
  const removeKey = (index: number) => {
    keys.current = keys.current.filter((_, i) => i !== index);
  };
  return { keys: keys.current, removeKey };
}
