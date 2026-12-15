// Pflege einer Review-Liste (Bad-Words oder Checkliste), je Sprache. Lesen: alle; Aendern: Admin/Editor.
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Pencil, Plus, RotateCcw, Trash2 } from "lucide-react";
import { reviewsApi, type ReviewLanguage, type ReviewListEntry, type ReviewListKind } from "../../api/client";
import { ApiError } from "../../api/ApiError";
import { useAuthStore } from "../../store/authStore";
import { useToastStore } from "../Toast";

interface Draft { id: number | null; term: string; hint: string; active: boolean }
const EMPTY: Draft = { id: null, term: "", hint: "", active: true };

export default function ReviewListEditor({ kind }: { kind: ReviewListKind }) {
  const { t, i18n } = useTranslation();
  const user = useAuthStore((s) => s.user);
  const canWrite = user?.role === "admin" || user?.role === "editor";
  const addToast = useToastStore((s) => s.add);
  const [language, setLanguage] = useState<ReviewLanguage>(i18n.language.startsWith("en") ? "en" : "de");
  const [entries, setEntries] = useState<ReviewListEntry[] | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [error, setError] = useState<string | null>(null);
  const base = kind === "badword" ? "reviews.badwords" : "reviews.checklist";
  const fail = (e: unknown) => setError(e instanceof ApiError ? e.message : String(e));

  const load = useCallback(() => {
    reviewsApi.list(kind, language).then(setEntries).catch((e) => { setEntries([]); fail(e); });
  }, [kind, language]);
  useEffect(() => { setEntries(null); setDraft(null); load(); }, [load]);

  const save = async () => {
    if (!draft || !draft.term.trim()) return;
    setError(null);
    try {
      if (draft.id === null) {
        await reviewsApi.create({ kind, language, term: draft.term.trim(), hint: draft.hint.trim(), active: draft.active });
      } else {
        await reviewsApi.update(draft.id, { term: draft.term.trim(), hint: draft.hint.trim(), active: draft.active });
      }
      setDraft(null);
      load();
    } catch (e) {
      fail(e);
    }
  };

  const toggle = async (e: ReviewListEntry) => {
    setError(null);
    try {
      await reviewsApi.update(e.id, { term: e.term, hint: e.hint, active: !e.active });
      load();
    } catch (err) {
      fail(err);
    }
  };

  const remove = async (e: ReviewListEntry) => {
    if (!window.confirm(t("reviews.deleteConfirm", { term: e.term }))) return;
    setError(null);
    try {
      await reviewsApi.remove(e.id);
      load();
    } catch (err) {
      fail(err);
    }
  };

  const restore = async () => {
    setError(null);
    try {
      const { added } = await reviewsApi.restoreDefaults(kind, language);
      addToast(t("reviews.restored", { count: added }), "success");
      load();
    } catch (e) {
      fail(e);
    }
  };

  return (
    <section className="card bg-theme-surface p-4 space-y-3" data-testid={`review-list-${kind}`}>
      <p className="text-sm text-theme-text-secondary">{t(`${base}.intro`)}</p>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm">
          <span className="field-label">{t("reviews.language")}</span>
          <select className="input" value={language} onChange={(e) => setLanguage(e.target.value as ReviewLanguage)}>
            <option value="de">{t("reviews.languages.de")}</option>
            <option value="en">{t("reviews.languages.en")}</option>
          </select>
        </label>
        {canWrite && draft === null && (
          <button type="button" className="btn-primary text-sm" onClick={() => setDraft(EMPTY)} data-testid="review-entry-new">
            <Plus className="w-4 h-4" aria-hidden="true" />{t(`${base}.add`)}
          </button>
        )}
        {canWrite && (
          <button type="button" className="btn-secondary text-sm" onClick={() => void restore()} title={t("reviews.restoreTitle")}>
            <RotateCcw className="w-4 h-4" aria-hidden="true" />{t("reviews.restore")}
          </button>
        )}
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm">{error}</div>}

      {draft && (
        <form className="rounded-lg border border-theme-border bg-theme-surface-2 p-3 grid gap-2" data-testid="review-entry-form"
          onSubmit={(e) => { e.preventDefault(); void save(); }}>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t(`${base}.term`)}</span>
            <input className="input" value={draft.term} maxLength={300} autoFocus required
              onChange={(e) => setDraft({ ...draft, term: e.target.value })} />
          </label>
          {kind === "badword" && <p className="text-xs text-theme-text-muted">{t("reviews.badwords.wildcardHint")}</p>}
          <label className="flex flex-col gap-1">
            <span className="field-label">{t(`${base}.hint`)}</span>
            <textarea className="input" rows={2} value={draft.hint} maxLength={2000}
              onChange={(e) => setDraft({ ...draft, hint: e.target.value })} />
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={draft.active} onChange={(e) => setDraft({ ...draft, active: e.target.checked })} />
            {t("reviews.active")}
          </label>
          <div className="flex gap-2 justify-end">
            <button type="button" className="btn-secondary text-sm" onClick={() => setDraft(null)}>{t("reviews.cancel")}</button>
            <button type="submit" className="btn-primary text-sm" disabled={!draft.term.trim()} data-testid="review-entry-save">
              {t("reviews.save")}
            </button>
          </div>
        </form>
      )}

      {entries === null ? (
        <p className="text-sm text-theme-text-muted animate-pulse">{t("reviews.loading")}</p>
      ) : entries.length === 0 ? (
        <p className="text-sm text-theme-text-muted">{t("reviews.empty")}</p>
      ) : (
        <table className="w-full text-sm" data-testid="review-entries">
          <thead>
            <tr className="text-left text-theme-text-secondary border-b border-theme-border">
              <th scope="col" className="py-1.5 pr-3">{t(`${base}.term`)}</th>
              <th scope="col" className="py-1.5 pr-3">{t(`${base}.hint`)}</th>
              <th scope="col" className="py-1.5 pr-3">{t("reviews.active")}</th>
              <th scope="col" className="py-1.5 pr-3">{t("reviews.origin.label")}</th>
              {canWrite && <th scope="col" className="py-1.5"><span className="sr-only">{t("reviews.actions")}</span></th>}
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.id} className={"border-b border-theme-border align-top" + (e.active ? "" : " opacity-60")}
                data-testid={`review-entry-${e.id}`}>
                <td className="py-1.5 pr-3 font-medium text-theme-text whitespace-nowrap">{e.term}</td>
                <td className="py-1.5 pr-3 text-theme-text-secondary">{e.hint}</td>
                <td className="py-1.5 pr-3">
                  <input type="checkbox" checked={e.active} disabled={!canWrite} onChange={() => void toggle(e)}
                    aria-label={t("reviews.activeNamed", { term: e.term })} />
                </td>
                <td className="py-1.5 pr-3 text-xs text-theme-text-muted whitespace-nowrap">{t(`reviews.origin.${e.origin}`)}</td>
                {canWrite && (
                  <td className="py-1.5 whitespace-nowrap text-right">
                    <button type="button" className="p-1 rounded hover:bg-theme-surface-hover" title={t("reviews.editNamed", { term: e.term })}
                      aria-label={t("reviews.editNamed", { term: e.term })}
                      onClick={() => setDraft({ id: e.id, term: e.term, hint: e.hint, active: e.active })}>
                      <Pencil className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button type="button" className="p-1 rounded hover:bg-theme-surface-hover text-theme-danger"
                      title={t("reviews.deleteNamed", { term: e.term })} aria-label={t("reviews.deleteNamed", { term: e.term })}
                      onClick={() => void remove(e)}>
                      <Trash2 className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
