// REQ-2002: Rueckfrage vor dem Loeschen von Projekten. Erscheint immer (auch ohne Generierungen),
// damit ein Projekt nicht versehentlich statt geoeffnet geloescht wird. Fokus auf "Abbrechen", Esc bricht ab.
// REQ-6005: i18n
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import type { Project } from "../types";

interface Props {
  projects: Project[];          // betroffene Projekte mit Generierungen
  generationCount: number;      // Gesamtzahl der Generierungen
  targets?: Project[];          // alle zu loeschenden Projekte (Standard: projects)
  onConfirm: () => void;        // Ja – loeschen
  onCancel: () => void;         // Nein – abbrechen
  onShow: (project: Project) => void; // Anzeigen – zur Generierungsansicht
  onArchive?: () => void;       // Archivieren statt loeschen (ausgeblendet, wiederherstellbar)
  onArchiveFile?: () => void;   // Archivdatei speichern, danach loeschen (nur ein Projekt)
}

export default function DeleteProjectDialog({ projects, generationCount, targets, onConfirm, onCancel, onShow,
  onArchive, onArchiveFile }: Props) {
  const { t } = useTranslation();
  const all = targets ?? projects;
  const isSingle = all.length === 1;
  const withGenerations = generationCount > 0;
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    cancelRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onCancel(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);

  const genWord = generationCount === 1 ? t('deleteProjectDialog.generationOne') : t('deleteProjectDialog.generationMany');

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div role="dialog" aria-modal="true" aria-labelledby="delete-project-title" className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
        <h3 id="delete-project-title" className="text-lg font-semibold text-theme-text mb-3">
          {isSingle ? t('deleteProjectDialog.titleSingle') : t('deleteProjectDialog.titleMultiple')}
        </h3>
        {withGenerations ? (
          <p className="text-sm text-theme-text-secondary mb-2">
            {projects.length === 1
              ? <>
                  {t('deleteProjectDialog.messageSingle', { name: projects[0].name })}{" "}
                  <strong>{generationCount} {genWord}</strong> {t('common.linked')}.
                </>
              : <>
                  {t('deleteProjectDialog.messageMultiple', { count: projects.length })}{" "}
                  <strong>{generationCount} {genWord}</strong> {t('common.linked')}.
                </>
            }
          </p>
        ) : (
          <p className="text-sm text-theme-text-secondary mb-2" data-testid="delete-project-question">
            {isSingle
              ? t('deleteProjectDialog.questionSingle', { name: all[0].name })
              : t('deleteProjectDialog.questionMultiple', { count: all.length })}
          </p>
        )}
        <p className="text-sm text-theme-warning bg-theme-bg border-2 border-theme-warning rounded-lg px-3 py-2 mb-5">
          {withGenerations ? t('deleteProjectDialog.warning') : t('deleteProjectDialog.warningNoGenerations')}
        </p>

        <div className="flex flex-col gap-2">
          {onArchive && (
            <button onClick={onArchive} data-testid="archive-project"
              className="w-full px-4 py-2 border border-theme-border text-theme-text rounded-lg hover:bg-theme-surface-hover text-sm text-left">
              <span className="font-medium">{t('deleteProjectDialog.archive')}</span>
              <span className="block text-xs text-theme-text-secondary">{t('deleteProjectDialog.archiveHint')}</span>
            </button>
          )}
          {onArchiveFile && isSingle && (
            <button onClick={onArchiveFile} data-testid="archive-file-delete"
              className="w-full px-4 py-2 border border-theme-border text-theme-text rounded-lg hover:bg-theme-surface-hover text-sm text-left">
              <span className="font-medium">{t('deleteProjectDialog.archiveFile')}</span>
              <span className="block text-xs text-theme-text-secondary">{t('deleteProjectDialog.archiveFileHint')}</span>
            </button>
          )}
          <button
            onClick={onConfirm}
            className="w-full px-4 py-2 bg-theme-danger-fill text-theme-accent-text rounded-lg hover:opacity-90 font-medium text-sm"
          >
            {withGenerations ? t('deleteProjectDialog.confirm') : t('deleteProjectDialog.confirmSimple')}
          </button>

          {withGenerations && projects.length === 1 && (
            <button
              onClick={() => onShow(projects[0])}
              className="w-full px-4 py-2 border border-theme-border text-theme-text-secondary rounded-lg hover:bg-theme-surface-hover text-sm"
            >
              {t('deleteProjectDialog.showSingle')}
            </button>
          )}
          {withGenerations && projects.length > 1 && (
            <div className="flex flex-col gap-1 max-h-32 overflow-y-auto">
              {projects.map((p) => (
                <button
                  key={p.id}
                  onClick={() => onShow(p)}
                  className="w-full px-4 py-1.5 border border-theme-border text-theme-text-secondary rounded-lg hover:bg-theme-surface-hover text-xs text-left"
                >
                  {t('deleteProjectDialog.showMultiple', { name: p.name })}
                </button>
              ))}
            </div>
          )}

          <button
            ref={cancelRef}
            onClick={onCancel}
            className="w-full px-4 py-2 border border-theme-border text-theme-text-muted rounded-lg hover:bg-theme-surface-hover text-sm mt-1"
          >
            {t('deleteProjectDialog.cancel')}
          </button>
        </div>
      </div>
    </div>
  );
}
