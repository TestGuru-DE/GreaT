// KI-Anbindung in den Einstellungen (nur Admins): Anbieter mit verschluesseltem API-Key,
// Datenschutz-Freigabe, Nutzung je Benutzer, Verbindungstest, Kostenlimits und Aufrufprotokoll.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { CircleCheck, Pencil, Plus, Sparkles, Trash2, TriangleAlert, Wifi } from "lucide-react";
import {
  aiApi, type AiKind, type AiLogEntry, type AiProvider, type AiProviderInput, type AiSettings, type AiTestResult,
} from "../api/client";
import { usersApi, type AppUser } from "../api/usersApi";
import { useAuthStore } from "../store/authStore";

export const AI_KINDS: AiKind[] = ["openai", "azure_openai", "anthropic", "gemini", "mistral", "openai_compatible"];
const CLOUD_KINDS: AiKind[] = ["openai", "azure_openai", "anthropic", "gemini", "mistral"];

// Nur Vorschlaege; jedes Modell des Anbieters kann frei eingetragen werden
const MODEL_SUGGESTIONS: Record<AiKind, string[]> = {
  openai: ["gpt-4.1", "gpt-4.1-mini", "gpt-4o", "gpt-4o-mini"],
  azure_openai: [],
  anthropic: ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"],
  gemini: ["gemini-2.5-pro", "gemini-2.5-flash"],
  mistral: ["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest"],
  openai_compatible: ["llama3.1", "qwen2.5", "mistral-nemo"],
};

const EMPTY: AiProviderInput = {
  name: "", kind: "openai", model: "", base_url: "", api_version: "", api_key: "", clear_key: false,
  approved: false, available_to_all: true, user_ids: [], temperature: 0.2,
};

function errorText(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}

