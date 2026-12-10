// KI-Review starten: Anbieter waehlen, bei Cloud-Anbietern den Datenschutz-Hinweis bestaetigen.
// Je Anforderung entsteht ein Lauf; die Laeufe werden nacheinander abgearbeitet.
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Sparkles } from "lucide-react";
import { aiApi, reviewsApi, type AiAvailableProvider, type ReviewRunSummary } from "../../api/client";
import { reviewErrorText } from "./reviewErrors";

interface Props {
  reviewId: number;
  /** Anforderungen, die geprueft werden; leer = alle */
  itemIds: number[];
  /** Kurzbezeichnung fuer die Ueberschrift (eine Anforderung oder "alle") */
  label: string;
  count: number;
  onStarted: (runs: ReviewRunSummary[]) => void;
  onClose: () => void;
}

export default function ReviewRunStart({ reviewId, itemIds, label, count, onStarted, onClose }: Props) {
  const { t } = useTranslation();
  const [providers, setProviders] = useState<AiAvailableProvider[] | null>(null);
  const [providerId, setProviderId] = useState(0);
  const [ack, setAck] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ref = useRef<HTMLElement>(null);
  useEffect(() => { ref.current?.scrollIntoView?.({ behavior: "smooth", block: "nearest" }); }, []);

  useEffect(() => {
    aiApi.available().then((list) => {
      setProviders(list);
      if (list.length) setProviderId(list[0].id);
    }).catch((e) => { setProviders([]); setError(reviewErrorText(e, t)); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const provider = providers?.find((p) => p.id === providerId);
  useEffect(() => setAck(false), [providerId]);

  const start = async () => {
    if (!provider) return;
    setBusy(true);
    setError(null);
    try {
      onStarted(await reviewsApi.startRuns(reviewId, { item_ids: itemIds, provider_id: provider.id, privacy_ack: ack }));
    } catch (e) {
      setError(reviewErrorText(e, t));
      setBusy(false);
    }
  };

  return (
    <section ref={ref} className="card bg-theme-surface p-4 mb-4 flex flex-col gap-3" aria-labelledby="review-run-start-title"
      data-testid="review-run-start">
      <h2 id="review-run-start-title" className="text-base font-semibold text-theme-text flex items-center gap-2">
        <Sparkles className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.startTitle", { label })}
      </h2>
      <p className="text-xs text-theme-text-muted">{t("reviews.ai.startHint", { count })}</p>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}
      {providers === null ? (
        <p className="text-sm text-theme-text-muted">{t("reviews.loading")}</p>
      ) : providers.length === 0 ? (
        <p className="text-sm text-theme-text-secondary" data-testid="review-run-no-provider">{t("analysis.run.noProvider")}</p>
      ) : (
        <>
          <label className="flex flex-col gap-1 max-w-md">
            <span className="field-label">{t("analysis.run.provider")}</span>
            <select className="input" value={providerId} data-testid="review-run-provider"
              onChange={(e) => setProviderId(Number(e.target.value))}>
              {providers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} · {p.model}{p.cloud ? ` (${t("analysis.run.cloud")})` : ""}
                </option>
              ))}
            </select>
          </label>
          {provider?.cloud && (
            <div className="banner banner-warning text-sm flex flex-col gap-2" data-testid="review-run-privacy">
              <p>{t("reviews.ai.privacyNote", { name: provider.name })}</p>
              <label className="flex items-start gap-2">
                <input type="checkbox" className="mt-1" checked={ack} onChange={(e) => setAck(e.target.checked)}
                  data-testid="review-run-privacy-ack" />
                <span>{t("analysis.run.privacyAck")}</span>
              </label>
            </div>
          )}
        </>
      )}
      <div className="flex gap-2">
        <button type="button" className="btn-primary text-sm" data-testid="review-run-go"
          disabled={!provider || busy || (provider.cloud && !ack)} onClick={() => void start()}>
          <Sparkles className="w-4 h-4" aria-hidden="true" />{busy ? t("analysis.run.starting") : t("reviews.ai.start")}
        </button>
        <button type="button" className="btn-secondary text-sm" onClick={onClose}>{t("reviews.cancel")}</button>
      </div>
    </section>
  );
}
