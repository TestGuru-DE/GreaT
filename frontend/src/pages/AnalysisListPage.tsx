// Anforderungs-Analyse: Liste der Analysen; Admin/Editor legen neue an.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { FileSearch, Plus, Trash2 } from "lucide-react";
import { analysisApi, type AiAnalysisSummary } from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { analysisErrorText } from "../components/analysis/analysisErrors";

export default function AnalysisListPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { formatDate } = useFormattedDate();
  const user = useAuthStore((s) => s.user);
  const canWrite = user?.role === "admin" || user?.role === "editor";
  const [items, setItems] = useState<AiAnalysisSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({ title: "", language: (i18n.language.startsWith("en") ? "en" : "de") as "de" | "en" });

  useEffect(() => {
    analysisApi.list().then(setItems).catch((e) => { setItems([]); setError(analysisErrorText(e, t)); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const create = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!form.title.trim()) return;
    setError(null);
    try {
      const a = await analysisApi.create({ title: form.title.trim(), language: form.language });
      navigate(`/analysis/${a.id}`);
    } catch (e) {
      setError(analysisErrorText(e, t));
    }
  };

  const remove = async (a: AiAnalysisSummary) => {
    if (!window.confirm(t("analysis.deleteConfirm", { title: a.title }))) return;
    setError(null);
    try {
      await analysisApi.remove(a.id);
      setItems((items ?? []).filter((x) => x.id !== a.id));
    } catch (e) {
      setError(analysisErrorText(e, t));
    }
  };

  return (
    <main className="page">
      <header className="page-header">
        <h1 className="page-title text-theme-text flex items-center gap-2">
          <FileSearch className="w-6 h-6" aria-hidden="true" />{t("analysis.title")}
        </h1>
        {canWrite && !creating && (
          <button type="button" className="btn-primary text-sm" onClick={() => setCreating(true)} data-testid="analysis-new">
            <Plus className="w-4 h-4" aria-hidden="true" />{t("analysis.new")}
          </button>
        )}
      </header>
      <p className="text-sm text-theme-text-secondary mb-4">{t("analysis.intro")}</p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}

      {creating && (
        <form className="card bg-theme-surface p-4 mb-4 flex flex-wrap gap-3 items-end" onSubmit={(e) => void create(e)}
          data-testid="analysis-create-form" data-tour="analysis-create">
          <label className="flex flex-col gap-1 flex-1 min-w-[16rem]">
            <span className="field-label">{t("analysis.fields.title")}</span>
            <input className="input" value={form.title} maxLength={200} autoFocus required
              onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("analysis.fields.language")}</span>
            <select className="input" value={form.language}
              onChange={(e) => setForm({ ...form, language: e.target.value as "de" | "en" })}>
              <option value="de">{t("analysis.languages.de")}</option>
              <option value="en">{t("analysis.languages.en")}</option>
            </select>
          </label>
          <button type="submit" className="btn-primary text-sm" disabled={!form.title.trim()}>{t("analysis.create")}</button>
          <button type="button" className="btn-secondary text-sm" onClick={() => setCreating(false)}>{t("analysis.cancel")}</button>
        </form>
      )}

      {items === null ? (
        <p className="text-sm text-theme-text-muted">{t("analysis.loading")}</p>
      ) : items.length === 0 ? (
        <div className="card bg-theme-surface p-6 text-sm text-theme-text-muted" data-testid="analysis-empty">
          {canWrite ? t("analysis.emptyWriter") : t("analysis.emptyReader")}
        </div>
      ) : (
        <ul className="flex flex-col gap-2" data-testid="analysis-list">
          {items.map((a) => (
            <li key={a.id} className="card bg-theme-surface px-4 py-3 flex items-center gap-3" data-testid={`analysis-${a.id}`}>
              <div className="flex-1 min-w-0">
                <Link to={`/analysis/${a.id}`} className="text-sm font-medium text-theme-text hover:underline">{a.title}</Link>
                <p className="text-xs text-theme-text-muted mt-0.5">
                  {t("analysis.meta", {
                    count: a.requirement_count, user: a.created_by_name ?? "–", date: formatDate(a.updated_at),
                  })}
                  {" · "}{t(`analysis.languages.${a.language}`)}
                </p>
              </div>
              {(user?.role === "admin" || (canWrite && a.created_by === user?.user_id)) && (
                <button type="button" className="btn-secondary btn-icon !p-1.5 !border-theme-danger-border !text-theme-danger"
                  onClick={() => void remove(a)} title={t("analysis.delete")} aria-label={t("analysis.delete")}>
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
