// Rückgängig/Wiederholen für Generierungen: Umbenennen und Löschen (samt Testfällen und Ergebnissen).
// Gelöschte Generierungen stellt der Server aus einem signierten
// Schnappschuss wieder her.
import { generateApi } from "../api/client";
import type { GenerationRestoreData } from "../api/client";
import { useProjectHistory, type HistoryCommand } from "./projectHistoryStore";
import { generationRefs, refFor, moveRef } from "./modelRefs";

/** Befehl in die Historie des Projekts legen, wenn es das geöffnete ist.
 *  Liefert eine Funktion für die Aktion "Rückgängig" im Hinweis (true = erfolgreich). */
function record(projectId: number, cmd: HistoryCommand): () => Promise<boolean> {
  const history = useProjectHistory.getState();
  if (history.projectId === projectId) {
    const id = history.push(cmd);
    return () => useProjectHistory.getState().undoIfLast(id);
  }
  // Außerhalb des Projekts (z. B. Seite "Generierungen"): nur einmalig über den Hinweis
  let done = false;
  return async () => {
    if (done) return false;
    done = true;
    try { await cmd.undo(); return true; } catch { return false; }
  };
}

export async function deleteGenerationUndoable(projectId: number, generationId: number) {
  const ref = refFor(generationRefs, generationId);
  let snapshot: GenerationRestoreData = await generateApi.deleteGenerationForUndo(generationId);
  return record(projectId, {
    label: "deleteGeneration",
    undo: async () => {
      const again = await generateApi.restoreGeneration(projectId, snapshot);
      moveRef(generationRefs, ref, again.id);
    },
    redo: async () => { snapshot = await generateApi.deleteGenerationForUndo(ref.id); },
  });
}

export async function renameGenerationUndoable(projectId: number, generationId: number, oldName: string, newName: string) {
  const updated = await generateApi.renameGeneration(generationId, newName);
  if (oldName && oldName !== newName) {
    const ref = refFor(generationRefs, generationId);
    record(projectId, {
      label: "renameGeneration",
      undo: async () => { await generateApi.renameGeneration(ref.id, oldName); },
      redo: async () => { await generateApi.renameGeneration(ref.id, newName); },
    });
  }
  return updated;
}
