// Schnellpruefung ohne KI: markiert Woerter der Bad-Word-Liste in einem eingefuegten Text.
import { useState } from "react";
import { useTourStore } from "../../store/tourStore";
import { useTranslation } from "react-i18next";
import { CircleCheck, Search } from "lucide-react";
import { reviewsApi, type ReviewLanguage, type ReviewScanHit } from "../../api/client";
import { ApiError } from "../../api/ApiError";

/** Text in Abschnitte zerlegen: ohne Treffer oder mit Treffer (fuer <mark>). */
export function splitByHits(text: string, hits: ReviewScanHit[]): { text: string; hit?: ReviewScanHit }[] {
  const parts: { text: string; hit?: ReviewScanHit }[] = [];
  let pos = 0;
  for (const h of hits) {
    if (h.start < pos) continue;
    if (h.start > pos) parts.push({ text: text.slice(pos, h.start) });
    parts.push({ text: text.slice(h.start, h.end), hit: h });
    pos = h.end;
  }
  if (pos < text.length) parts.push({ text: text.slice(pos) });
  return parts;
}

export default function ReviewQuickCheck() {
  const { t, i18n } = useTranslation();
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<ReviewLanguage>(i18n.language.startsWith("en") ? "en" : "de");
  const [result, setResult] = useState<{ text: string; hits: ReviewScanHit[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const check = async () => {
    setBusy(true);
    setError(null);
    try {
      const hits = await reviewsApi.scan(text, language);
      setResult({ text, hits });
      useTourStore.getState().complete("quick_check");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  // Je Begriff einmal: Anzahl Treffer und Hinweis
  const byTerm = new Map<number, { term: string; hint: string; count: number; words: Set<string> }>();
  for (const h of result?.hits ?? []) {
    const cur = byTerm.get(h.entry_id) ?? { term: h.term, hint: h.hint, count: 0, words: new Set<string>() };
    cur.count += 1;
    cur.words.add(h.text);
    byTerm.set(h.entry_id, cur);
  }

  return (
    <section className="card bg-theme-surface p-4 space-y-3" data-testid="review-quick-check">
      <p className="text-sm text-theme-text-secondary">{t("reviews.quick.intro")}</p>
      <label className="flex flex-col gap-1">
        <span className="field-label">{t("reviews.quick.textLabel")}</span>
        <textarea className="input min-h-40 font-normal" value={text} maxLength={100000}
          onChange={(e) => setText(e.target.value)} placeholder={t("reviews.quick.placeholder")} />
      </label>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm">
          <span className="field-label">{t("reviews.language")}</span>
          <select className="input" value={language} onChange={(e) => setLanguage(e.target.value as ReviewLanguage)}>
            <option value="de">{t("reviews.languages.de")}</option>
            <option value="en">{t("reviews.languages.en")}</option>
          </select>
        </label>
        <button type="button" className="btn-primary text-sm" disabled={!text.trim() || busy}
          onClick={() => void check()} data-testid="review-quick-run">
          <Search className="w-4 h-4" aria-hidden="true" />{t("reviews.quick.run")}
        </button>
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}

      {result && (
        <div className="space-y-3" aria-live="polite">
          {result.hits.length === 0 ? (
            <p className="flex items-center gap-1 text-sm text-theme-success" data-testid="review-quick-none">
              <CircleCheck className="w-4 h-4" aria-hidden="true" />{t("reviews.quick.none")}
            </p>
          ) : (
            <>
              <p className="text-sm text-theme-text" data-testid="review-quick-summary">
                {t("reviews.quick.summary", { count: result.hits.length, terms: byTerm.size })}
              </p>
              <div className="rounded-lg border border-theme-border bg-theme-surface-2 p-3 text-sm whitespace-pre-wrap leading-relaxed"
                data-testid="review-quick-text">
                {splitByHits(result.text, result.hits).map((part, i) => part.hit ? (
                  <mark key={i} title={part.hit.hint || part.hit.term} data-testid="review-hit"
                    className="rounded px-0.5 bg-theme-warning-soft text-theme-text underline decoration-theme-warning decoration-wavy">
                    {part.text}
                  </mark>
                ) : <span key={i}>{part.text}</span>)}
              </div>
              <ul className="space-y-1 text-sm" data-testid="review-quick-terms">
                {[...byTerm.values()].map((x) => (
                  <li key={x.term}>
                    <span className="font-medium text-theme-text">{[...x.words].join(", ")}</span>
                    <span className="text-theme-text-muted"> ({x.count}×)</span>
                    {x.hint && <span className="text-theme-text-secondary"> – {x.hint}</span>}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </section>
  );
}
