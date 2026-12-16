// Story-Splitting: Ergebnis weiterverwenden – Export (Markdown, CSV fuer Jira, JSON) und Uebernahme
// angenommener Teil-Stories in ein Review oder eine Analyse (bestehend oder neu).
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ArrowRightLeft, FileDown } from "lucide-react";
import {
  analysisApi, reviewsApi, splitsApi, type StorySplitAdoptResult, type StorySplitExportFormat, type StorySplitRun,
} from "../../api/client";
import { downloadBlob } from "../../lib/classificationTreeExport";
import { reviewErrorText } from "./reviewErrors";
import { useTourStore } from "../../store/tourStore";
import { useErrorText } from "../../hooks/useErrorText";

interface Props {
  splitId: number;
  splitTitle: string;
  run: StorySplitRun;
  canWrite: boolean;
}

type Target = "review" | "analysis";
const FORMATS: StorySplitExportFormat[] = ["md", "csv", "json"];

export default function SplitUse({ splitId, splitTitle, run, canWrite }: Props) {
  const { t } = useTranslation();
  const [onlyAccepted, setOnlyAccepted] = useState(true);
  const [target, setTarget] = useState<Target>("review");
  const [options, setOptions] = useState<{ id: number; title: string }[]>([]);
  const [dest, setDest] = useState("");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useErrorText(reviewErrorText);
  const [done, setDone] = useState<StorySplitAdoptResult | null>(null);
  const accepted = run.accepted_count;

  useEffect(() => {
    if (!canWrite) return;
    let alive = true;
    setDest("");
    const load = target === "review" ? reviewsApi.listSessions() : analysisApi.list();
    load.then((xs) => alive && setOptions(xs.map((x) => ({ id: x.id, title: x.title }))))
      .catch(() => alive && setOptions([]));
    return () => { alive = false; };
  }, [target, canWrite]);

  const download = async (format: StorySplitExportFormat) => {
    setError(null);
    try {
      const safe = splitTitle.replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "split";
      downloadBlob(await splitsApi.exportRun(splitId, run.id, format, onlyAccepted ? "accepted" : "all"),
        `story-splitting-${safe}.${format}`);
      useTourStore.getState().complete("split_use");
    } catch (e) {
      setError(e);
    }
  };

  const adopt = async () => {
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      setDone(await splitsApi.adopt(splitId, run.id, { target, target_id: dest ? Number(dest) : null, title: dest ? "" : title.trim() }));
      useTourStore.getState().complete("split_use");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card bg-theme-surface p-4 mb-4" aria-labelledby="split-use-title" data-testid="split-use">
      <h2 id="split-use-title" className="text-base font-semibold text-theme-text mb-3">{t("reviews.split.use.title")}</h2>
      {error && <p role="alert" className="banner banner-warning text-sm mb-3">{error}</p>}
      <div className="grid gap-4 lg:grid-cols-2">
        <div>
          <h3 className="text-sm font-semibold text-theme-text mb-1">{t("reviews.split.use.export")}</h3>
          <p className="text-xs text-theme-text-muted mb-2">{t("reviews.split.use.exportHint")}</p>
          <label className="flex items-center gap-2 text-sm text-theme-text-secondary mb-2">
            <input type="checkbox" checked={onlyAccepted} onChange={(e) => setOnlyAccepted(e.target.checked)}
              data-testid="split-export-accepted" />
            {t("reviews.split.use.onlyAccepted")}
          </label>
          <div className="flex flex-wrap gap-2">
            {FORMATS.map((f) => (
              <button key={f} type="button" className="btn-secondary text-sm" data-testid={`split-export-${f}`}
                onClick={() => void download(f)}>
                <FileDown className="w-4 h-4" aria-hidden="true" />{t(`reviews.split.use.formats.${f}`)}
              </button>
            ))}
          </div>
        </div>

        {canWrite && (
          <div>
            <h3 className="text-sm font-semibold text-theme-text mb-1">{t("reviews.split.use.adopt")}</h3>
            <p className="text-xs text-theme-text-muted mb-2">{t(`reviews.split.use.adoptHint.${target}`)}</p>
            <div className="grid gap-2 sm:grid-cols-2 mb-2">
              <label className="text-sm text-theme-text-secondary">
                <span className="block mb-1">{t("reviews.split.use.targetLabel")}</span>
                <select className="input w-full" value={target} data-testid="split-adopt-target"
                  onChange={(e) => { setTarget(e.target.value as Target); setDone(null); }}>
                  <option value="review">{t("reviews.split.use.targets.review")}</option>
                  <option value="analysis">{t("reviews.split.use.targets.analysis")}</option>
                </select>
              </label>
              <label className="text-sm text-theme-text-secondary">
                <span className="block mb-1">{t(`reviews.split.use.destLabel.${target}`)}</span>
                <select className="input w-full" value={dest} data-testid="split-adopt-dest" onChange={(e) => setDest(e.target.value)}>
                  <option value="">{t(`reviews.split.use.createNew.${target}`)}</option>
                  {options.map((o) => <option key={o.id} value={o.id}>{o.title}</option>)}
                </select>
              </label>
            </div>
            {!dest && (
              <label className="block text-sm text-theme-text-secondary mb-2">
                <span className="block mb-1">{t("reviews.split.use.newTitle")}</span>
                <input className="input w-full" value={title} maxLength={200} placeholder={splitTitle}
                  data-testid="split-adopt-title" onChange={(e) => setTitle(e.target.value)} />
              </label>
            )}
            <button type="button" className="btn-primary text-sm" disabled={busy || accepted === 0} data-testid="split-adopt-go"
              onClick={() => void adopt()}>
              <ArrowRightLeft className="w-4 h-4" aria-hidden="true" />{t("reviews.split.use.adoptButton", { count: accepted })}
            </button>
            {accepted === 0 && <p className="text-xs text-theme-text-muted mt-1">{t("reviews.split.use.noneAccepted")}</p>}
            {done && (
              <p role="status" className="banner text-sm mt-2" data-testid="split-adopt-done">
                {t(`reviews.split.use.done.${done.target}`, { count: done.added, title: done.title })}{" "}
                <Link className="underline" data-testid="split-adopt-open"
                  to={done.target === "review" ? `/reviews/${done.target_id}` : `/analysis/${done.target_id}`}>
                  {t("reviews.split.use.open")}
                </Link>
              </p>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
