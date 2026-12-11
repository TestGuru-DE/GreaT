// Ein Review: Anforderungen importieren, Typ (Anforderung/User Story) pruefen, Bad-Words je Anforderung sehen,
// KI-Review starten und den Stand je Anforderung sehen.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ClipboardCheck, FileDown, ListTree, Pencil, Sparkles, Trash2 } from "lucide-react";
import { reviewsApi, splitsApi, type ReviewItem, type ReviewItemType, type ReviewSession } from "../api/client";
import { useAuthStore } from "../store/authStore";
import ImportPanel from "../components/analysis/ImportPanel";
import { splitByHits } from "../components/review/ReviewQuickCheck";
import { reviewErrorText } from "../components/review/reviewErrors";
import ReviewRunStart from "../components/review/ReviewRunStart";
import { ReviewRunBadge } from "../components/review/ReviewRunParts";
import { POLL_MS } from "../components/analysis/RunList";
import { downloadBlob } from "../lib/classificationTreeExport";
import { useTourStore } from "../store/tourStore";

interface StartTarget { itemIds: number[]; label: string; count: number }

interface Draft { id: number; title: string; key: string; text: string; type: ReviewItemType | "auto" }

export default function ReviewDetailPage() {
  const { t, i18n } = useTranslation();
  const reviewId = Number(useParams().id);
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const canWrite = user?.role === "admin" || user?.role === "editor";
  const [review, setReview] = useState<ReviewSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [starting, setStarting] = useState<StartTarget | null>(null);

  const load = () => reviewsApi.getSession(reviewId).then(setReview).catch((e) => setError(reviewErrorText(e, t)));
  useEffect(() => {
    setReview(null);
    setStarting(null);
    void load();
  }, [reviewId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Waehrend ein KI-Review laeuft, den Stand regelmaessig neu laden
  const running = !!review?.running;
  useEffect(() => {
    if (!running) return;
    const h = window.setInterval(() => void load(), POLL_MS);
    return () => window.clearInterval(h);
  }, [running]); // eslint-disable-line react-hooks/exhaustive-deps

  const act = async (action: () => Promise<ReviewSession>) => {
    setError(null);
    try {
      setReview(await action());
      return true;
    } catch (e) {
      setError(reviewErrorText(e, t));
      return false;
    }
  };

  const save = async () => {
    if (!draft || !draft.title.trim()) return;
    const ok = await act(() => reviewsApi.updateItem(reviewId, draft.id, {
      title: draft.title.trim(), key: draft.key.trim() || null, text: draft.text,
      item_type: draft.type === "auto" ? null : draft.type,
    }));
    if (ok) setDraft(null);
  };

  const setType = (x: ReviewItem, type: ReviewItemType) =>
    void act(() => reviewsApi.updateItem(reviewId, x.id, { title: x.title, key: x.key, text: x.text, item_type: type }));

  const remove = (x: ReviewItem) => {
    if (!window.confirm(t("reviews.items.deleteConfirm", { title: x.title }))) return;
    void act(() => reviewsApi.removeItem(reviewId, x.id));
  };

  const downloadReport = async (format: "md" | "csv") => {
    if (!review) return;
    setError(null);
    try {
      const safe = review.title.replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "review";
      downloadBlob(await reviewsApi.report(reviewId, format), `review-${safe}.${format}`);
      useTourStore.getState().complete("review_report");
    } catch (e) {
      setError(reviewErrorText(e, t));
    }
  };

  const items = review?.items ?? [];
  const withHits = items.filter((x) => x.hits.length > 0).length;
  const stories = items.filter((x) => x.item_type === "user_story").length;

  return (
    <main className="page">
      <p className="mb-2">
        <Link to="/reviews" className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("reviews.items.back")}
        </Link>
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!review ? (
        !error && <p className="text-sm text-theme-text-muted">{t("reviews.loading")}</p>
      ) : (
        <>
          <header className="page-header">
            <h1 className="page-title text-theme-text flex items-center gap-2">
              <ClipboardCheck className="w-6 h-6" aria-hidden="true" />{review.title}
            </h1>
          </header>
          <p className="text-xs text-theme-text-muted mb-4" data-testid="review-summary">
            {t("reviews.items.summary", { count: items.length, stories, withHits,
              language: t(`reviews.languages.${review.language}`) })}
          </p>

          {items.length > 0 && !starting && (
            <div className="flex flex-wrap items-center gap-3 mb-4">
              {canWrite && (
                <button type="button" className="btn-primary text-sm" disabled={running} data-testid="review-ai-all"
                  onClick={() => setStarting({ itemIds: [], label: t("reviews.ai.allLabel", { count: items.length }), count: items.length })}>
                  <Sparkles className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.startAll")}
                </button>
              )}
              {running && <span className="text-sm text-theme-text-secondary" role="status" data-testid="review-ai-running">{t("reviews.ai.running")}</span>}
              <span className="flex-1" />
              <span className="text-sm text-theme-text-secondary">{t("reviews.report.label")}</span>
              <button type="button" className="btn-secondary text-sm" onClick={() => void downloadReport("md")} data-testid="review-report-md"
                title={t("reviews.report.hint")} aria-label={t("reviews.report.mdLabel")}>
                <FileDown className="w-4 h-4" aria-hidden="true" />{t("reviews.report.md")}
              </button>
              <button type="button" className="btn-secondary text-sm" onClick={() => void downloadReport("csv")} data-testid="review-report-csv"
                title={t("reviews.report.hint")} aria-label={t("reviews.report.csvLabel")}>
                <FileDown className="w-4 h-4" aria-hidden="true" />{t("reviews.report.csv")}
              </button>
            </div>
          )}
          {starting && (
            <ReviewRunStart reviewId={reviewId} itemIds={starting.itemIds} label={starting.label} count={starting.count}
              onClose={() => setStarting(null)} onStarted={() => { setStarting(null); void load(); }} />
          )}

          {canWrite && (
            <ImportPanel testid="review-import"
              onImported={(r: { added: number; review: ReviewSession }) => { setReview(r.review); useTourStore.getState().complete("review_import"); }}
              importText={(data) => reviewsApi.importText(reviewId, data)}
              importFile={(file, mode) => reviewsApi.importFile(reviewId, file, mode)} />
          )}

          <section className="card bg-theme-surface p-4" aria-labelledby="review-items-title">
            <h2 id="review-items-title" className="text-base font-semibold text-theme-text mb-1">{t("reviews.items.title")}</h2>
            <p className="text-xs text-theme-text-muted mb-3">{t("reviews.items.hint")}</p>
            {items.length === 0 ? (
              <p className="text-sm text-theme-text-muted" data-testid="review-items-empty">
                {canWrite ? t("reviews.items.emptyWriter") : t("reviews.items.empty")}
              </p>
            ) : (
              <ol className="space-y-3">
                {items.map((x) => (
                  <li key={x.id} className="rounded-lg border border-theme-border p-3" data-testid={`review-item-${x.id}`}>
                    {draft?.id === x.id ? (
                      <form className="grid gap-2" onSubmit={(e) => { e.preventDefault(); void save(); }} data-testid="review-item-form">
                        <div className="grid grid-cols-1 md:grid-cols-[8rem_1fr_auto] gap-2">
                          <label className="flex flex-col gap-1">
                            <span className="field-label">{t("reviews.items.key")}</span>
                            <input className="input" value={draft.key} maxLength={100}
                              onChange={(e) => setDraft({ ...draft, key: e.target.value })} />
                          </label>
                          <label className="flex flex-col gap-1">
                            <span className="field-label">{t("reviews.items.itemTitle")}</span>
                            <input className="input" value={draft.title} maxLength={300} required
                              onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
                          </label>
                          <label className="flex flex-col gap-1">
                            <span className="field-label">{t("reviews.items.type")}</span>
                            <select className="input" value={draft.type} data-testid="review-item-type"
                              onChange={(e) => setDraft({ ...draft, type: e.target.value as Draft["type"] })}>
                              <option value="auto">{t("reviews.items.types.auto")}</option>
                              <option value="requirement">{t("reviews.items.types.requirement")}</option>
                              <option value="user_story">{t("reviews.items.types.user_story")}</option>
                            </select>
                          </label>
                        </div>
                        <label className="flex flex-col gap-1">
                          <span className="field-label">{t("reviews.items.text")}</span>
                          <textarea className="input text-sm" rows={6} value={draft.text}
                            onChange={(e) => setDraft({ ...draft, text: e.target.value })} />
                        </label>
                        <div className="flex gap-2 justify-end">
                          <button type="button" className="btn-secondary text-sm" onClick={() => setDraft(null)}>{t("reviews.cancel")}</button>
                          <button type="submit" className="btn-primary text-sm" disabled={!draft.title.trim()} data-testid="review-item-save">
                            {t("reviews.save")}
                          </button>
                        </div>
                      </form>
                    ) : (
                      <>
                        <div className="flex items-start gap-2 flex-wrap">
                          <h3 className="flex-1 min-w-0 text-sm font-semibold text-theme-text">
                            {x.key && <span className="text-theme-text-muted mr-1.5">{x.key}</span>}{x.title}
                          </h3>
                          {canWrite ? (
                            <select className="input !py-0.5 !text-xs w-auto" value={x.item_type} data-testid={`review-item-type-${x.id}`}
                              aria-label={t("reviews.items.typeOf", { title: x.title })}
                              title={x.type_auto ? t("reviews.items.typeAuto") : t("reviews.items.typeManual")}
                              onChange={(e) => setType(x, e.target.value as ReviewItemType)}>
                              <option value="requirement">{t("reviews.items.types.requirement")}</option>
                              <option value="user_story">{t("reviews.items.types.user_story")}</option>
                            </select>
                          ) : (
                            <span className="badge">{t(`reviews.items.types.${x.item_type}`)}</span>
                          )}
                          <span className="text-xs text-theme-text-muted" data-testid={`review-item-auto-${x.id}`}>
                            {x.type_auto ? t("reviews.items.auto") : t("reviews.items.manual")}
                          </span>
                          {canWrite && (
                            <>
                              <button type="button" className="p-1 rounded hover:bg-theme-surface-hover disabled:opacity-40"
                                disabled={running} data-testid={`review-item-ai-${x.id}`}
                                aria-label={t("reviews.ai.startOne", { title: x.title })} title={t("reviews.ai.startOne", { title: x.title })}
                                onClick={() => setStarting({ itemIds: [x.id], label: x.title, count: 1 })}>
                                <Sparkles className="w-4 h-4" aria-hidden="true" />
                              </button>
                              {x.item_type === "user_story" && (
                                <button type="button" className="p-1 rounded hover:bg-theme-surface-hover" data-testid={`review-item-split-${x.id}`}
                                  aria-label={t("reviews.split.splitWithAiNamed", { title: x.title })} title={t("reviews.split.splitWithAi")}
                                  onClick={() => {
                                    setError(null);
                                    splitsApi.create({ review_item_id: x.id }).then((s) => navigate(`/reviews/splits/${s.id}`))
                                      .catch((e) => setError(reviewErrorText(e, t)));
                                  }}>
                                  <ListTree className="w-4 h-4" aria-hidden="true" />
                                </button>
                              )}
                              <button type="button" className="p-1 rounded hover:bg-theme-surface-hover"
                                aria-label={t("reviews.items.editNamed", { title: x.title })} title={t("reviews.items.editNamed", { title: x.title })}
                                onClick={() => setDraft({ id: x.id, title: x.title, key: x.key ?? "", text: x.text,
                                  type: x.type_auto ? "auto" : x.item_type })}>
                                <Pencil className="w-4 h-4" aria-hidden="true" />
                              </button>
                              <button type="button" className="p-1 rounded hover:bg-theme-surface-hover text-theme-danger"
                                aria-label={t("reviews.items.deleteNamed", { title: x.title })} title={t("reviews.items.deleteNamed", { title: x.title })}
                                onClick={() => remove(x)}>
                                <Trash2 className="w-4 h-4" aria-hidden="true" />
                              </button>
                            </>
                          )}
                        </div>
                        <p className="mt-2 text-sm text-theme-text whitespace-pre-wrap leading-relaxed" data-testid={`review-item-text-${x.id}`}>
                          {splitByHits(x.text, x.hits).map((part, i) => part.hit ? (
                            <mark key={i} title={part.hit.hint || part.hit.term} data-testid="review-hit"
                              className="rounded px-0.5 bg-theme-warning-soft text-theme-text underline decoration-theme-warning decoration-wavy">
                              {part.text}
                            </mark>
                          ) : <span key={i}>{part.text}</span>)}
                        </p>
                        <p className="mt-1 text-xs text-theme-text-muted">
                          {x.hits.length > 0
                            ? t("reviews.items.hits", { count: x.hits.length })
                            : t("reviews.items.noHits")}
                          {x.source_name && <> · {[x.source_name, x.source_ref].filter(Boolean).join(", ")}</>}
                        </p>
                        {x.last_run && (
                          <p className="mt-2 text-xs text-theme-text-secondary flex flex-wrap items-center gap-2" data-testid={`review-item-run-${x.id}`}>
                            <ReviewRunBadge run={x.last_run} />
                            {x.last_run.status === "done" && (
                              <span>{t("reviews.ai.itemResult", { count: x.last_run.finding_count, open: x.last_run.open_count,
                                avg: x.last_run.rating_avg != null ? x.last_run.rating_avg.toLocaleString(i18n.language) : "–" })}</span>
                            )}
                            {(x.last_run.status === "done" || x.last_run.status === "failed") && (
                              <Link to={`/reviews/${reviewId}/runs/${x.last_run.id}`} className="text-theme-accent hover:underline">
                                {t("reviews.ai.showResult")}
                              </Link>
                            )}
                          </p>
                        )}
                      </>
                    )}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </>
      )}
    </main>
  );
}
