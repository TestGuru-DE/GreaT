// Rückgängig/Wiederholen für das ganze Projekt (eine gemeinsame Historie, Knöpfe in der Kopfzeile)
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import UndoRedoToolbar from "./ui/UndoRedoToolbar";
import { useProjectHistory } from "../store/projectHistoryStore";
import { useToastStore } from "./Toast";

interface Props { projectId: number }

export default function ProjectUndoRedo({ projectId }: Props) {
  const { t } = useTranslation();
  const h = useProjectHistory();

  useEffect(() => { useProjectHistory.getState().setProject(projectId); }, [projectId]);

  // Rücknahme gescheitert (Stand passt nicht mehr): Hinweis, Historie ist dann leer
  useEffect(() => {
    if (h.error) useToastStore.getState().add(t("undoRedo.failed"), "error");
  }, [h.error, t]);

  const label = (key: string | null) => (key ? t(`history.${key}`) : null);
  return (
    <div data-testid="project-undo-redo">
      <UndoRedoToolbar
        compact
        canUndo={h.canUndo}
        canRedo={h.canRedo}
        busy={h.busy}
        onUndo={() => { void h.undo(); }}
        onRedo={() => { void h.redo(); }}
        undoLabel={label(h.nextUndoLabel())}
        redoLabel={label(h.nextRedoLabel())}
      />
    </div>
  );
}
