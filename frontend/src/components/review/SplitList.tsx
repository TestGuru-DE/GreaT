// Story-Splitting: Liste der Zerlegungen; Admin/Editor legen aus eingefuegtem Text eine neue an.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Scissors, Trash2 } from "lucide-react";
import { splitsApi, type ReviewLanguage, type SplitPattern, type StorySplit } from "../../api/client";
import { useAuthStore } from "../../store/authStore";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import { reviewErrorText } from "./reviewErrors";
import { ReviewRunBadge } from "./ReviewRunParts";
import { PatternPicker } from "./SplitParts";

export default function SplitList() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { formatDate } = useFormattedDate();
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [items, setItems] = useState<StorySplit[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    title: "", text: "", patterns: [] as SplitPattern[],
    language: (i18n.language.startsWith("en") ? "en" : "de") as ReviewLanguage,
  });

  useEffect(() => {
    splitsApi.list().then(setItems).catch((e) => { setItems([]); setError(reviewErrorText(e, t)); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const create = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!form.text.trim()) return;
    setError(null);
    try {
      const s = await splitsApi.create({ title: form.title.trim(), text: form.text, language: form.language, patterns: form.patterns });
      navigate(`/reviews/splits/${s.id}`);
    } catch (e) {
      setError(reviewErrorText(e, t));
    }
  };

  const remove = async (s: StorySplit) => {
    if (!window.confirm(t("reviews.split.deleteConfirm", { title: s.title }))) return;
    setError(null);
    try {
      await splitsApi.remove(s.id);
      setItems((items ?? []).filter((x) => x.id !== s.id));
    } catch (e) {
      setError(reviewErrorText(e, t));
    }
  };

  const source = (s: StorySplit) => s.source_kind === "text" ? t("reviews.split.source.text")
    : t(`reviews.split.source.${s.source_kind}`, { label: s.source_label ?? "–" });

  return (
    <section className="card bg-theme-surface p-4 space-y-3" data-testid="split-list">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-sm text-theme-text-secondary flex-1 min-w-[16rem]">{t("reviews.split.intro")}</p>
        {canWrite && !creating && (
          <button type="button" className="btn-primary text-sm" onClick={() => setCreating(true)} data-testid="split-new">
            <Plus className="w-4 h-4" aria-hidden="true" />{t("reviews.split.new")}
          </button>
        )}
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}

      {creating && (
        <form className="rounded-lg border border-theme-border bg-theme-surface-2 p-3 flex flex-col gap-3"
          onSubmit={(e) => void create(e)} data-testid="split-form">
          <div className="flex flex-wrap gap-3 items-end">
            <label className="flex flex-col gap-1 flex-1 min-w-[16rem]">
              <span className="field-label">{t("reviews.split.titleLabel")}</span>
              <input className="input" value={form.title} maxLength={300} placeholder={t("reviews.split.titlePlaceholder")}
                onChange={(e) => setForm({ ...form, title: e.target.value })} data-testid="split-form-title" />
            </label>
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("reviews.language")}</span>
              <select className="input" value={form.language}
                onChange={(e) => setForm({ ...form, language: e.target.value as ReviewLanguage })}>
                <option value="de">{t("reviews.languages.de")}</option>
                <option value="en">{t("reviews.languages.en")}</option>
              </select>
            </label>
          </div>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("reviews.split.storyLabel")}</span>
            <textarea className="input min-h-[8rem]" value={form.text} maxLength={20000} required autoFocus
              placeholder={t("reviews.split.storyPlaceholder")} data-testid="split-form-text"
              onChange={(e) => setForm({ ...form, text: e.target.value })} />
          </label>
          <PatternPicker value={form.patterns} onChange={(patterns) => setForm({ ...form, patterns })} />
          <div className="flex gap-2">
            <button type="button" className="btn-secondary text-sm" onClick={() => setCreating(false)}>{t("reviews.cancel")}</button>
            <button type="submit" className="btn-primary text-sm" disabled={!form.text.trim()} data-testid="split-create">
              <Scissors className="w-4 h-4" aria-hidden="true" />{t("reviews.split.create")}
            </button>
          </div>
        </form>
      )}

      {items === null ? (
        <p className="text-sm text-theme-text-muted animate-pulse">{t("reviews.loading")}</p>
      ) : items.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid="split-list-empty">{t("reviews.split.empty")}</p>
      ) : (
        <ul className="divide-y divide-theme-border">
          {items.map((s) => (
            <li key={s.id} className="py-2 flex items-center gap-3" data-testid={`split-${s.id}`}>
              <div className="flex-1 min-w-0">
                <Link to={`/reviews/splits/${s.id}`} className="font-medium text-theme-text hover:underline">{s.title}</Link>
                <p className="text-xs text-theme-text-muted flex flex-wrap items-center gap-1.5">
                  {s.last_run && <ReviewRunBadge run={s.last_run} />}
                  <span>
                    {[source(s), s.last_run?.status === "done" ? t("reviews.split.partCount", { count: s.last_run.part_count }) : null,
                      s.created_by_name, s.updated_at ? formatDate(s.updated_at) : null].filter(Boolean).join(" · ")}
                  </span>
                </p>
              </div>
              {canWrite && (
                <button type="button" className="p-1 rounded hover:bg-theme-surface-hover text-theme-danger" disabled={s.running}
                  onClick={() => void remove(s)} aria-label={t("reviews.split.deleteNamed", { title: s.title })}
                  title={t("reviews.split.deleteNamed", { title: s.title })}>
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
