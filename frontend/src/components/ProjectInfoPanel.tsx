// Projektinformationen (angelehnt an ISTQB-Testplan / ISO 29119-3): Beschreibung (Markdown), Testobjekt,
// Testziele und -umfang, Anforderungen mit Link (z. B. Jira), Testumgebung, Beteiligte, Kriterien,
// Projektrisiken und Dateianhaenge. Gespeichert wird ausdruecklich ueber "Speichern".
import { useCallback, useEffect, useId, useMemo, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Download, ExternalLink, Paperclip, Plus, Trash2 } from "lucide-react";
import { projectInfoApi } from "../api/client";
import { ApiError } from "../api/ApiError";
import { useToastStore } from "./Toast";
import type {
  ProjectAttachment, ProjectInfo, ProjectRisk, ProjectRiskLevel, RequirementRef, Stakeholder,
} from "../types";
import { useTourStore } from "../store/tourStore";
import { useListKeys } from "../hooks/useListKeys";

export const EMPTY_PROJECT_INFO: ProjectInfo = {
  description: "", test_object: "", test_object_version: "", objectives: "", scope_in: "", scope_out: "",
  assumptions: "", requirements: [], env_hardware: "", env_software: "", env_network: "", env_test_data: "",
  stakeholders: [], entry_criteria: "", exit_criteria: "", risks: [],
};

type TextKey = {
  [K in keyof ProjectInfo]: ProjectInfo[K] extends string ? K : never
}[keyof ProjectInfo];

const LINK_RE = /^https?:\/\//i;
const isValidLink = (link: string) => !link.trim() || LINK_RE.test(link.trim());

function errorMessage(err: unknown): string {
  if (err instanceof ApiError) return err.message;
  return err instanceof Error ? err.message : String(err);
}

function Section({ title, children, testId }: { title: string; children: ReactNode; testId: string }) {
  return (
    <section className="card p-5 flex flex-col gap-4 min-w-0" data-testid={testId}>
      <h2 className="text-lg font-bold text-theme-text">{title}</h2>
      {children}
    </section>
  );
}

// Beschriftung per id verknuepft (nicht umschliessend), damit der Feldinhalt nicht zum Namen gehoert
function TextField({ label, value, onChange, rows, className }: {
  label: string; value: string; onChange: (v: string) => void; rows?: number; className?: string;
}) {
  const id = useId();
  return (
    <div className={className}>
      <label className="field-label" htmlFor={id}>{label}</label>
      {rows ? (
        <textarea id={id} className="input resize-y" rows={rows} value={value} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input id={id} className="input" value={value} onChange={(e) => onChange(e.target.value)} />
      )}
    </div>
  );
}

const TextArea = (props: { label: string; value: string; onChange: (v: string) => void }) =>
  <TextField {...props} rows={3} />;

interface Column<T> {
  key: keyof T & string;
  label: string;
  render?: (row: T, update: (patch: Partial<T>) => void, index: number) => ReactNode;
  className?: string;
}

// Bearbeitbare Liste (Anforderungen, Beteiligte, Risiken)
function RowList<T extends object>({ rows, columns, empty, addLabel, removeLabel, blank, onChange, testId }: {
  rows: T[]; columns: Column<T>[]; empty: string; addLabel: string; removeLabel: string; blank: T;
  onChange: (rows: T[]) => void; testId: string;
}) {
  const update = (index: number, patch: Partial<T>) =>
    onChange(rows.map((r, i) => (i === index ? { ...r, ...patch } : r)));
  const setField = (index: number, key: keyof T, value: string) => update(index, { [key]: value } as Partial<T>);
  const { keys, removeKey } = useListKeys(rows.length);
  const remove = (index: number) => {
    removeKey(index);
    onChange(rows.filter((_, i) => i !== index));
  };
  return (
    <div className="flex flex-col gap-2" data-testid={testId}>
      {rows.length === 0 && <p className="text-sm text-theme-text-secondary">{empty}</p>}
      {rows.map((row, index) => (
        <div key={keys[index]} className="flex flex-wrap items-start gap-2" data-testid={`${testId}-row`}>
          {columns.map((col) => (
            <div key={col.key} className={col.className ?? "flex-1 min-w-[8rem]"}>
              {col.render ? col.render(row, (p) => update(index, p), index) : (
                <input
                  className="input"
                  aria-label={`${col.label} ${index + 1}`}
                  placeholder={col.label}
                  value={String(row[col.key] ?? "")}
                  onChange={(e) => setField(index, col.key, e.target.value)}
                />
              )}
            </div>
          ))}
          <button
            type="button"
            className="btn-icon btn-ghost"
            title={removeLabel}
            aria-label={`${removeLabel} ${index + 1}`}
            onClick={() => remove(index)}
          >
            <Trash2 className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      ))}
      <div>
        <button type="button" className="btn-secondary" onClick={() => onChange([...rows, { ...blank }])}>
          <Plus className="w-4 h-4" aria-hidden="true" />
          {addLabel}
        </button>
      </div>
    </div>
  );
}

