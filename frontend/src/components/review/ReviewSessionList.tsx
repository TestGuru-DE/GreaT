// Liste der Reviews (Sammlungen zu pruefender Anforderungen); Admin/Editor legen neue an.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Trash2 } from "lucide-react";
import { reviewsApi, type ReviewLanguage, type ReviewSession } from "../../api/client";
import { useAuthStore } from "../../store/authStore";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import { reviewErrorText } from "./reviewErrors";

export default function ReviewSessionList() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { formatDate } = useFormattedDate();
  const user = useAuthStore((s) => s.user);
  const canWrite = user?.role === "admin" || user?.role === "editor";
  const [items, setItems] = useState<ReviewSession[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({ title: "", language: (i18n.language.startsWith("en") ? "en" : "de") as ReviewLanguage });

  useEffect(() => {
    reviewsApi.listSessions().then(setItems).catch((e) => { setItems([]); setError(reviewErrorText(e, t)); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const create = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!form.title.trim()) return;
    setError(null);
    try {
      const r = await reviewsApi.createSession({ title: form.title.trim(), language: form.language });
      navigate(`/reviews/${r.id}`);
    } catch (e) {
      setError(reviewErrorText(e, t));
    }
  };

  const remove = async (r: ReviewSession) => {
    if (!window.confirm(t("reviews.sessions.deleteConfirm", { title: r.title }))) return;
    setError(null);
    try {
      await reviewsApi.removeSession(r.id);
      setItems((items ?? []).filter((x) => x.id !== r.id));
    } catch (e) {
      setError(reviewErrorText(e, t));
    }
  };

  return (
    <section className="card bg-theme-surface p-4 space-y-3" data-testid="review-sessions">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-sm text-theme-text-secondary flex-1 min-w-[16rem]">{t("reviews.sessions.intro")}</p>
        {canWrite && !creating && (
          <button type="button" className="btn-primary text-sm" onClick={() => setCreating(true)} data-testid="review-session-new">
            <Plus className="w-4 h-4" aria-hidden="true" />{t("reviews.sessions.new")}
          </button>
        )}
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}

      {creating && (
        <form className="rounded-lg border border-theme-border bg-theme-surface-2 p-3 flex flex-wrap gap-3 items-end"
          onSubmit={(e) => void create(e)} data-testid="review-session-form">
          <label className="flex flex-col gap-1 flex-1 min-w-[16rem]">
            <span className="field-label">{t("reviews.sessions.title")}</span>
            <input className="input" value={form.title} maxLength={200} autoFocus required
              onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </label>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("reviews.language")}</span>
            <select className="input" value={form.language}
              onChange={(e) => setForm({ ...form, language: e.target.value as ReviewLanguage })}>
              <option value="de">{t("reviews.languages.de")}</option>
              <option value="en">{t("reviews.languages.en")}</option>
            </select>
          </label>
          <button type="button" className="btn-secondary text-sm" onClick={() => setCreating(false)}>{t("reviews.cancel")}</button>
          <button type="submit" className="btn-primary text-sm" disabled={!form.title.trim()} data-testid="review-session-create">
            {t("reviews.sessions.create")}
          </button>
        </form>
      )}

      {items === null ? (
        <p className="text-sm text-theme-text-muted animate-pulse">{t("reviews.loading")}</p>
      ) : items.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid="review-sessions-empty">{t("reviews.sessions.empty")}</p>
      ) : (
        <ul className="divide-y divide-theme-border">
          {items.map((r) => (
            <li key={r.id} className="py-2 flex items-center gap-3" data-testid={`review-session-${r.id}`}>
              <div className="flex-1 min-w-0">
                <Link to={`/reviews/${r.id}`} className="font-medium text-theme-text hover:underline">{r.title}</Link>
                <p className="text-xs text-theme-text-muted">
                  {t("reviews.sessions.meta", { count: r.item_count, language: t(`reviews.languages.${r.language}`),
                    user: r.created_by_name ?? "–", date: r.updated_at ? formatDate(r.updated_at) : "–" })}
                </p>
              </div>
              {canWrite && (
                <button type="button" className="p-1 rounded hover:bg-theme-surface-hover text-theme-danger"
                  onClick={() => void remove(r)} aria-label={t("reviews.sessions.deleteNamed", { title: r.title })}
                  title={t("reviews.sessions.deleteNamed", { title: r.title })}>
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
