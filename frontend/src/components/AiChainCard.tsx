// Agenten-Kette der KI-Analyse (nur Admins): Schritte mit Rolle, Anbieter und Prompts DE/EN,
// Platzhalter-Hilfe, Standard wiederherstellen und Probelauf mit einem Beispieltext.
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { ArrowDown, ArrowUp, FlaskConical, Plus, RotateCcw, Trash2, TriangleAlert, Workflow } from "lucide-react";
import {
  aiApi, type AiChainDefaults, type AiChainName, type AiChainStep, type AiProvider, type AiRole, type AiTrialResult,
} from "../api/client";
import { ApiError } from "../api/ApiError";
import { useAuthStore } from "../store/authStore";
import { useErrorText } from "../hooks/useErrorText";

const ROLES: AiRole[] = ["analyst", "critic", "merger"];
const CHAINS: AiChainName[] = ["values", "rules", "review", "split"];
type Lang = "de" | "en";

function chainError(e: unknown, t: TFunction): string {
  if (e instanceof ApiError && e.detail && typeof e.detail === "object" && "reason" in (e.detail as object)) {
    const d = e.detail as { reason: string; detail?: string; step?: number | null };
    const text = t(`ai.chain.invalid.${d.reason}`, { detail: d.detail ?? "", defaultValue: d.reason });
    return d.step != null ? t("ai.chain.invalidStep", { step: d.step + 1, text }) : text;
  }
  return e instanceof Error ? e.message : String(e);
}