export default function AiSettingsCard() {
  const { t, i18n } = useTranslation();
  const isAdmin = useAuthStore((s) => s.user?.role === "admin");
  const [providers, setProviders] = useState<AiProvider[] | null>(null);
  const [settings, setSettings] = useState<AiSettings | null>(null);
  const [limits, setLimits] = useState({ per_analysis: "0", per_month: "0" });
  const [users, setUsers] = useState<AppUser[]>([]);
  const [log, setLog] = useState<AiLogEntry[]>([]);
  const [editing, setEditing] = useState<{ id: number | null; form: AiProviderInput; provider?: AiProvider } | null>(null);
  const [tests, setTests] = useState<Record<number, AiTestResult | "running">>({});
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const loadLog = () => aiApi.log(50).then(setLog).catch(() => undefined);

  useEffect(() => {
    if (!isAdmin) return;
    aiApi.listProviders().then(setProviders).catch((e) => setError(errorText(e)));
    aiApi.getSettings().then((s) => {
      setSettings(s);
      setLimits({ per_analysis: String(s.limits.per_analysis), per_month: String(s.limits.per_month) });
    }).catch((e) => setError(errorText(e)));
    usersApi.list().then(setUsers).catch(() => setUsers([]));
    loadLog();
  }, [isAdmin]);

  if (!isAdmin || providers === null) return null;

  const kindLabel = (k: AiKind) => t(`ai.kinds.${k}`);
  const fmt = (n: number) => n.toLocaleString(i18n.language);

  function startNew() {
    setEditing({ id: null, form: { ...EMPTY } });
    setMsg(null);
  }

  function startEdit(p: AiProvider) {
    setEditing({
      id: p.id, provider: p,
      form: {
        name: p.name, kind: p.kind, model: p.model, base_url: p.base_url ?? "", api_version: p.api_version ?? "",
        api_key: "", clear_key: false, approved: p.approved, available_to_all: p.available_to_all, user_ids: p.user_ids,
        temperature: p.temperature ?? null,
      },
    });
    setMsg(null);
  }

  function patch(change: Partial<AiProviderInput>) {
    setEditing((cur) => (cur ? { ...cur, form: { ...cur.form, ...change } } : cur));
  }

  async function save() {
    if (!editing) return;
    setError(null);
    try {
      const saved = editing.id === null
        ? await aiApi.createProvider(editing.form)
        : await aiApi.updateProvider(editing.id, editing.form);
      setProviders((prev) => {
        const rest = (prev ?? []).filter((p) => p.id !== saved.id);
        return [...rest, saved].sort((a, b) => a.name.localeCompare(b.name));
      });
      setEditing(null);
      setMsg(t("ai.saved", { name: saved.name }));
    } catch (e) {
      setError(errorText(e));
    }
  }

  async function remove(p: AiProvider) {
    if (!confirm(t("ai.deleteConfirm", { name: p.name }))) return;
    setError(null);
    try {
      await aiApi.deleteProvider(p.id);
      setProviders((prev) => (prev ?? []).filter((x) => x.id !== p.id));
    } catch (e) {
      setError(errorText(e));
    }
  }

  async function test(p: AiProvider) {
    setTests((cur) => ({ ...cur, [p.id]: "running" }));
    try {
      const result = await aiApi.testProvider(p.id);
      setTests((cur) => ({ ...cur, [p.id]: result }));
    } catch (e) {
      setTests((cur) => ({ ...cur, [p.id]: { ok: false, code: errorText(e) } }));
    }
    loadLog();
  }

  async function saveLimits() {
    setError(null);
    const per_analysis = Math.max(0, parseInt(limits.per_analysis, 10) || 0);
    const per_month = Math.max(0, parseInt(limits.per_month, 10) || 0);
    try {
      const s = await aiApi.saveLimits({ per_analysis, per_month });
      setSettings(s);
      setLimits({ per_analysis: String(s.limits.per_analysis), per_month: String(s.limits.per_month) });
      setMsg(t("ai.limits.saved"));
    } catch (e) {
      setError(errorText(e));
    }
  }

  const form = editing?.form;
  const needsUrl = form && (form.kind === "azure_openai" || form.kind === "openai_compatible");
  const isCloud = form && CLOUD_KINDS.includes(form.kind);

  return (
    <section className="card bg-theme-surface p-6 mb-6" aria-labelledby="ai-title" data-testid="ai-settings">
      <h2 id="ai-title" className="text-xl font-bold text-theme-text mb-1 flex items-center gap-2">
        <Sparkles className="w-5 h-5" aria-hidden="true" />{t("ai.title")}
      </h2>
      <p className="text-sm text-theme-text-secondary mb-4">{t("ai.intro")}</p>

      {msg && <div className="banner banner-success text-sm mb-4">{msg}</div>}
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}

      <h3 className="text-base font-semibold text-theme-text mb-2">{t("ai.providers")}</h3>
      {providers.length === 0 && !editing && (
        <p className="text-sm text-theme-text-muted mb-3" data-testid="ai-empty">{t("ai.empty")}</p>
      )}
      <ul className="flex flex-col gap-2 mb-3">
        {providers.map((p) => {
          const result = tests[p.id];
          return (
            <li key={p.id} className="border border-theme-border rounded-xl px-4 py-3 bg-theme-surface-2" data-testid={`ai-provider-${p.id}`}>
              <div className="flex items-start gap-3 flex-wrap">
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-theme-text">{p.name}</p>
                  <p className="text-xs text-theme-text-muted mt-0.5">
                    {kindLabel(p.kind)} · {p.model}{p.base_url ? ` · ${p.base_url}` : ""}
                    {" · "}{p.has_key ? t("ai.keyStored", { hint: p.key_hint ?? "…" }) : t("ai.noKey")}
                    {" · "}<span data-testid={`ai-temperature-${p.id}`}>{p.temperature == null
                      ? t("ai.temperatureDefault") : t("ai.temperatureValue", { value: p.temperature.toLocaleString(i18n.language) })}</span>
                  </p>
                  <div className="flex gap-1 flex-wrap mt-1.5">
                    <span className="badge">{p.cloud ? t("ai.cloud") : t("ai.local")}</span>
                    <span className="badge" data-testid={`ai-approved-${p.id}`}>
                      {p.approved ? t("ai.approved") : t("ai.notApproved")}
                    </span>
                    <span className="badge">
                      {p.available_to_all ? t("ai.allUsers") : t("ai.someUsers", { count: p.user_ids.length })}
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button type="button" className="btn-secondary text-xs !px-2 !py-1" onClick={() => void test(p)}
                    disabled={result === "running"} data-testid={`ai-test-${p.id}`}>
                    <Wifi className="w-4 h-4" aria-hidden="true" />
                    {result === "running" ? t("ai.testing") : t("ai.test")}
                  </button>
                  <button type="button" className="btn-secondary btn-icon !p-1.5" onClick={() => startEdit(p)}
                    title={t("ai.edit")} aria-label={t("ai.edit")}><Pencil className="w-4 h-4" aria-hidden="true" /></button>
                  <button type="button" className="btn-secondary btn-icon !p-1.5 !border-theme-danger-border !text-theme-danger"
                    onClick={() => void remove(p)} title={t("ai.delete")} aria-label={t("ai.delete")}>
                    <Trash2 className="w-4 h-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
              {result && result !== "running" && (
                <p className={`text-xs mt-2 flex items-center gap-1 ${result.ok ? "text-theme-success" : "text-theme-danger"}`}
                  role="status" data-testid={`ai-test-result-${p.id}`}>
                  {result.ok
                    ? <><CircleCheck className="w-4 h-4" aria-hidden="true" />{t("ai.testOk", { tokens: (result.input_tokens ?? 0) + (result.output_tokens ?? 0) })}</>
                    : <><TriangleAlert className="w-4 h-4" aria-hidden="true" />{t(`ai.errors.${result.code}`, { defaultValue: result.code ?? "" })}</>}
                </p>
              )}
            </li>
          );
        })}
      </ul>

      {!editing && (
        <button type="button" className="btn-secondary text-sm mb-6" onClick={startNew} data-testid="ai-add">
          <Plus className="w-4 h-4" aria-hidden="true" />{t("ai.add")}
        </button>
      )}

      {editing && form && (
        <form className="border border-theme-border rounded-xl p-4 mb-6 flex flex-col gap-3" data-testid="ai-form"
          onSubmit={(e) => { e.preventDefault(); void save(); }}>
          <h3 className="text-base font-semibold text-theme-text">
            {editing.id === null ? t("ai.add") : t("ai.editTitle", { name: editing.provider?.name })}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <label>
              <span className="field-label">{t("ai.fields.name")}</span>
              <input className="input" value={form.name} onChange={(e) => patch({ name: e.target.value })} required maxLength={100} />
            </label>
            <label>
              <span className="field-label">{t("ai.fields.kind")}</span>
              <select className="input" value={form.kind} onChange={(e) => patch({ kind: e.target.value as AiKind })}>
                {AI_KINDS.map((k) => <option key={k} value={k}>{kindLabel(k)}</option>)}
              </select>
            </label>
            <label>
              <span className="field-label">{form.kind === "azure_openai" ? t("ai.fields.deployment") : t("ai.fields.model")}</span>
              <input className="input" value={form.model} onChange={(e) => patch({ model: e.target.value })}
                list="ai-model-suggestions" required maxLength={200} />
              <datalist id="ai-model-suggestions">
                {MODEL_SUGGESTIONS[form.kind].map((m) => <option key={m} value={m} />)}
              </datalist>
            </label>
            <label>
              <span className="field-label">{needsUrl ? t("ai.fields.urlRequired") : t("ai.fields.urlOptional")}</span>
              <input className="input" value={form.base_url ?? ""} onChange={(e) => patch({ base_url: e.target.value })}
                placeholder={form.kind === "openai_compatible" ? "http://localhost:11434/v1"
                  : form.kind === "azure_openai" ? "https://<name>.openai.azure.com" : t("ai.fields.urlDefault")}
                required={!!needsUrl} />
            </label>
            <label>
              <span className="field-label">{t("ai.fields.temperature")}</span>
              <input className="input" type="number" min={0} max={form.kind === "anthropic" ? 1 : 2} step={0.1}
                value={form.temperature ?? ""} placeholder={t("ai.fields.temperatureEmpty")} data-testid="ai-temperature"
                onChange={(e) => patch({ temperature: e.target.value === "" ? null : Number(e.target.value) })} />
              <span className="text-xs text-theme-text-muted">{t("ai.fields.temperatureHint")}</span>
            </label>
            {form.kind === "azure_openai" && (
              <label>
                <span className="field-label">{t("ai.fields.apiVersion")}</span>
                <input className="input" value={form.api_version ?? ""} onChange={(e) => patch({ api_version: e.target.value })}
                  placeholder="2024-10-21" />
              </label>
            )}
            <label>
              <span className="field-label">
                {form.kind === "openai_compatible" ? t("ai.fields.keyOptional") : t("ai.fields.key")}
              </span>
              <input className="input" type="password" autoComplete="new-password" value={form.api_key ?? ""}
                onChange={(e) => patch({ api_key: e.target.value, clear_key: false })}
                placeholder={editing.provider?.has_key ? t("ai.fields.keyUnchanged", { hint: editing.provider.key_hint ?? "…" }) : ""}
                data-testid="ai-key" />
              {editing.provider?.has_key && (
                <label className="flex items-center gap-2 text-xs text-theme-text mt-1">
                  <input type="checkbox" checked={!!form.clear_key}
                    onChange={(e) => patch({ clear_key: e.target.checked, api_key: "" })} />
                  {t("ai.fields.clearKey")}
                </label>
              )}
            </label>
          </div>

          <div className={`rounded-lg border p-3 ${isCloud ? "border-theme-warning" : "border-theme-border"}`}>
            <label className="flex items-start gap-2 text-sm text-theme-text">
              <input type="checkbox" checked={form.approved} onChange={(e) => patch({ approved: e.target.checked })}
                className="mt-0.5" data-testid="ai-approve" />
              <span>
                <span className="font-medium">{t("ai.fields.approve")}</span>
                <span className="block text-xs text-theme-text-secondary mt-0.5">
                  {isCloud ? t("ai.privacyCloud", { kind: kindLabel(form.kind) }) : t("ai.privacyLocal")}
                </span>
              </span>
            </label>
          </div>

          <fieldset>
            <legend className="field-label">{t("ai.fields.who")}</legend>
            <label className="flex items-center gap-2 text-sm text-theme-text">
              <input type="checkbox" checked={form.available_to_all}
                onChange={(e) => patch({ available_to_all: e.target.checked })} data-testid="ai-all-users" />
              {t("ai.fields.allUsers")}
            </label>
            {!form.available_to_all && (
              <div className="mt-2 grid gap-1 sm:grid-cols-2" data-testid="ai-user-list">
                {users.filter((u) => u.role !== "admin" && u.role !== "api_user").map((u) => (
                  <label key={u.id} className="flex items-center gap-2 text-sm text-theme-text">
                    <input type="checkbox" checked={form.user_ids.includes(u.id)}
                      onChange={(e) => patch({
                        user_ids: e.target.checked ? [...form.user_ids, u.id] : form.user_ids.filter((id) => id !== u.id),
                      })} />
                    {u.username} <span className="text-xs text-theme-text-muted">({t(`userManagement.roles.${u.role}`, { defaultValue: u.role })})</span>
                  </label>
                ))}
                <p className="text-xs text-theme-text-muted sm:col-span-2">{t("ai.fields.adminsAlways")}</p>
              </div>
            )}
          </fieldset>

          <div className="flex gap-2">
            <button type="submit" className="btn-primary text-sm" data-testid="ai-save">{t("ai.save")}</button>
            <button type="button" className="btn-secondary text-sm" onClick={() => setEditing(null)}>{t("ai.cancel")}</button>
          </div>
        </form>
      )}

      <h3 className="text-base font-semibold text-theme-text mb-1">{t("ai.limits.title")}</h3>
      <p className="text-xs text-theme-text-secondary mb-2">{t("ai.limits.hint")}</p>
      <div className="grid gap-3 sm:grid-cols-2 mb-2">
        <label>
          <span className="field-label">{t("ai.limits.perAnalysis")}</span>
          <input className="input" type="number" min={0} value={limits.per_analysis}
            onChange={(e) => setLimits({ ...limits, per_analysis: e.target.value })} data-testid="ai-limit-analysis" />
        </label>
        <label>
          <span className="field-label">{t("ai.limits.perMonth")}</span>
          <input className="input" type="number" min={0} value={limits.per_month}
            onChange={(e) => setLimits({ ...limits, per_month: e.target.value })} data-testid="ai-limit-month" />
        </label>
      </div>
      <div className="flex items-center gap-3 flex-wrap mb-6">
        <button type="button" className="btn-secondary text-sm" onClick={() => void saveLimits()} data-testid="ai-limits-save">
          {t("ai.limits.save")}
        </button>
        {settings && (
          <span className="text-sm text-theme-text-secondary" data-testid="ai-usage">
            {t("ai.limits.usage", { tokens: fmt(settings.month_usage.total_tokens), calls: settings.month_usage.calls })}
          </span>
        )}
      </div>

      <details>
        <summary className="text-base font-semibold text-theme-text cursor-pointer">{t("ai.log.title")} ({log.length})</summary>
        <p className="text-xs text-theme-text-secondary my-2">{t("ai.log.hint")}</p>
        {log.length === 0 ? (
          <p className="text-sm text-theme-text-muted">{t("ai.log.empty")}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-theme-text" data-testid="ai-log">
              <thead>
                <tr className="text-left text-theme-text-secondary">
                  <th scope="col" className="py-1 pr-2">{t("ai.log.when")}</th>
                  <th scope="col" className="py-1 pr-2">{t("ai.log.user")}</th>
                  <th scope="col" className="py-1 pr-2">{t("ai.log.provider")}</th>
                  <th scope="col" className="py-1 pr-2">{t("ai.log.purpose")}</th>
                  <th scope="col" className="py-1 pr-2 text-right">{t("ai.log.tokens")}</th>
                  <th scope="col" className="py-1">{t("ai.log.result")}</th>
                </tr>
              </thead>
              <tbody>
                {log.map((e) => (
                  <tr key={e.id} className="border-t border-theme-border">
                    <td className="py-1 pr-2 whitespace-nowrap">{new Date(e.created_at).toLocaleString(i18n.language)}</td>
                    <td className="py-1 pr-2">{e.username ?? "—"}</td>
                    <td className="py-1 pr-2">{e.provider_name} · {e.model}</td>
                    <td className="py-1 pr-2">{t(`ai.purposes.${e.purpose}`, { defaultValue: e.purpose })}</td>
                    <td className="py-1 pr-2 text-right">{fmt(e.input_tokens + e.output_tokens)}</td>
                    <td className="py-1">
                      {e.success ? t("ai.log.ok") : t(`ai.errors.${e.error_code}`, { defaultValue: e.error_code ?? "" })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </details>
    </section>
  );
}
