// Updater in den Einstellungen (nur Admins): Modus, Pruefung, Installation mit Sicherungsdialog, Neustart.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { CircleCheck, Download, RefreshCw, RotateCw, TriangleAlert } from "lucide-react";
import { updatesApi, type UpdateMode, type UpdateOverview } from "../api/client";
import { useAuthStore } from "../store/authStore";
import ModalFrame from "./ui/ModalFrame";

const MODES: UpdateMode[] = ["off", "check", "auto"];
type BusyKind = "check" | "prepare" | "restart";
type Work = () => Promise<unknown>;

function errorText(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}

export default function UpdatesCard() {
  const { t, i18n } = useTranslation();
  const isAdmin = useAuthStore((s) => s.user?.role === "admin");
  const [overview, setOverview] = useState<UpdateOverview | null>(null);
  const [busy, setBusy] = useState<BusyKind | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [askBackup, setAskBackup] = useState(false);

  useEffect(() => {
    if (!isAdmin) return;
    updatesApi.get().then(setOverview).catch((e) => setError(errorText(e)));
  }, [isAdmin]);

  if (!isAdmin || !overview) return null;

  const { settings, status, install_kind: kind } = overview;
  const latest = status.latest ?? null;
  const canInstall = kind === "package" && overview.public_key_present && !!status.update_available
    && !!latest?.installable && !overview.pending;
  const formatDate = (iso?: string) => (iso ? new Date(iso).toLocaleString(i18n.language) : "—");

  async function run(kindOfWork: BusyKind, work: Work): Promise<unknown> {
    setBusy(kindOfWork);
    setError(null);
    try {
      return await work();
    } catch (e) {
      setError(errorText(e));
      return undefined;
    } finally {
      setBusy(null);
    }
  }

  async function saveSettings(patch: Partial<UpdateOverview["settings"]>) {
    const next = { ...settings, ...patch };
    setOverview({ ...overview!, settings: next });
    try {
      setOverview(await updatesApi.saveSettings(next));
    } catch (e) {
      setError(errorText(e));
    }
  }

  async function prepare(backup: boolean) {
    setAskBackup(false);
    const result = await run("prepare", () => updatesApi.prepare(backup));
    if (result) setOverview(result as UpdateOverview);
  }

  async function restart() {
    const ok = await run("restart", () => updatesApi.restart());
    if (!ok) return;
    // Nach dem Neustart neu laden, sobald der Server wieder antwortet
    const started = Date.now();
    const poll = async () => {
      try {
        const resp = await fetch("/health", { cache: "no-store" });
        if (resp.ok && Date.now() - started > 3000) {
          window.location.reload();
          return;
        }
      } catch {
        // Server startet noch
      }
      if (Date.now() - started < 10 * 60 * 1000) setTimeout(poll, 2000);
    };
    setTimeout(poll, 3000);
  }

  const reason = (code: string | null | undefined) => (code ? t(`updates.reasons.${code}`, { defaultValue: code }) : "");

  return (
    <section className="card bg-theme-surface p-6 mb-6" aria-labelledby="updates-title">
      <h2 id="updates-title" className="text-xl font-bold text-theme-text mb-1">{t("updates.title")}</h2>
      <p className="text-sm text-theme-text-secondary mb-4">
        {t("updates.currentVersion", { version: overview.current_version })}
      </p>

      {kind === "git" && (
        <div className="banner banner-info text-sm mb-4">{t("updates.gitHint")}</div>
      )}
      {kind === "frozen" && (
        <div className="banner banner-warning text-sm mb-4">{t("updates.frozenHint")}</div>
      )}

      <fieldset className="mb-4">
        <legend className="field-label">{t("updates.modeLabel")}</legend>
        <div className="segmented" role="radiogroup" aria-label={t("updates.modeLabel")}>
          {MODES.map((mode) => (
            <button
              key={mode}
              type="button"
              role="radio"
              aria-checked={settings.mode === mode}
              className={settings.mode === mode ? "is-active" : ""}
              onClick={() => void saveSettings({ mode })}
            >
              {t(`updates.modes.${mode}`)}
            </button>
          ))}
        </div>
        <p className="text-xs text-theme-text-secondary mt-2">{t(`updates.modeHints.${settings.mode}`)}</p>
      </fieldset>

      <div className="space-y-2 mb-4">
        <label className="flex items-center gap-2 text-sm text-theme-text">
          <input
            type="checkbox"
            checked={settings.check_on_start}
            disabled={settings.mode === "off"}
            onChange={(e) => void saveSettings({ check_on_start: e.target.checked })}
          />
          {t("updates.checkOnStart")}
        </label>
        <label className="flex items-center gap-2 text-sm text-theme-text">
          <input
            type="checkbox"
            checked={settings.allow_prerelease}
            disabled={settings.mode === "off"}
            onChange={(e) => void saveSettings({ allow_prerelease: e.target.checked })}
          />
          {t("updates.allowPrerelease")}
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-3 mb-3">
        <button type="button" className="btn-secondary" disabled={busy !== null}
          onClick={async () => { const r = await run("check", () => updatesApi.check()); if (r) setOverview(r as UpdateOverview); }}>
          <RefreshCw className={`w-4 h-4 ${busy === "check" ? "animate-spin" : ""}`} aria-hidden="true" />
          {t("updates.checkNow")}
        </button>
        <span className="text-xs text-theme-text-secondary">
          {t("updates.lastCheck", { date: formatDate(status.last_check) })}
        </span>
      </div>

      {status.error && (
        <div className="banner banner-warning text-sm mb-3" role="status">{t("updates.checkFailed")}</div>
      )}

      {latest && (
        <div className="rounded-lg border border-theme-border p-4 mb-3 space-y-2">
          {status.update_available ? (
            <p className="font-semibold text-theme-text">
              {t("updates.available", { version: latest.version })}
              {latest.prerelease && <span className="badge ml-2">{t("updates.prerelease")}</span>}
            </p>
          ) : (
            <p className="flex items-center gap-2 text-theme-text">
              <CircleCheck className="w-4 h-4 text-theme-success" aria-hidden="true" />{t("updates.upToDate")}
            </p>
          )}
          {status.update_available && latest.notes && (
            <details>
              <summary className="cursor-pointer text-sm text-theme-link">{t("updates.releaseNotes")}</summary>
              <pre className="mt-2 whitespace-pre-wrap text-xs text-theme-text-secondary max-h-60 overflow-auto">{latest.notes}</pre>
            </details>
          )}
          {status.update_available && !latest.installable && (
            <p className="text-sm text-theme-text-secondary">{reason(latest.not_installable_reason)}</p>
          )}
          {status.update_available && kind === "package" && !overview.public_key_present && (
            <p className="text-sm text-theme-text-secondary">{reason("no_public_key")}</p>
          )}
          {canInstall && (
            <button type="button" className="btn-primary" disabled={busy !== null} onClick={() => setAskBackup(true)}>
              <Download className="w-4 h-4" aria-hidden="true" />{t("updates.install", { version: latest.version })}
            </button>
          )}
        </div>
      )}

      {overview.pending && (
        <div className="banner banner-success text-sm mb-3 items-center" role="status">
          <span className="flex-1">
            {t("updates.pending", { version: overview.pending.version })}
            {overview.pending.backup && ` ${t("updates.backupDone", { folder: overview.pending.backup.folder })}`}
          </span>
          {overview.restart_supported && (
            <button type="button" className="btn-primary" disabled={busy !== null} onClick={() => void restart()}>
              <RotateCw className={`w-4 h-4 ${busy === "restart" ? "animate-spin" : ""}`} aria-hidden="true" />
              {t("updates.restartNow")}
            </button>
          )}
        </div>
      )}
      {busy === "restart" && <p className="text-sm text-theme-text-secondary">{t("updates.restarting")}</p>}

      {overview.last_result && (
        <p className={`text-sm ${overview.last_result.ok ? "text-theme-success" : "text-theme-danger"}`}>
          {overview.last_result.ok
            ? t("updates.lastResultOk", { version: overview.last_result.version, date: formatDate(overview.last_result.at) })
            : t("updates.lastResultFailed", { version: overview.last_result.version })}
        </p>
      )}
      {status.auto_error && <p className="text-sm text-theme-text-secondary">{reason(status.auto_error)}</p>}
      {error && (
        <div className="banner banner-danger text-sm mt-3" role="alert">
          <TriangleAlert className="w-4 h-4 shrink-0" aria-hidden="true" />{error}
        </div>
      )}

      {askBackup && latest && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <ModalFrame aria-labelledby="update-backup-title" onClose={() => setAskBackup(false)} className="card bg-theme-surface p-6 max-w-md w-full mx-4">
            <h3 id="update-backup-title" className="text-lg font-bold text-theme-text mb-2">
              {t("updates.backupDialog.title", { version: latest.version })}
            </h3>
            <p className="text-sm text-theme-text-secondary mb-5">{t("updates.backupDialog.text")}</p>
            <div className="flex flex-wrap justify-end gap-2">
              <button type="button" className="btn-ghost" onClick={() => setAskBackup(false)}>
                {t("updates.backupDialog.cancel")}
              </button>
              <button type="button" className="btn-secondary" onClick={() => void prepare(false)}>
                {t("updates.backupDialog.withoutBackup")}
              </button>
              <button type="button" className="btn-primary" data-autofocus onClick={() => void prepare(true)}>
                {t("updates.backupDialog.withBackup")}
              </button>
            </div>
          </ModalFrame>
        </div>
      )}
      {busy === "prepare" && <p className="text-sm text-theme-text-secondary">{t("updates.preparing")}</p>}
    </section>
  );
}