export default function AiChainCard() {
  const { t, i18n } = useTranslation();
  const isAdmin = useAuthStore((s) => s.user?.role === "admin");
  const [steps, setSteps] = useState<AiChainStep[] | null>(null);
  const [saved, setSaved] = useState<string>("");
  const [isDefault, setIsDefault] = useState(true);
  const [placeholders, setPlaceholders] = useState<string[]>([]);
  const [maxSteps, setMaxSteps] = useState(10);
  const [defaults, setDefaults] = useState<AiChainDefaults | null>(null);
  const [providers, setProviders] = useState<AiProvider[]>([]);
  const [lang, setLang] = useState<Lang>(i18n.language.startsWith("en") ? "en" : "de");
  const [error, setError] = useErrorText(chainError);
  // Erfolgsmeldung als Schluessel, damit sie nach einem Sprachwechsel neu uebersetzt wird
  const [msg, setMsg] = useState<"saved" | "resetDone" | null>(null);
  const [busy, setBusy] = useState(false);
  const [chain, setChain] = useState<AiChainName>("values");
  const [trial, setTrial] = useState({ provider_id: 0, text: "", language: lang as Lang, categories: "" });
  const [trialRun, setTrialRun] = useState<AiTrialResult | "running" | null>(null);

  const apply = useCallback((c: { steps: AiChainStep[]; is_default: boolean; placeholders: string[]; max_steps: number }) => {
    setSteps(c.steps);
    setSaved(JSON.stringify(c.steps));
    setIsDefault(c.is_default);
    setPlaceholders(c.placeholders);
    setMaxSteps(c.max_steps);
  }, []);

  useEffect(() => {
    if (!isAdmin) return;
    aiApi.listProviders().then(setProviders).catch(() => setProviders([]));
  }, [isAdmin]);

  useEffect(() => {
    if (!isAdmin) return;
    setError(null); setMsg(null); setTrialRun(null);
    aiApi.getChain(chain).then(apply).catch((e) => setError(e));
    aiApi.chainDefaults(chain).then(setDefaults).catch(() => setDefaults(null));
  }, [isAdmin, chain, apply, setError]);

  const switchChain = (next: AiChainName) => {
    if (next === chain) return;
    if (steps && JSON.stringify(steps) !== saved && !window.confirm(t("ai.chain.discardConfirm"))) return;
    setChain(next);
  };

  const approved = useMemo(() => providers.filter((p) => p.approved), [providers]);
  useEffect(() => {
    if (!trial.provider_id && approved.length) setTrial((s) => ({ ...s, provider_id: approved[0].id }));
  }, [approved, trial.provider_id]);

  if (!isAdmin) return null;
  if (!steps) {
    return (
      <section className="card bg-theme-surface p-6 mb-6" data-testid="ai-chain">
        {error ? <div role="alert" className="banner banner-warning text-sm">{error}</div>
          : <p className="text-sm text-theme-text-muted">…</p>}
      </section>
    );
  }

  const dirty = JSON.stringify(steps) !== saved;
  const roleLabel = (r: AiRole) => t(`ai.chain.roles.${r}`);
  const update = (i: number, patch: Partial<AiChainStep>) =>
    setSteps(steps.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  const move = (i: number, d: -1 | 1) => {
    const next = [...steps];
    [next[i], next[i + d]] = [next[i + d], next[i]];
    setSteps(next);
  };
  const fromDefault = (role: AiRole): AiChainStep => ({
    name: "", role, provider_id: null, max_tokens: defaults?.[role].max_tokens ?? 4096,
    prompt_de: defaults?.[role].prompt_de ?? "", prompt_en: defaults?.[role].prompt_en ?? "",
  });
  const addCritic = () => {
    const next = [...steps];
    next.splice(Math.max(steps.length - 1, 0), 0, fromDefault("critic"));
    setSteps(next);
  };
  const promptKey = lang === "en" ? "prompt_en" : "prompt_de";

  const save = async () => {
    setError(null); setMsg(null); setBusy(true);
    try {
      apply(await aiApi.saveChain(steps, chain));
      setMsg("saved");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    if (!window.confirm(t("ai.chain.resetConfirm"))) return;
    setError(null); setMsg(null);
    try {
      apply(await aiApi.resetChain(chain));
      setMsg("resetDone");
    } catch (e) {
      setError(e);
    }
  };

  const trialProvider = approved.find((p) => p.id === trial.provider_id);
  const runTrial = async () => {
    if (!trialProvider || !trial.text.trim()) return;
    if (trialProvider.cloud && !window.confirm(t("ai.chain.trialConfirmCloud", { name: trialProvider.name }))) return;
    setError(null); setTrialRun("running");
    try {
      setTrialRun(await aiApi.trialChain({ ...trial, steps, chain, categories: chain === "rules" ? trial.categories : "" }));
    } catch (e) {
      setTrialRun(null);
      setError(e);
    }
  };

  return (
    <section className="card bg-theme-surface p-6 mb-6" aria-labelledby="ai-chain-title" data-testid="ai-chain">
      <h2 id="ai-chain-title" className="text-xl font-bold text-theme-text mb-1 flex items-center gap-2">
        <Workflow className="w-5 h-5" aria-hidden="true" />{t("ai.chain.title")}
      </h2>
      <p className="text-sm text-theme-text-secondary mb-3">{t("ai.chain.intro")}</p>
      <div className="segmented mb-2" role="tablist" aria-label={t("ai.chain.chainLabel")} data-testid="ai-chain-switch">
        {CHAINS.map((c) => (
          <button key={c} type="button" role="tab" aria-selected={chain === c} data-testid={`ai-chain-${c}`}
            onClick={() => switchChain(c)}>{t(`ai.chain.chains.${c}`)}</button>
        ))}
      </div>
      <p className="text-xs text-theme-text-secondary mb-2">{t(`ai.chain.chainHint.${chain}`)}</p>
      <p className="text-xs text-theme-text-muted mb-4">
        {isDefault ? t("ai.chain.isDefault") : t("ai.chain.isCustom")}
        {dirty && <span className="badge ml-2" data-testid="ai-chain-dirty">{t("ai.chain.unsaved")}</span>}
      </p>

      {msg && <div className="banner banner-success text-sm mb-4">{t(`ai.chain.${msg}`)}</div>}
      {error && <div role="alert" className="banner banner-warning text-sm mb-4" data-testid="ai-chain-error">{error}</div>}

      <details className="mb-4 text-sm" data-testid="ai-chain-placeholders">
        <summary className="cursor-pointer font-medium text-theme-text">{t("ai.chain.placeholdersTitle")}</summary>
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
          {placeholders.map((p) => (
            <div key={p} className="contents">
              <dt><code>{`{${p}}`}</code></dt>
              <dd className="text-theme-text-secondary">{t(`ai.chain.placeholders.${p}`, { defaultValue: "" })}</dd>
            </div>
          ))}
        </dl>
      </details>

      <div className="flex items-center gap-2 mb-3" role="group" aria-label={t("ai.chain.promptLanguage")}>
        <span className="text-sm text-theme-text-secondary">{t("ai.chain.promptLanguage")}:</span>
        {(["de", "en"] as Lang[]).map((l) => (
          <button key={l} type="button" aria-pressed={lang === l} data-testid={`ai-chain-lang-${l}`}
            className={`text-xs !px-3 !py-1 ${lang === l ? "btn-primary" : "btn-secondary"}`} onClick={() => setLang(l)}>
            {l.toUpperCase()}
          </button>
        ))}
      </div>

      <ol className="flex flex-col gap-3 mb-3">
        {steps.map((s, i) => (
          <li key={i} className="border border-theme-border rounded-xl p-4 bg-theme-surface-2" data-testid={`ai-step-${i}`}>
            <div className="flex items-center gap-2 flex-wrap mb-3">
              <span className="text-sm font-semibold text-theme-text mr-1">
                {t("ai.chain.stepTitle", { n: i + 1, name: s.name || roleLabel(s.role) })}
              </span>
              <span className="flex-1" />
              <button type="button" className="btn-secondary btn-icon !p-1.5" disabled={i === 0} onClick={() => move(i, -1)}
                title={t("ai.chain.up")} aria-label={t("ai.chain.up")}><ArrowUp className="w-4 h-4" aria-hidden="true" /></button>
              <button type="button" className="btn-secondary btn-icon !p-1.5" disabled={i === steps.length - 1}
                onClick={() => move(i, 1)} title={t("ai.chain.down")} aria-label={t("ai.chain.down")}>
                <ArrowDown className="w-4 h-4" aria-hidden="true" />
              </button>
              <button type="button" className="btn-secondary btn-icon !p-1.5 !border-theme-danger-border !text-theme-danger"
                disabled={steps.length <= 1} onClick={() => setSteps(steps.filter((_, j) => j !== i))}
                title={t("ai.chain.remove")} aria-label={t("ai.chain.remove")}><Trash2 className="w-4 h-4" aria-hidden="true" /></button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mb-3">
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("ai.chain.fields.role")}</span>
                <select className="input" value={s.role} onChange={(e) => update(i, { role: e.target.value as AiRole })}>
                  {ROLES.map((r) => <option key={r} value={r}>{roleLabel(r)}</option>)}
                </select>
              </label>
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("ai.chain.fields.name")}</span>
                <input className="input" value={s.name} maxLength={100} placeholder={roleLabel(s.role)}
                  onChange={(e) => update(i, { name: e.target.value })} />
              </label>
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("ai.chain.fields.provider")}</span>
                <select className="input" value={s.provider_id ?? ""}
                  onChange={(e) => update(i, { provider_id: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">{t("ai.chain.fields.providerSelected")}</option>
                  {providers.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("ai.chain.fields.maxTokens")}</span>
                <input className="input" type="number" min={256} max={32000} step={256} value={s.max_tokens}
                  onChange={(e) => update(i, { max_tokens: Number(e.target.value) || 0 })} />
              </label>
            </div>
            <label className="flex flex-col gap-1">
              <span className="field-label flex items-center gap-2">
                {t("ai.chain.fields.prompt", { lang: lang.toUpperCase() })}
                {defaults && (
                  <button type="button" className="btn-secondary text-xs !px-2 !py-0.5 ml-auto"
                    onClick={() => update(i, { [promptKey]: defaults[s.role][promptKey] })}
                    data-testid={`ai-step-default-${i}`}>
                    {t("ai.chain.useDefaultPrompt")}
                  </button>
                )}
              </span>
              <textarea className="input font-mono text-xs" rows={10} value={s[promptKey]}
                onChange={(e) => update(i, { [promptKey]: e.target.value })} data-testid={`ai-step-prompt-${i}`} />
            </label>
          </li>
        ))}
      </ol>

      <div className="flex gap-2 flex-wrap mb-6">
        <button type="button" className="btn-secondary text-sm" onClick={addCritic}
          disabled={steps.length >= maxSteps || !defaults} data-testid="ai-chain-add">
          <Plus className="w-4 h-4" aria-hidden="true" />{t("ai.chain.addCritic")}
        </button>
        <span className="flex-1" />
        <button type="button" className="btn-secondary text-sm" onClick={() => void reset()} data-testid="ai-chain-reset">
          <RotateCcw className="w-4 h-4" aria-hidden="true" />{t("ai.chain.reset")}
        </button>
        <button type="button" className="btn-primary text-sm" onClick={() => void save()} disabled={busy || !dirty}
          data-testid="ai-chain-save">
          {t("ai.chain.save")}
        </button>
      </div>

      <h3 className="text-base font-semibold text-theme-text mb-1 flex items-center gap-2">
        <FlaskConical className="w-4 h-4" aria-hidden="true" />{t("ai.chain.trial.title")}
      </h3>
      <p className="text-xs text-theme-text-muted mb-3">{t("ai.chain.trial.hint")}</p>
      {approved.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid="ai-trial-none">{t("ai.chain.trial.noProvider")}</p>
      ) : (
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("ai.chain.trial.provider")}</span>
              <select className="input" value={trial.provider_id} data-testid="ai-trial-provider"
                onChange={(e) => setTrial({ ...trial, provider_id: Number(e.target.value) })}>
                {approved.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("ai.chain.trial.language")}</span>
              <select className="input" value={trial.language}
                onChange={(e) => setTrial({ ...trial, language: e.target.value as Lang })}>
                <option value="de">{t("ai.chain.trial.langDe")}</option>
                <option value="en">{t("ai.chain.trial.langEn")}</option>
              </select>
            </label>
          </div>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("ai.chain.trial.text")}</span>
            <textarea className="input text-sm" rows={4} maxLength={20000} value={trial.text}
              placeholder={t("ai.chain.trial.placeholder")} data-testid="ai-trial-text"
              onChange={(e) => setTrial({ ...trial, text: e.target.value })} />
          </label>
          {chain === "rules" && (
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("ai.chain.trial.categories")}</span>
              <textarea className="input text-sm font-mono" rows={4} maxLength={20000} value={trial.categories}
                placeholder={t("ai.chain.trial.categoriesPlaceholder")} data-testid="ai-trial-categories"
                onChange={(e) => setTrial({ ...trial, categories: e.target.value })} />
            </label>
          )}
          {trialProvider?.cloud && (
            <p className="text-xs text-theme-text-muted">{t("ai.chain.trial.cloudNote", { name: trialProvider.name })}</p>
          )}
          <div>
            <button type="button" className="btn-primary text-sm" onClick={() => void runTrial()}
              disabled={trialRun === "running" || !trial.text.trim()} data-testid="ai-trial-run">
              <FlaskConical className="w-4 h-4" aria-hidden="true" />
              {trialRun === "running" ? t("ai.chain.trial.running") : t("ai.chain.trial.run")}
            </button>
          </div>
          {trialRun && trialRun !== "running" && (
            <div className="flex flex-col gap-2" data-testid="ai-trial-result">
              {!trialRun.ok && (
                <p role="alert" className="text-sm text-theme-danger flex items-center gap-1">
                  <TriangleAlert className="w-4 h-4" aria-hidden="true" />
                  {t("ai.chain.trial.failed", {
                    step: (trialRun.failed_step ?? 0) + 1,
                    text: t(`ai.errors.${trialRun.code}`, { defaultValue: trialRun.code ?? "" }),
                  })}
                </p>
              )}
              <p className="text-xs text-theme-text-muted">{t("ai.chain.trial.tokens", { tokens: trialRun.total_tokens })}</p>
              {trialRun.steps.map((s) => (
                <details key={s.index} className="border border-theme-border rounded-xl px-4 py-2 bg-theme-surface-2"
                  data-testid={`ai-trial-step-${s.index}`}>
                  <summary className="cursor-pointer text-sm font-medium text-theme-text">
                    {t("ai.chain.stepTitle", { n: s.index + 1, name: s.name || roleLabel(s.role) })}
                    <span className="text-xs text-theme-text-muted font-normal">
                      {" · "}{s.provider_name} · {s.model} · {s.input_tokens + s.output_tokens} Tokens
                    </span>
                  </summary>
                  <pre className="text-xs whitespace-pre-wrap mt-2 text-theme-text">{s.output}</pre>
                </details>
              ))}
              {trialRun.result != null && (
                <details open className="border border-theme-border rounded-xl px-4 py-2" data-testid="ai-trial-final">
                  <summary className="cursor-pointer text-sm font-medium text-theme-text">{t("ai.chain.trial.final")}</summary>
                  <pre className="text-xs whitespace-pre-wrap mt-2 text-theme-text">{JSON.stringify(trialRun.result, null, 2)}</pre>
                </details>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
