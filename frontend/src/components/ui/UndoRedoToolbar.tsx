// REQ-3053: Undo/Redo Toolbar-Komponente
// REQ-6005: i18n
import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { isEditableTarget } from '../../hooks/useKeyboardShortcuts'

interface UndoRedoToolbarProps {
  canUndo: boolean
  canRedo: boolean
  onUndo: () => void
  onRedo: () => void
  /** Was zurueckgenommen bzw. wiederholt wird (fuer den Tooltip), z. B. "Regel geloescht" */
  undoLabel?: string | null
  redoLabel?: string | null
  /** Waehrend einer laufenden Ruecknahme gesperrt */
  busy?: boolean
  /** Ohne Trennlinie, fuer die Kopfzeile */
  compact?: boolean
}

export default function UndoRedoToolbar({ canUndo, canRedo, onUndo, onRedo, undoLabel, redoLabel, busy, compact }: UndoRedoToolbarProps) {
  const { t } = useTranslation();
  // Keyboard-Shortcuts (Strg+Z / Strg+Y)
  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      // In Eingabefeldern gehoert Strg+Z/Strg+Y dem Text (Browser-Rueckgaengig), nicht dem Modell
      if (isEditableTarget(e.target)) return
      // Schon von einer Ansicht behandelt (z. B. Klassifikationsbaum): nicht doppelt ausfuehren
      if (e.defaultPrevented || busy) return
      const key = e.key.toLowerCase()
      const ctrl = e.ctrlKey || e.metaKey
      if (ctrl && key === 'z' && !e.shiftKey && canUndo) {
        e.preventDefault()
        onUndo()
      }
      if (ctrl && (key === 'y' || (key === 'z' && e.shiftKey)) && canRedo) {
        e.preventDefault()
        onRedo()
      }
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [onUndo, onRedo, canUndo, canRedo, busy])

  return (
    <div className={compact ? "flex gap-1" : "flex gap-1 mb-3 pb-2 border-b border-theme-border"}>
      <button
        onClick={onUndo}
        disabled={!canUndo || busy}
        title={undoLabel ? t('undoRedo.undoWhat', { what: undoLabel }) : t('undoRedo.undoTitle')}
        aria-label={t('undoRedo.undoTitle')}
        className="px-2 py-1 text-xs rounded border border-theme-border disabled:opacity-40 disabled:cursor-not-allowed hover:bg-theme-surface-hover hover:border-theme-border transition-colors"
      >
        ↩ {t('undoRedo.undo')}
      </button>
      <button
        onClick={onRedo}
        disabled={!canRedo || busy}
        title={redoLabel ? t('undoRedo.redoWhat', { what: redoLabel }) : t('undoRedo.redoTitle')}
        aria-label={t('undoRedo.redoTitle')}
        className="px-2 py-1 text-xs rounded border border-theme-border disabled:opacity-40 disabled:cursor-not-allowed hover:bg-theme-surface-hover hover:border-theme-border transition-colors"
      >
        ↪ {t('undoRedo.redo')}
      </button>
    </div>
  )
}