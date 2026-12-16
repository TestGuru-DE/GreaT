// Anforderungen uebernehmen: Text einfuegen oder Datei importieren.
// Genutzt von der Anforderungs-Analyse und vom Bereich Reviews (eigene Import-Funktionen je Ziel).
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { ClipboardPaste, FileUp } from "lucide-react";
import { analysisApi, type ImportMode } from "../../api/client";
import { analysisErrorText } from "./analysisErrors";
import { useTourStore } from "../../store/tourStore";
import { useErrorText } from "../../hooks/useErrorText";

const ACCEPT = ".txt,.md,.markdown,.feature,.docx,.pdf,.csv,.xlsx,.xlsm";

interface Props<R extends { added: number }> {
  importText(data: { title: string; text: string; mode: ImportMode }): Promise<R>;
  importFile(file: File, mode: ImportMode): Promise<R>;
  onImported: (result: R) => void;
  /** Schritt "Anforderungen" der Einsteiger-Tour abhaken (nur Anforderungs-Analyse) */
  tourStep?: boolean;
  testid?: string;
}

export default function ImportPanel<R extends { added: number }>({
  importText: sendText, importFile: sendFile, onImported, tourStep = false, testid = "analysis-import",
}: Props<R>) {
  const { t } = useTranslation();
  const [tab, setTab] = useState<"text" | "file">("text");
  const [text, setText] = useState({ title: "", text: "", mode: "whole" as ImportMode });
  const [file, setFile] = useState<File | null>(null);
  const [fileMode, setFileMode] = useState<ImportMode>("auto");
  const [pdf, setPdf] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useErrorText(analysisErrorText);
  const [msg, setMsg] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    analysisApi.formats().then((f) => setPdf(f.pdf)).catch(() => setPdf(true));
  }, []);

  const run = async (action: () => Promise<R>, reset: () => void) => {
    setBusy(true); setError(null); setMsg(null);
    try {
      const r = await action();
      onImported(r);
      setMsg(t("analysis.import.done", { count: r.added }));
      if (tourStep) useTourStore.getState().complete("ai_requirements");
      reset();
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const importText = () => run(
    () => sendText({ title: text.title.trim(), text: text.text, mode: text.mode }),
    () => setText({ ...text, title: "", text: "" }),
  );
  const importFile = () => file && run(
    () => sendFile(file, fileMode),
    () => { setFile(null); if (fileInput.current) fileInput.current.value = ""; },
  );

  return (
    <section className="card bg-theme-surface p-4 mb-4" data-testid={testid} aria-labelledby={`${testid}-title`}>
      <h2 id={`${testid}-title`} className="text-base font-semibold text-theme-text mb-3">{t("analysis.import.title")}</h2>
      <div className="flex gap-2 mb-3" role="tablist">
        <button type="button" role="tab" aria-selected={tab === "text"} data-testid="import-tab-text"
          className={`text-sm ${tab === "text" ? "btn-primary" : "btn-secondary"}`} onClick={() => setTab("text")}>
          <ClipboardPaste className="w-4 h-4" aria-hidden="true" />{t("analysis.import.tabText")}
        </button>
        <button type="button" role="tab" aria-selected={tab === "file"} data-testid="import-tab-file"
          className={`text-sm ${tab === "file" ? "btn-primary" : "btn-secondary"}`} onClick={() => setTab("file")}>
          <FileUp className="w-4 h-4" aria-hidden="true" />{t("analysis.import.tabFile")}
        </button>
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm mb-3" data-testid="import-error">{error}</div>}
      {msg && <div role="status" className="banner banner-success text-sm mb-3" data-testid="import-done">{msg}</div>}

      {tab === "text" ? (
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3">
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("analysis.import.textTitle")}</span>
              <input className="input" value={text.title} maxLength={300} placeholder={t("analysis.import.textTitleHint")}
                onChange={(e) => setText({ ...text, title: e.target.value })} />
            </label>
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("analysis.import.split")}</span>
              <select className="input" value={text.mode} onChange={(e) => setText({ ...text, mode: e.target.value as ImportMode })}>
                <option value="whole">{t("analysis.import.modes.whole")}</option>
                <option value="paragraphs">{t("analysis.import.modes.paragraphs")}</option>
                <option value="auto">{t("analysis.import.modes.headings")}</option>
              </select>
            </label>
          </div>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("analysis.import.text")}</span>
            <textarea className="input text-sm" rows={6} value={text.text} data-testid="import-text"
              placeholder={t("analysis.import.textHint")} onChange={(e) => setText({ ...text, text: e.target.value })} />
          </label>
          <div>
            <button type="button" className="btn-primary text-sm" disabled={busy || !text.text.trim()}
              onClick={() => void importText()} data-testid="import-text-run">{t("analysis.import.add")}</button>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <p className="text-xs text-theme-text-muted">{t("analysis.import.formats")}</p>
          {!pdf && <p className="text-xs text-theme-text-muted" data-testid="import-no-pdf">{t("analysis.import.noPdf")}</p>}
          <div className="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3 items-end">
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("analysis.import.file")}</span>
              <input ref={fileInput} className="input" type="file" accept={ACCEPT} data-testid="import-file"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
            </label>
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("analysis.import.split")}</span>
              <select className="input" value={fileMode} onChange={(e) => setFileMode(e.target.value as ImportMode)}>
                <option value="auto">{t("analysis.import.modes.auto")}</option>
                <option value="whole">{t("analysis.import.modes.whole")}</option>
                <option value="paragraphs">{t("analysis.import.modes.paragraphs")}</option>
              </select>
            </label>
          </div>
          <p className="text-xs text-theme-text-muted">{t("analysis.import.autoHint")}</p>
          <div>
            <button type="button" className="btn-primary text-sm" disabled={busy || !file}
              onClick={() => void importFile()} data-testid="import-file-run">{t("analysis.import.upload")}</button>
          </div>
        </div>
      )}
    </section>
  );
}
