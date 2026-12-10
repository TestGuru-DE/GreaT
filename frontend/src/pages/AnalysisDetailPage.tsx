// Anforderungs-Analyse: eine Analyse mit Import und Anforderungsbaum.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Pencil } from "lucide-react";
import { analysisApi, splitsApi, type AiAnalysis, type AiRequirement } from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import ImportPanel from "../components/analysis/ImportPanel";
import RequirementTree from "../components/analysis/RequirementTree";
import RunList from "../components/analysis/RunList";
import RunStartPanel from "../components/analysis/RunStartPanel";
import { analysisErrorText } from "../components/analysis/analysisErrors";
import { reviewErrorText } from "../components/review/reviewErrors";

export default function AnalysisDetailPage() {
  const { t } = useTranslation();
  const { id } = useParams();
  const navigate = useNavigate();
  const analysisId = Number(id);
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [analysis, setAnalysis] = useState<AiAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [analyzing, setAnalyzing] = useState<AiRequirement[] | null>(null);
  const [form, setForm] = useState({ title: "", description: "", language: "de" as "de" | "en" });

  useEffect(() => {
    analysisApi.get(analysisId).then(setAnalysis).catch((e) => setError(analysisErrorText(e, t)));
  }, [analysisId]); // eslint-disable-line react-hooks/exhaustive-deps

  const startEdit = (a: AiAnalysis) => {
    setForm({ title: a.title, description: a.description ?? "", language: a.language });
    setEditing(true);
  };
  const save = async () => {
    setError(null);
    try {
      setAnalysis(await analysisApi.update(analysisId, {
        title: form.title.trim(), description: form.description.trim() || null, language: form.language,
      }));
      setEditing(false);
    } catch (e) {
      setError(analysisErrorText(e, t));
    }
  };

  return (
    <main className="page">
      <p className="mb-2">
        <Link to="/analysis" className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("analysis.back")}
        </Link>
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!analysis ? (
        !error && <p className="text-sm text-theme-text-muted">{t("analysis.loading")}</p>
      ) : (
        <>
          {editing ? (
            <div className="card bg-theme-surface p-4 mb-4 flex flex-col gap-3" data-testid="analysis-edit">
              <div className="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3">
                <label className="flex flex-col gap-1">
                  <span className="field-label">{t("analysis.fields.title")}</span>
                  <input className="input" value={form.title} maxLength={200} onChange={(e) => setForm({ ...form, title: e.target.value })} />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="field-label">{t("analysis.fields.language")}</span>
                  <select className="input" value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value as "de" | "en" })}>
                    <option value="de">{t("analysis.languages.de")}</option>
                    <option value="en">{t("analysis.languages.en")}</option>
                  </select>
                </label>
              </div>
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("analysis.fields.description")}</span>
                <textarea className="input text-sm" rows={3} maxLength={5000} value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </label>
              <div className="flex gap-2">
                <button type="button" className="btn-primary text-sm" disabled={!form.title.trim()} onClick={() => void save()}
                  data-testid="analysis-edit-save">{t("analysis.save")}</button>
                <button type="button" className="btn-secondary text-sm" onClick={() => setEditing(false)}>{t("analysis.cancel")}</button>
              </div>
            </div>
          ) : (
            <header className="page-header !items-start">
              <div className="min-w-0">
                <h1 className="page-title text-theme-text">{analysis.title}</h1>
                <p className="text-xs text-theme-text-muted mt-1">
                  {t(`analysis.languages.${analysis.language}`)}
                  {" · "}{t("analysis.createdBy", { user: analysis.created_by_name ?? "–", date: formatDate(analysis.created_at) })}
                </p>
                {analysis.description && (
                  <p className="text-sm text-theme-text-secondary mt-2 whitespace-pre-wrap">{analysis.description}</p>
                )}
              </div>
              {canWrite && (
                <button type="button" className="btn-secondary text-sm" onClick={() => startEdit(analysis)} data-testid="analysis-edit-start">
                  <Pencil className="w-4 h-4" aria-hidden="true" />{t("analysis.edit")}
                </button>
              )}
            </header>
          )}

          {canWrite && (
            <ImportPanel tourStep onImported={(r: { added: number; analysis: AiAnalysis }) => setAnalysis(r.analysis)}
              importText={(data) => analysisApi.importText(analysisId, data)}
              importFile={(file, mode) => analysisApi.importFile(analysisId, file, mode)} />
          )}
          {canWrite && analyzing && (
            <RunStartPanel key={analyzing.map((r) => r.id).join("-")} analysisId={analysisId} target={{ kind: "values", requirements: analyzing }}
              onClose={() => setAnalyzing(null)} />
          )}
          <RequirementTree analysis={analysis} canWrite={canWrite} onChange={setAnalysis}
            onAnalyze={canWrite ? (r) => setAnalyzing([r]) : undefined}
            onAnalyzeMany={canWrite ? setAnalyzing : undefined}
            onSplitStory={canWrite ? (r) => {
              setError(null);
              splitsApi.create({ requirement_id: r.id }).then((s) => navigate(`/reviews/splits/${s.id}`))
                .catch((e) => setError(reviewErrorText(e, t)));
            } : undefined} />
          <RunList analysisId={analysisId} canWrite={canWrite} />
        </>
      )}
    </main>
  );
}