export default function ProjectInfoPanel({ projectId, onDirtyChange }: {
  projectId: number; onDirtyChange?: (dirty: boolean) => void;
}) {
  const { t, i18n } = useTranslation();
  const toast = useToastStore.getState().add;
  const [saved, setSaved] = useState<ProjectInfo>(EMPTY_PROJECT_INFO);
  const [draft, setDraft] = useState<ProjectInfo>(EMPTY_PROJECT_INFO);
  const [attachments, setAttachments] = useState<ProjectAttachment[]>([]);
  const [maxBytes, setMaxBytes] = useState(10 * 1024 * 1024);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [preview, setPreview] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const dirty = useMemo(() => JSON.stringify(draft) !== JSON.stringify(saved), [draft, saved]);
  const linksValid = draft.requirements.every((r) => isValidLink(r.link));

  useEffect(() => { onDirtyChange?.(dirty); }, [dirty, onDirtyChange]);

  // Warnung beim Schliessen/Neuladen des Browsers mit ungespeicherten Aenderungen
  useEffect(() => {
    if (!dirty) return;
    const handler = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ""; };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await projectInfoApi.get(projectId);
      const info = { ...EMPTY_PROJECT_INFO, ...res.info };
      setSaved(info);
      setDraft(info);
      setAttachments(res.attachments);
      setMaxBytes(res.max_attachment_bytes);
      setPreview(Boolean(info.description));
    } catch (err) {
      toast(t("projectInfo.loadError", { message: errorMessage(err) }), "error");
    } finally {
      setLoading(false);
    }
  }, [projectId, t, toast]);

  useEffect(() => { load(); }, [load]);

  const set = <K extends keyof ProjectInfo>(key: K, value: ProjectInfo[K]) =>
    setDraft((d) => ({ ...d, [key]: value }));
  const text = (key: TextKey) => ({ value: draft[key], onChange: (v: string) => set(key, v) });

  async function save() {
    setSaving(true);
    try {
      const res = await projectInfoApi.update(projectId, draft);
      const info = { ...EMPTY_PROJECT_INFO, ...res.info };
      setSaved(info);
      setDraft(info);
      toast(t("projectInfo.saveSuccess"), "success");
      useTourStore.getState().complete("project_info");
    } catch (err) {
      toast(t("projectInfo.saveError", { message: errorMessage(err) }), "error");
    } finally {
      setSaving(false);
    }
  }

  const sizeFormat = useMemo(() => {
    const lang = i18n.language?.startsWith("en") ? "en-US" : "de-DE";
    const b = new Intl.NumberFormat(lang, { style: "unit", unit: "byte" });
    const kb = new Intl.NumberFormat(lang, { style: "unit", unit: "kilobyte", maximumFractionDigits: 1 });
    const mb = new Intl.NumberFormat(lang, { style: "unit", unit: "megabyte", maximumFractionDigits: 1 });
    return (bytes: number) => (bytes >= 1024 * 1024 ? mb.format(bytes / (1024 * 1024))
      : bytes >= 1024 ? kb.format(bytes / 1024) : b.format(bytes));
  }, [i18n.language]);
  const dateFormat = useMemo(
    () => new Intl.DateTimeFormat(i18n.language?.startsWith("en") ? "en-US" : "de-DE", { dateStyle: "medium", timeStyle: "short" }),
    [i18n.language],
  );

  async function upload(files: FileList | null) {
    if (!files || files.length === 0) return;
    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        if (file.size > maxBytes) {
          toast(t("projectInfo.attachment.tooLarge", { name: file.name, size: sizeFormat(maxBytes) }), "error");
          continue;
        }
        try {
          const att = await projectInfoApi.upload(projectId, file);
          setAttachments((list) => [...list, att]);
          toast(t("projectInfo.attachment.uploaded", { name: att.filename }), "success");
        } catch (err) {
          toast(errorMessage(err), "error");
        }
      }
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  async function download(att: ProjectAttachment) {
    try {
      const blob = await projectInfoApi.download(projectId, att.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = att.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  }

  async function remove(att: ProjectAttachment) {
    if (!window.confirm(t("projectInfo.attachment.removeConfirm", { name: att.filename }))) return;
    try {
      await projectInfoApi.remove(projectId, att.id);
      setAttachments((list) => list.filter((a) => a.id !== att.id));
      toast(t("projectInfo.attachment.removed"), "success");
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  }

  if (loading) {
    return <p className="px-6 md:px-8 py-4 text-theme-text-secondary">{t("projectInfo.loading")}</p>;
  }

  const levels: ProjectRiskLevel[] = ["", "low", "medium", "high"];

  return (
    <div className="px-6 md:px-8 py-4 flex flex-col gap-4" data-testid="project-info">
      {/* Leiste mit Speichern/Verwerfen */}
      <div className="card px-5 py-3 flex flex-wrap items-center gap-3 sticky top-2 z-10">
        <span className="text-sm text-theme-text-secondary" data-testid="project-info-status">
          {dirty ? t("projectInfo.unsaved") : t("projectInfo.allSaved")}
        </span>
        <div className="ml-auto flex items-center gap-2">
          <button type="button" className="btn-secondary" disabled={!dirty || saving} onClick={() => setDraft(saved)}>
            {t("projectInfo.discard")}
          </button>
          <button type="button" className="btn-primary" disabled={!dirty || saving || !linksValid} onClick={save}>
            {t("projectInfo.save")}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 items-start">
        <Section title={t("projectInfo.sections.general")} testId="project-info-general">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="field-label !mb-0">{t("projectInfo.fields.description")}</span>
              <div className="segmented ml-auto" role="tablist">
                <button type="button" role="tab" aria-selected={!preview} onClick={() => setPreview(false)}>
                  {t("projectInfo.edit")}
                </button>
                <button type="button" role="tab" aria-selected={preview} onClick={() => setPreview(true)}>
                  {t("projectInfo.preview")}
                </button>
              </div>
            </div>
            {preview ? (
              <div className="rounded-xl border border-theme-border p-3 text-sm text-theme-text min-h-[6rem] project-info-markdown"
                data-testid="project-info-description-preview">
                {draft.description.trim() ? (
                  <ReactMarkdown remarkPlugins={[remarkGfm]} components={{
                    a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-theme-link underline">{children}</a>,
                  }}>
                    {draft.description}
                  </ReactMarkdown>
                ) : (
                  <span className="text-theme-text-secondary">{t("projectInfo.previewEmpty")}</span>
                )}
              </div>
            ) : (
              <textarea
                className="input resize-y font-mono text-sm"
                rows={8}
                aria-label={t("projectInfo.fields.description")}
                value={draft.description}
                onChange={(e) => set("description", e.target.value)}
              />
            )}
            <p className="text-xs text-theme-text-secondary mt-1">{t("projectInfo.descriptionHint")}</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-[1fr_10rem] gap-3">
            <TextField label={t("projectInfo.fields.testObject")} {...text("test_object")} />
            <TextField label={t("projectInfo.fields.testObjectVersion")} {...text("test_object_version")} />
          </div>
          <TextArea label={t("projectInfo.fields.objectives")} {...text("objectives")} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <TextArea label={t("projectInfo.fields.scopeIn")} {...text("scope_in")} />
            <TextArea label={t("projectInfo.fields.scopeOut")} {...text("scope_out")} />
          </div>
          <TextArea label={t("projectInfo.fields.assumptions")} {...text("assumptions")} />
        </Section>

        <div className="flex flex-col gap-4 min-w-0">
          <Section title={t("projectInfo.sections.requirements")} testId="project-info-requirements">
            <RowList<RequirementRef>
              testId="requirements"
              rows={draft.requirements}
              onChange={(rows) => set("requirements", rows)}
              blank={{ id: "", title: "", link: "" }}
              empty={t("projectInfo.requirement.empty")}
              addLabel={t("projectInfo.requirement.add")}
              removeLabel={t("projectInfo.requirement.remove")}
              columns={[
                { key: "id", label: t("projectInfo.requirement.id"), className: "w-28" },
                { key: "title", label: t("projectInfo.requirement.title") },
                {
                  key: "link", label: t("projectInfo.requirement.link"), className: "flex-[1.4] min-w-[10rem]",
                  render: (row, update, index) => {
                    const valid = isValidLink(row.link);
                    return (
                      <div>
                        <div className="flex items-center gap-1">
                          <input
                            className={"input" + (valid ? "" : " !border-theme-danger-border")}
                            aria-label={`${t("projectInfo.requirement.link")} ${index + 1}`}
                            aria-invalid={!valid}
                            placeholder={t("projectInfo.requirement.linkPlaceholder")}
                            value={row.link}
                            onChange={(e) => update({ link: e.target.value })}
                          />
                          {row.link.trim() && valid && (
                            <a className="btn-icon btn-ghost" href={row.link.trim()} target="_blank" rel="noopener noreferrer"
                              title={t("projectInfo.requirement.open")} aria-label={t("projectInfo.requirement.open")}>
                              <ExternalLink className="w-4 h-4" aria-hidden="true" />
                            </a>
                          )}
                        </div>
                        {!valid && <p className="text-xs text-theme-danger mt-1">{t("projectInfo.requirement.linkInvalid")}</p>}
                      </div>
                    );
                  },
                },
              ]}
            />
          </Section>

          <Section title={t("projectInfo.sections.attachments")} testId="project-info-attachments">
            <p className="text-xs text-theme-text-secondary">
              {t("projectInfo.attachment.hint", { size: sizeFormat(maxBytes) })}
            </p>
            {attachments.length === 0 ? (
              <p className="text-sm text-theme-text-secondary">{t("projectInfo.attachment.empty")}</p>
            ) : (
              <ul className="flex flex-col divide-y divide-theme-border">
                {attachments.map((att) => (
                  <li key={att.id} className="flex items-center gap-3 py-2" data-testid="attachment-row">
                    <Paperclip className="w-4 h-4 text-theme-text-secondary flex-none" aria-hidden="true" />
                    <span className="flex-1 min-w-0 truncate text-sm text-theme-text" title={att.filename}>{att.filename}</span>
                    <span className="text-xs text-theme-text-secondary tabular-nums">{sizeFormat(att.size)}</span>
                    <span className="text-xs text-theme-text-secondary hidden sm:inline">{dateFormat.format(new Date(att.created_at))}</span>
                    <button type="button" className="btn-icon btn-ghost" onClick={() => download(att)}
                      title={t("projectInfo.attachment.download")} aria-label={`${t("projectInfo.attachment.download")} ${att.filename}`}>
                      <Download className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button type="button" className="btn-icon btn-ghost" onClick={() => remove(att)}
                      title={t("projectInfo.attachment.remove")} aria-label={`${t("projectInfo.attachment.remove")} ${att.filename}`}>
                      <Trash2 className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
            <div>
              <input ref={fileInput} type="file" multiple className="hidden" data-testid="attachment-input"
                onChange={(e) => upload(e.target.files)} />
              <button type="button" className="btn-secondary" disabled={uploading} onClick={() => fileInput.current?.click()}>
                <Paperclip className="w-4 h-4" aria-hidden="true" />
                {t("projectInfo.attachment.upload")}
              </button>
            </div>
          </Section>
        </div>

        <Section title={t("projectInfo.sections.environment")} testId="project-info-environment">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <TextArea label={t("projectInfo.fields.envHardware")} {...text("env_hardware")} />
            <TextArea label={t("projectInfo.fields.envSoftware")} {...text("env_software")} />
            <TextArea label={t("projectInfo.fields.envNetwork")} {...text("env_network")} />
            <TextArea label={t("projectInfo.fields.envTestData")} {...text("env_test_data")} />
          </div>
        </Section>

        <Section title={t("projectInfo.sections.stakeholders")} testId="project-info-stakeholders">
          <RowList<Stakeholder>
            testId="stakeholders"
            rows={draft.stakeholders}
            onChange={(rows) => set("stakeholders", rows)}
            blank={{ name: "", role: "", contact: "" }}
            empty={t("projectInfo.stakeholder.empty")}
            addLabel={t("projectInfo.stakeholder.add")}
            removeLabel={t("projectInfo.stakeholder.remove")}
            columns={[
              { key: "name", label: t("projectInfo.stakeholder.name") },
              { key: "role", label: t("projectInfo.stakeholder.role") },
              { key: "contact", label: t("projectInfo.stakeholder.contact") },
            ]}
          />
        </Section>

        <Section title={t("projectInfo.sections.criteria")} testId="project-info-criteria">
          <TextArea label={t("projectInfo.fields.entryCriteria")} {...text("entry_criteria")} />
          <TextArea label={t("projectInfo.fields.exitCriteria")} {...text("exit_criteria")} />
        </Section>

        <Section title={t("projectInfo.sections.risks")} testId="project-info-risks">
          <RowList<ProjectRisk>
            testId="risks"
            rows={draft.risks}
            onChange={(rows) => set("risks", rows)}
            blank={{ risk: "", level: "", mitigation: "" }}
            empty={t("projectInfo.risk.empty")}
            addLabel={t("projectInfo.risk.add")}
            removeLabel={t("projectInfo.risk.remove")}
            columns={[
              { key: "risk", label: t("projectInfo.risk.risk") },
              {
                key: "level", label: t("projectInfo.risk.level"), className: "w-32",
                render: (row, update, index) => (
                  <select className="input" aria-label={`${t("projectInfo.risk.level")} ${index + 1}`} value={row.level}
                    onChange={(e) => update({ level: e.target.value as ProjectRiskLevel })}>
                    {levels.map((l) => (
                      <option key={l} value={l}>{t(`projectInfo.risk.levels.${l || "none"}`)}</option>
                    ))}
                  </select>
                ),
              },
              { key: "mitigation", label: t("projectInfo.risk.mitigation") },
            ]}
          />
        </Section>
      </div>
    </div>
  );
}
