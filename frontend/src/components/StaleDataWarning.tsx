// REQ-4022: StaleDataWarning-Banner bei 409-Conflict
// Teil von EPIC-18 (Multi-User) / Sprint 12
//
// Zeigt ein deutliches Banner wenn Daten veraltet sind (Optimistic Concurrency Conflict).
// Kein automatisches, stilles Ueberschreiben ohne Nutzerinteraktion.
// REQ-6005: i18n
import { useState } from "react";
import { useTranslation } from "react-i18next";
import ModalFrame from "./ui/ModalFrame";

interface StaleDataWarningProps {
  /** Wer hat die Aenderung vorgenommen (optional, aus 409-Response) */
  modifiedBy?: string;
  /** Wann wurde geaendert (optional) */
  modifiedAt?: string;
  /** Callback: Nutzer hat "Neu laden" gewaehlt */
  onReload: () => void;
  /** Callback: Nutzer hat "Trotzdem ueberschreiben" gewaehlt */
  onOverwrite: () => void;
  /** Banner sichtbar? */
  visible: boolean;
  /** Banner schliessen */
  onClose: () => void;
}

export default function StaleDataWarning({
  modifiedBy,
  modifiedAt,
  onReload,
  onOverwrite,
  visible,
  onClose,
}: StaleDataWarningProps) {
  const { t } = useTranslation();
  const [showConfirm, setShowConfirm] = useState(false);

  if (!visible) return null;

  return (
    <div className="fixed top-0 left-0 right-0 z-50">
      <div className="mx-4 mt-4 rounded-lg border-2 border-theme-warning bg-theme-bg shadow-lg">
        <div className="p-4">
          <div className="flex items-start gap-3">
            <svg
              aria-hidden="true"
              className="h-6 w-6 flex-shrink-0 text-theme-warning"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            <div className="flex-1">
              <h3 className="text-sm font-semibold text-theme-warning">
                {t('staleDataWarning.title')}
              </h3>
              <p className="text-sm text-theme-text-secondary mt-1">
                {modifiedBy
                  ? t('staleDataWarning.messageModifiedBy', { user: modifiedBy })
                  : t('staleDataWarning.messageGeneral')}
                {modifiedAt && (
                  <span className="block text-xs text-theme-text-muted">
                    {t('staleDataWarning.lastModified', { date: modifiedAt })}
                  </span>
                )}
              </p>
            </div>
            <button
              onClick={onClose}
              className="text-theme-text-muted hover:text-theme-text"
              aria-label={t('common.close')}
            >
              <svg aria-hidden="true" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <div className="mt-3 flex gap-2 justify-end">
            <button
              onClick={onReload}
              className="inline-flex items-center px-3 py-1.5 border border-transparent text-sm font-medium rounded-md text-theme-accent-text bg-theme-warning-soft hover:opacity-90 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-theme-warning"
            >
              {t('staleDataWarning.reload')}
            </button>
            <button
              onClick={() => setShowConfirm(true)}
              className="inline-flex items-center px-3 py-1.5 border border-theme-border text-sm font-medium rounded-md text-theme-text bg-theme-surface hover:bg-theme-surface-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-theme-warning"
            >
              {t('staleDataWarning.overwrite')}
            </button>
          </div>
        </div>
      </div>

      {/* Bestaetigungsdialog fuer "Trotzdem ueberschreiben" */}
      {showConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <ModalFrame role="alertdialog" aria-labelledby="stale-confirm-title" aria-describedby="stale-confirm-text"
            onClose={() => setShowConfirm(false)}
            className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
            <h3 id="stale-confirm-title" className="text-lg font-semibold text-theme-text">
              {t('staleDataWarning.confirmOverwrite.title')}
            </h3>
            <p id="stale-confirm-text" className="mt-2 text-sm text-theme-text-secondary">
              {t('staleDataWarning.confirmOverwrite.message')}
            </p>
            <div className="mt-4 flex gap-2 justify-end">
              <button
                data-autofocus
                onClick={() => setShowConfirm(false)}
                className="px-4 py-2 text-sm font-medium text-theme-text-muted bg-theme-surface-hover hover:opacity-90 rounded-md border border-theme-border"
              >
                {t('staleDataWarning.confirmOverwrite.cancel')}
              </button>
              <button
                onClick={() => {
                  setShowConfirm(false);
                  onOverwrite();
                }}
                className="px-4 py-2 text-sm font-medium text-theme-accent-text bg-theme-danger-fill hover:opacity-90 rounded-md"
              >
                {t('staleDataWarning.confirmOverwrite.confirm')}
              </button>
            </div>
          </ModalFrame>
        </div>
      )}
    </div>
  );
}