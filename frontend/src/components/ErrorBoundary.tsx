// BUGFIX: Error Boundary - verhindert schwarzen Bildschirm bei Render-Fehlern
// REQ-4001, REQ-1208, REQ-2001
// B-45: Theme-Tokens statt hartkodierter Farben
// REQ-6005: i18n
import { tr } from "../lib/i18nText";
import { Component, ReactNode } from "react";
import { TriangleAlert } from "lucide-react";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export default class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="min-h-screen bg-theme-bg flex items-center justify-center p-8">
          <div className="max-w-md w-full bg-theme-surface border-2 border-theme-danger rounded-2xl p-6 text-center">
            <TriangleAlert className="w-10 h-10 mx-auto mb-4 text-theme-danger" aria-hidden="true" />
            <h2 className="text-lg font-bold text-theme-danger mb-2">
              {tr("errorBoundary.title", "Ein Fehler ist aufgetreten")}
            </h2>
            <p className="text-sm text-theme-text-secondary mb-4">
              {this.props.fallback ? "" : tr("errorBoundary.message", "Die Anwendung konnte nicht korrekt geladen werden.")}
            </p>
            <pre className="text-xs text-left bg-theme-bg rounded-lg p-3 text-theme-text-muted overflow-auto max-h-48">
              {this.state.error?.message || tr("errorBoundary.unknown", "Unbekannter Fehler")}
            </pre>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 px-4 py-2 bg-theme-danger-fill text-theme-accent-text rounded-lg hover:opacity-90 text-sm font-medium"
            >
              {tr("errorBoundary.reload", "Seite neu laden")}
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}