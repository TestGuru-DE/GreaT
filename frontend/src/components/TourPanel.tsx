// Einsteiger-Tour: Willkommensdialog (erster Start, nach "Datenbank zuruecksetzen") und Lernpfad mit Lernpunkten.
import { useMemo, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Check, GraduationCap, MapPin, X } from "lucide-react";
import { useTourStore } from "../store/tourStore";
import { useModalDialog } from "../hooks/useModalDialog";
import { useAuthStore } from "../store/authStore";
import { CHAPTERS, lessonsFor, pointsOf, type Lesson } from "../tour/lessons";
import { highlight, startOverview } from "../tour/highlight";
import { projectsApi } from "../api/client";

export function TourWelcome() {
  const user = useAuthStore((s) => s.user);
  const passwordChangeRequired = useAuthStore((s) => s.passwordChangeRequired);
  const { loaded, seen, dismissed, welcomeClosed, markSeen, closeWelcome, openPanel } = useTourStore();
  const visible = Boolean(user) && !passwordChangeRequired && loaded && !seen && !dismissed && !welcomeClosed;
  if (!visible) return null;
  return <TourWelcomeDialog markSeen={markSeen} closeWelcome={closeWelcome} openPanel={openPanel} />;
}

type WelcomeProps = Pick<ReturnType<typeof useTourStore.getState>, "markSeen" | "closeWelcome" | "openPanel">;

function TourWelcomeDialog({ markSeen, closeWelcome, openPanel }: WelcomeProps) {
  const { t } = useTranslation();
  const dialogRef = useRef<HTMLDivElement>(null);
  // Fokusfalle; Escape wirkt wie "Später"
  useModalDialog(dialogRef, closeWelcome);

  const start = () => {
    markSeen();
    startOverview(() => openPanel());
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby="tour-welcome-title"
        className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
        <div className="flex items-center gap-3 mb-3">
          <span className="icon-tile tile-teal"><GraduationCap className="w-5 h-5" aria-hidden="true" /></span>
          <h3 id="tour-welcome-title" className="text-lg font-semibold text-theme-text">{t("tour.welcome.title")}</h3>
        </div>
        <p className="text-sm text-theme-text-secondary mb-5">{t("tour.welcome.text")}</p>
        <div className="flex flex-col gap-2">
          <button data-autofocus type="button" className="btn-primary" onClick={start}>{t("tour.welcome.start")}</button>
          <button type="button" className="btn-secondary" onClick={closeWelcome}>{t("tour.welcome.later")}</button>
          <button type="button" className="btn-ghost" onClick={() => markSeen(true)}>{t("tour.welcome.never")}</button>
        </div>
      </div>
    </div>
  );
}

export default function TourPanel() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const role = useAuthStore((s) => s.user?.role);
  const { panelOpen, closePanel, completed, lastProjectId } = useTourStore();
  const lessons = useMemo(() => lessonsFor(role), [role]);
  const { done, total } = pointsOf(lessons, completed);
  const panelRef = useRef<HTMLElement>(null);
  // Fokus auf "Schließen", Fokusfalle, Escape schließt, Fokus zurück an den Auslöser
  useModalDialog(panelRef, closePanel, panelOpen);

  if (!panelOpen) return null;

  async function showMe(lesson: Lesson) {
    closePanel();
    if (lesson.place === "projects") navigate("/projects");
    else if (lesson.place === "generations") navigate("/generations");
    else if (lesson.place === "analysis") navigate("/analysis");
    else if (lesson.place === "reviews") navigate("/reviews");
    else {
      let pid = lastProjectId;
      if (!pid) {
        const projects = await projectsApi.list().catch(() => []);
        pid = (projects.find((p) => p.name.startsWith("Portoberechnung")) ?? projects[0])?.id ?? null;
      }
      navigate(pid ? `/projects/${pid}` : "/projects");
    }
    const shown = await highlight(lesson.target, t(`tour.lessons.${lesson.id}.title`), t(`tour.lessons.${lesson.id}.hint`));
    if (!shown) navigate("/help");
  }

  const percent = total ? Math.round((done / total) * 100) : 0;

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/30" onClick={closePanel}>
      <aside ref={panelRef} role="dialog" aria-modal="true" aria-labelledby="tour-panel-title" data-testid="tour-panel"
        className="h-full w-full max-w-md bg-theme-surface border-l border-theme-border shadow-xl flex flex-col"
        onClick={(e) => e.stopPropagation()}>
        <div className="p-5 border-b border-theme-border">
          <div className="flex items-center gap-3">
            <span className="icon-tile tile-teal"><GraduationCap className="w-5 h-5" aria-hidden="true" /></span>
            <h2 id="tour-panel-title" className="text-lg font-semibold text-theme-text flex-1">{t("tour.panel.title")}</h2>
            <button data-autofocus type="button" className="btn-icon btn-ghost" onClick={closePanel}
              aria-label={t("tour.close")} title={t("tour.close")}>
              <X className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>
          <p className="text-sm text-theme-text mt-3" data-testid="tour-progress">{t("tour.progress", { done, total })}</p>
          <div className="h-2 rounded-full bg-theme-surface-2 mt-2 overflow-hidden" role="progressbar"
            aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-label={t("tour.progress", { done, total })}>
            <div className="h-full bg-theme-accent transition-all" style={{ width: `${percent}%` }} />
          </div>
          {done === total && total > 0 && <p className="text-sm text-theme-success mt-2">{t("tour.allDone")}</p>}
        </div>
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          <p className="text-xs text-theme-text-secondary">{t("tour.panel.intro")}</p>
          {CHAPTERS.map((chapter) => {
            const items = lessons.filter((l) => l.chapter === chapter);
            if (items.length === 0) return null;
            return (
              <section key={chapter}>
                <h3 className="text-sm font-semibold text-theme-text mb-2">{t(`tour.chapters.${chapter}`)}</h3>
                <ul className="space-y-2">
                  {items.map((l) => {
                    const isDone = completed.includes(l.id);
                    return (
                      <li key={l.id} data-testid={`lesson-${l.id}`}
                        className="flex items-start gap-3 rounded-xl border border-theme-border p-3">
                        <span className={"mt-0.5 w-5 h-5 rounded-full flex items-center justify-center flex-none " +
                          (isDone ? "bg-theme-success-fill text-white" : "border border-theme-border-strong")}
                          aria-label={isDone ? t("tour.doneLabel") : t("tour.openLabel")}>
                          {isDone && <Check className="w-3.5 h-3.5" aria-hidden="true" />}
                        </span>
                        <div className="flex-1 min-w-0">
                          <p className={"text-sm font-medium " + (isDone ? "text-theme-text-secondary" : "text-theme-text")}>
                            {t(`tour.lessons.${l.id}.title`)}
                          </p>
                          <p className="text-xs text-theme-text-secondary mt-0.5">{t(`tour.lessons.${l.id}.hint`)}</p>
                          {!isDone && (
                            <button type="button" className="btn-ghost !px-0 !py-1 text-xs mt-1" onClick={() => showMe(l)}>
                              <MapPin className="w-3.5 h-3.5" aria-hidden="true" />
                              {t("tour.showMe")}
                            </button>
                          )}
                        </div>
                        <span className="badge">{l.points === 1 ? t("tour.pointOne") : t("tour.pointsMany", { count: l.points })}</span>
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}
        </div>
        <div className="p-4 border-t border-theme-border">
          <button type="button" className="btn-secondary w-full"
            onClick={() => { closePanel(); startOverview(() => useTourStore.getState().openPanel()); }}>
            {t("tour.panel.overview")}
          </button>
        </div>
      </aside>
    </div>
  );
}
