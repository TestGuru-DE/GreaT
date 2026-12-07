// KI-Lauf starten: Werte einer Anforderung analysieren oder aus einem geprueften Lauf Regeln ableiten.
// Anbieter waehlen, bei Cloud-Anbietern den Datenschutz-Hinweis bestaetigen.
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { aiApi, analysisApi, type AiAvailableProvider, type AiRequirement, type AiRunSummary } from "../../api/client";
import { analysisErrorText } from "./analysisErrors";

export type RunTarget =
  | { kind: "values"; requirements: AiRequirement[] }
  | { kind: "rules"; sourceRun: Pick<AiRunSummary, "id" | "requirement_title"> };

interface Props {
  analysisId: number;
  target: RunTarget;
  onClose: () => void;
}

export default function RunStartPanel({ analysisId, target, onClose }: Props) {
  const title = target.kind === "values" ? target.requirements.map((r) => r.title).join(" + ") : target.sourceRun.requirement_title;
  const { t } = useTranslation();
  const navigate = useNavigate();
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
    }).catch((e) => { setProviders([]); setError(analysisErrorText(e, t)); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const provider = providers?.find((p) => p.id === providerId);
  useEffect(() => setAck(false), [providerId]);

  const start = async () => {
    if (!provider) return;
    setBusy(true);
    setError(null);
    try {
      const run = target.kind === "values"
        ? await analysisApi.startRun(analysisId, {
          requirement_ids: target.requirements.map((r) => r.id), provider_id: provider.id, privacy_ack: ack,
        })
        : await analysisApi.startRulesRun(analysisId, target.sourceRun.id, { provider_id: provider.id, privacy_ack: ack });
      navigate(`/analysis/${analysisId}/runs/${run.id}`);
    } catch (e) {
      setError(analysisErrorText(e, t));
      setBusy(false);
    }
  };

  return (
    <section ref={ref} className="card bg-theme-surface p-4 mb-4 flex flex-col gap-3" aria-labelledby="run-start-title"
      data-testid="run-start">
      <h2 id="run-start-title" className="text-base font-semibold text-theme-text flex items-center gap-2">
        <Sparkles className="w-4 h-4" aria-hidden="true" />{t(target.kind === "values" ? "analysis.run.startTitle" : "analysis.rules.startTitle", { title })}
      </h2>
      <p className="text-xs text-theme-text-muted">
        {t(target.kind === "values" ? (target.requirements.length > 1 ? "analysis.run.startHintMany" : "analysis.run.startHint") : "analysis.rules.startHint")}
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}
      {providers === null ? (
        <p className="text-sm text-theme-text-muted">{t("analysis.loading")}</p>
      ) : providers.length === 0 ? (
        <p className="text-sm text-theme-text-secondary" data-testid="run-no-provider">{t("analysis.run.noProvider")}</p>
      ) : (
        <>
          <label className="flex flex-col gap-1 max-w-md">
            <span className="field-label">{t("analysis.run.provider")}</span>
            <select className="input" value={providerId} data-testid="run-provider"
              onChange={(e) => setProviderId(Number(e.target.value))}>
              {providers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} · {p.model}{p.cloud ? ` (${t("analysis.run.cloud")})` : ""}
                </option>
              ))}
            </select>
          </label>
          {provider?.cloud && (
            <div className="banner banner-warning text-sm flex flex-col gap-2" data-testid="run-privacy">
              <p>{t(target.kind === "values" ? "analysis.run.privacyNote" : "analysis.rules.privacyNote", { name: provider.name })}</p>
              <label className="flex items-start gap-2">
                <input type="checkbox" className="mt-1" checked={ack} onChange={(e) => setAck(e.target.checked)}
                  data-testid="run-privacy-ack" />
                <span>{t("analysis.run.privacyAck")}</span>
              </label>
            </div>
          )}
        </>
      )}
      <div className="flex gap-2">
        <button type="button" className="btn-primary text-sm" data-testid="run-start-go"
          disabled={!provider || busy || (provider.cloud && !ack)} onClick={() => void start()}>
          <Sparkles className="w-4 h-4" aria-hidden="true" />{busy ? t("analysis.run.starting") : t(target.kind === "values" ? "analysis.run.start" : "analysis.rules.start")}
        </button>
        <button type="button" className="btn-secondary text-sm" onClick={onClose}>{t("analysis.cancel")}</button>
      </div>
    </section>
  );
}
