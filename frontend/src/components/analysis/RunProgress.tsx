// Fortschritt eines laufenden KI-Laufs: Balken je Schritt der Kette, laufende Zeit und Tokens.
// Der laufende Schritt pulsiert, weil die KI keinen Zwischenstand meldet.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Loader2 } from "lucide-react";
import type { AiRun } from "../../api/client";

/** Zeitpunkt vom Server (UTC, ggf. ohne Zeitzone) in Millisekunden. */
export function serverTime(value: string | null | undefined): number | null {
  if (!value) return null;
  const v = /[zZ]|[+-]\d\d:?\d\d$/.test(value) ? value : `${value}Z`;
  const ms = Date.parse(v);
  return Number.isNaN(ms) ? null : ms;
}

export function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  const m = Math.floor(s / 60);
  return m > 0 ? `${m}:${String(s % 60).padStart(2, "0")} min` : `${s} s`;
}

export default function RunProgress({ run }: {
  run: Pick<AiRun, "step_count" | "steps_done" | "created_at" | "step_started_at" | "total_tokens">;
}) {
  const { t } = useTranslation();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const h = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(h);
  }, []);

  const total = Math.max(run.step_count, 1);
  const done = Math.min(run.steps_done, total);
  const started = serverTime(run.created_at);
  const stepStarted = serverTime(run.step_started_at);
  const elapsed = started != null ? (now - started) / 1000 : null;
  const stepElapsed = stepStarted != null ? (now - stepStarted) / 1000 : null;
  const current = run.steps_done < run.step_count ? run.steps_done + 1 : run.step_count;

  return (
    <div className="card bg-theme-surface p-4 mb-4" role="status" aria-live="polite" data-testid="run-progress">
      <div className="flex items-center gap-2 flex-wrap mb-2">
        <Loader2 className="w-4 h-4 animate-spin text-theme-accent" aria-hidden="true" />
        <span className="text-sm font-semibold text-theme-text">
          {t("analysis.run.progressStep", { current, total: run.step_count })}
        </span>
        <span className="flex-1" />
        <span className="text-xs text-theme-text-muted tabular-nums" data-testid="run-progress-meta">
          {[elapsed != null ? t("analysis.run.elapsed", { time: formatDuration(elapsed) }) : null,
            t("analysis.run.tokens", { tokens: run.total_tokens })].filter(Boolean).join(" · ")}
        </span>
      </div>
      <div className="flex gap-1" aria-hidden="true">
        {Array.from({ length: total }, (_, i) => (
          <div key={i} className="h-2 flex-1 rounded-full bg-theme-surface-2 overflow-hidden">
            <div className={`h-full rounded-full bg-theme-accent ${i < done ? "w-full" : i === done ? "w-full animate-pulse opacity-50" : "w-0"}`} />
          </div>
        ))}
      </div>
      <p className="text-xs text-theme-text-muted mt-2">
        {stepElapsed != null
          ? t("analysis.run.progressHintStep", { time: formatDuration(stepElapsed) })
          : t("analysis.run.progressHint")}
      </p>
    </div>
  );
}
