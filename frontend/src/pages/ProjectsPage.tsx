// REQ-1204 + REQ-2002: Projektliste mit Checkboxen fuer Bulk-Delete und Generierungs-Pruefung
// REQ-6005: i18n
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Archive, ArchiveRestore, Download, FolderOpen, Plus, Trash2, Upload } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useProjectStore } from "../store/projectStore";
import { generateApi, projectsApi } from "../api/client";
import { ApiError } from "../api/ApiError";
import { useToastStore } from "../components/Toast";
import type { Project } from "../types";
import DeleteProjectDialog from "../components/DeleteProjectDialog";
import { useTourStore } from "../store/tourStore";

export default function ProjectsPage() {
  const { t, i18n } = useTranslation();
  const { projects, loading, error, fetchProjects, createProject, deleteProject, bulkDeleteForce } =
    useProjectStore();
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [working, setWorking] = useState(false);
  const [msg, setMsg] = useState<{ text: string; ok: boolean } | null>(null);

  // Dialog-State
  const [dialogData, setDialogData] = useState<{
    projects: Project[];
    targets: Project[];
    generationCount: number;
    onConfirm: () => void;
    onArchive?: () => void;
    onArchiveFile?: () => void;
  } | null>(null);

  // Archivierte Projekte (ausgeblendet, schreibgeschuetzt) und Import einer Archivdatei
  const [archived, setArchived] = useState<Project[]>([]);
  const importRef = useRef<HTMLInputElement>(null);
  const fetchArchived = useCallback(async () => {
    try { setArchived(await projectsApi.listArchived()); } catch { setArchived([]); }
  }, []);
  const showError = (e: unknown) =>
    useToastStore.getState().add(e instanceof ApiError ? e.message : String(e), 'error');

  const navigate = useNavigate();
  // Suche aus der Seitenleiste (?q=...): filtert die angezeigte Liste
  const [searchParams, setSearchParams] = useSearchParams();
  const query = (searchParams.get("q") || "").trim().toLowerCase();

  useEffect(() => { fetchProjects(); fetchArchived(); }, [fetchProjects, fetchArchived]);

  useEffect(() => {
    setSelected((prev) => {
      const ids = new Set(projects.map((p) => p.id));
      return new Set([...prev].filter((id) => ids.has(id)));
    });
  }, [projects]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      await createProject(newName.trim());
      setNewName("");
      useTourStore.getState().complete("create_project");
    } catch (e: unknown) {
      if (e instanceof ApiError) {
        if (e.status === 409) {
          setMsg({ text: t('projects.duplicateName'), ok: false });
        } else {
          useToastStore.getState().add(e.message, 'error');
        }
      } else {
        useToastStore.getState().add(String(e), 'error');
      }
    } finally {
      setCreating(false);
    }
  };

  const toggleSelect = (id: number) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleAll = () => {
    if (selected.size === projects.length) setSelected(new Set());
    else setSelected(new Set(projects.map((p) => p.id)));
  };

  /** Archivieren: aus der Liste ausblenden (wiederherstellbar) */
  const archiveProjects = async (targets: Project[]) => {
    if (targets.length === 0) return;
    setWorking(true);
    try {
      for (const p of targets) await projectsApi.archive(p.id);
      setMsg({ text: targets.length === 1
        ? t('projects.archiveSuccess', { name: targets[0].name })
        : t('projects.archiveSuccessMany', { count: targets.length }), ok: true });
      setSelected(new Set());
    } catch (e) {
      showError(e);
    } finally {
      await Promise.all([fetchProjects(), fetchArchived()]);
      setWorking(false);
    }
  };

  /** Archivdatei speichern, danach loeschen (nur wenn der Download geklappt hat) */
  const archiveFileAndDelete = async (project: Project) => {
    setWorking(true);
    try {
      await projectsApi.downloadArchive(project.id, project.name);
      await deleteProject(project.id);
      setMsg({ text: t('projects.archiveFileSuccess', { name: project.name }), ok: true });
    } catch (e) {
      showError(e);
    } finally {
      setWorking(false);
    }
  };

  const restoreProject = async (project: Project) => {
    setWorking(true);
    try {
      await projectsApi.unarchive(project.id);
      setMsg({ text: t('projects.restoreSuccess', { name: project.name }), ok: true });
    } catch (e) {
      showError(e);
    } finally {
      await Promise.all([fetchProjects(), fetchArchived()]);
      setWorking(false);
    }
  };

  const downloadArchive = async (project: Project) => {
    try { await projectsApi.downloadArchive(project.id, project.name); } catch (e) { showError(e); }
  };

  const importArchive = async (file: File | undefined) => {
    if (!file) return;
    setWorking(true);
    setMsg(null);
    try {
      const res = await projectsApi.importArchive(file);
      setMsg({ text: res.renamed
        ? t('projects.importArchiveRenamed', { name: res.projectName })
        : t('projects.importArchiveSuccess', { name: res.projectName }), ok: true });
      await fetchProjects();
    } catch (e) {
      showError(e);
    } finally {
      if (importRef.current) importRef.current.value = "";
      setWorking(false);
    }
  };

  /** Zeigt immer die Rueckfrage; bei vorhandenen Generierungen mit deren Anzahl.
   *  withArchive: Archivieren als Alternative anbieten (nicht beim endgueltigen Loeschen aus dem Archiv). */
  const confirmDelete = async (targetProjects: Project[], onConfirm: () => Promise<void>, withArchive = true) => {
    setWorking(true);
    setMsg(null);
    try {
      // Generierungen für alle betroffenen Projekte parallel abfragen
      const results = await Promise.all(
        targetProjects.map(async (p) => {
          const gens = await generateApi.listGenerations(p.id);
          return { project: p, count: gens.length };
        })
      );
      const affected = results.filter((r) => r.count > 0);
      const totalGens = affected.reduce((sum, r) => sum + r.count, 0);

      // Rueckfrage immer zeigen (auch ohne Generierungen), damit nichts versehentlich geloescht wird
      setDialogData({
        projects: affected.map((r) => r.project),
        targets: targetProjects,
        generationCount: totalGens,
        onConfirm: async () => {
          setDialogData(null);
          setWorking(true);
          try {
            await onConfirm();
          } catch (e) {
            // Fehler beim Loeschen sichtbar machen (vorher still verschluckt)
            const msg = e instanceof ApiError ? e.message : String(e);
            useToastStore.getState().add(msg, 'error');
          } finally {
            setWorking(false);
          }
        },
        onArchive: withArchive ? () => { setDialogData(null); archiveProjects(targetProjects); } : undefined,
        onArchiveFile: withArchive && targetProjects.length === 1
          ? () => { setDialogData(null); archiveFileAndDelete(targetProjects[0]); } : undefined,
      });
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : String(e);
      useToastStore.getState().add(msg, 'error');
    } finally {
      setWorking(false);
    }
  };

  /** Löscht einzelnes Projekt (Zeilen-Button) */
  const handleDeleteSingle = (project: Project) => {
    confirmDelete([project], async () => {
      await deleteProject(project.id);
      setMsg({ text: t('projects.deleteSuccess', { name: project.name }), ok: true });
    });
  };

  /** Endgueltig loeschen aus dem Archiv (ohne erneutes Archiv-Angebot) */
  const handleDeleteArchived = (project: Project) => {
    confirmDelete([project], async () => {
      await projectsApi.forceDelete(project.id);
      setMsg({ text: t('projects.deleteSuccess', { name: project.name }), ok: true });
      await fetchArchived();
    }, false);
  };

  /** Löscht alle markierten Projekte */
  const handleBulkDelete = () => {
    const targets = projects.filter((p) => selected.has(p.id));
    if (targets.length === 0) return;
    confirmDelete(targets, async () => {
      setWorking(true);
      try {
        const ids = targets.map((p) => p.id);
        const res = await bulkDeleteForce(ids);
        setMsg({ text: t('projects.bulkDeleteSuccess', { count: res.deleted }), ok: true });
        setSelected(new Set());
        await fetchProjects();
      } finally {
        setWorking(false);
      }
    });
  };

  return (
    // REQ-3045 (Sofort-Fix): Theme-Tokens statt hartkodiertem bg-slate-50/dark:-Klassen.
    // Das Theme-System setzt "theme-dark" (nicht "dark") auf <html>, daher griffen die
    // Tailwind "dark:"-Varianten hier nie - Startseite blieb immer hell/weiss/schwarz.
    <div className="min-h-screen bg-theme-bg">
      {/* Generierungs-Dialog */}
      {dialogData && (
        <DeleteProjectDialog
          projects={dialogData.projects}
          targets={dialogData.targets}
          generationCount={dialogData.generationCount}
          onConfirm={dialogData.onConfirm}
          onArchive={dialogData.onArchive}
          onArchiveFile={dialogData.onArchiveFile}
          onCancel={() => setDialogData(null)}
          onShow={(p) => {
            setDialogData(null);
            navigate("/projects/" + p.id + "?tab=generate");
          }}
        />
      )}

      <main className="page">
        <header className="page-header">
          <h1 className="page-title text-theme-text">{t('projects.title')}</h1>
          <p className="page-subtitle">{t('projects.subtitle')}</p>
        </header>
        <div className="card bg-theme-surface p-6">
          <form onSubmit={handleCreate} className="flex gap-3 mb-6" data-tour="project-create">
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder={t('projects.newProject')}
              aria-label={t('projects.newProject')}
              className="input flex-1"
            />
            <button type="submit" disabled={creating || !newName.trim()}
              className="btn-primary">
              <Plus className="w-4 h-4" aria-hidden="true" />
              {creating ? t('projects.createBtnLoading') : t('projects.createBtn')}
            </button>
            <button type="button" className="btn-secondary" disabled={working}
              onClick={() => importRef.current?.click()} title={t('projects.importArchiveHint')}>
              <Upload className="w-4 h-4" aria-hidden="true" />{t('projects.importArchive')}
            </button>
            <input ref={importRef} type="file" accept=".zip,application/zip" className="hidden"
              data-testid="import-archive-input" aria-label={t('projects.importArchive')}
              onChange={(e) => importArchive(e.target.files?.[0])} />
          </form>

          {error && (
            <div className="banner banner-danger mb-4 text-sm" role="alert">{error}</div>
          )}
          {msg && (
            <div className={`banner mb-4 text-sm ${msg.ok ? "banner-success" : "banner-warning"}`}>
              {msg.text}
            </div>
          )}

          {/* Auswahl-Toolbar */}
          {projects.length > 0 && (
            <div className="mb-2 flex gap-2 items-center px-1">
              <button onClick={toggleAll} className="btn-secondary !text-xs !py-1">
                {selected.size === projects.length ? t('projects.deselectAll') : t('projects.selectAll')}
              </button>
              <button
                onClick={() => setSelected(new Set(projects.filter((p) => !selected.has(p.id)).map((p) => p.id)))}
                className="btn-secondary !text-xs !py-1"
              >
                {t('projects.invertSelection')}
              </button>
            </div>
          )}

          {/* Bulk-Aktions-Toolbar */}
          {selected.size > 0 && (
            <div className="banner banner-info mb-3 items-center !py-2">
              <span className="text-sm text-theme-link font-medium">{t('projects.selected', { count: selected.size })}</span>
              <button onClick={handleBulkDelete} disabled={working}
                className="btn-danger ml-2">
                {working ? t('projects.bulkDeleteChecking') : t('projects.bulkDelete')}
              </button>
              <button onClick={() => archiveProjects(projects.filter((p) => selected.has(p.id)))} disabled={working}
                className="btn-secondary !py-1">
                <Archive className="w-4 h-4" aria-hidden="true" />{t('projects.bulkArchive')}
              </button>
              <button onClick={() => setSelected(new Set())} className="ml-auto text-xs text-theme-text-secondary hover:text-theme-text">
                {t('projects.deselectAllBtn')}
              </button>
            </div>
          )}

          {query && (
            <div className="mb-3 flex items-center gap-2 text-sm text-theme-text-secondary">
              <span>{t('projects.searchActive', { query: searchParams.get("q") })}</span>
              <button className="btn-ghost !py-0.5 !px-2 text-sm" onClick={() => setSearchParams({})}>{t('projects.searchClear')}</button>
            </div>
          )}

          {loading ? (
            <p className="text-theme-text-muted text-sm">{t('projects.loading')}</p>
          ) : projects.length === 0 ? (
            <p className="text-theme-text-muted text-sm">{t('projects.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b-2 border-theme-border">
                  <th className="px-2 py-2 w-8">
                    <input type="checkbox"
                      checked={selected.size === projects.length && projects.length > 0}
                      onChange={toggleAll}
                      className="rounded" title={t('projects.selectCheckbox')} />
                  </th>
                  <th className="px-4 py-2 text-left text-theme-text-secondary font-medium w-12">{t('projects.id')}</th>
                  <th className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.name')}</th>
                  <th className="px-4 py-2 text-left text-theme-text-secondary font-medium w-56">{t('projects.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {projects.filter((p) => !query || p.name.toLowerCase().includes(query)).map((p) => (
                  <tr key={p.id}
                    className={"border-b border-theme-border hover:bg-theme-surface-hover " + (selected.has(p.id) ? "bg-theme-surface-hover" : "")}>
                    <td className="px-2 py-2">
                      <input type="checkbox" checked={selected.has(p.id)} onChange={() => toggleSelect(p.id)} className="rounded" />
                    </td>
                    <td className="px-4 py-2 text-theme-text-muted">{p.id}</td>
                    <td className="px-4 py-2 font-medium text-theme-text">{p.name}</td>
                    <td className="px-4 py-2">
                      {/* B-34: Beschriftung in Textfarbe (Kontrast), Gefahr ueber den Rahmen */}
                      <button onClick={() => navigate("/projects/" + p.id)} data-tour="project-open"
                        className="btn-secondary !py-1 mr-2"><FolderOpen className="w-4 h-4" aria-hidden="true" />{t('projects.open')}</button>
                      <button onClick={() => handleDeleteSingle(p)} disabled={working}
                        className="btn-secondary !py-1 !border-theme-danger-border hover:!text-theme-danger"><Trash2 className="w-4 h-4" aria-hidden="true" />{t('projects.delete')}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {/* Archiv: ausgeblendete, schreibgeschuetzte Projekte */}
          {archived.length > 0 && (
            <details className="mt-6" data-testid="project-archive">
              <summary className="cursor-pointer text-sm font-semibold text-theme-text">
                <Archive className="w-4 h-4 inline mr-1 align-text-bottom" aria-hidden="true" />
                {t('projects.archiveTitle', { count: archived.length })}
              </summary>
              <p className="text-xs text-theme-text-secondary mt-1 mb-2">{t('projects.archiveIntro')}</p>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b-2 border-theme-border">
                    <th className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.name')}</th>
                    <th className="px-4 py-2 text-left text-theme-text-secondary font-medium w-40">{t('projects.archivedAt')}</th>
                    <th className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.actions')}</th>
                  </tr>
                </thead>
                <tbody>
                  {archived.map((p) => (
                    <tr key={p.id} className="border-b border-theme-border">
                      <td className="px-4 py-2 text-theme-text">{p.name}</td>
                      <td className="px-4 py-2 text-theme-text-secondary">
                        {p.archived_at ? new Date(p.archived_at).toLocaleDateString(i18n.language) : ""}
                      </td>
                      <td className="px-4 py-2">
                        <div className="flex flex-wrap gap-2">
                          <button onClick={() => restoreProject(p)} disabled={working} className="btn-secondary !py-1">
                            <ArchiveRestore className="w-4 h-4" aria-hidden="true" />{t('projects.restore')}
                          </button>
                          <button onClick={() => downloadArchive(p)} disabled={working} className="btn-secondary !py-1">
                            <Download className="w-4 h-4" aria-hidden="true" />{t('projects.archiveFileDownload')}
                          </button>
                          <button onClick={() => handleDeleteArchived(p)} disabled={working}
                            className="btn-secondary !py-1 !border-theme-danger-border hover:!text-theme-danger">
                            <Trash2 className="w-4 h-4" aria-hidden="true" />{t('projects.deleteFinal')}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          )}
        </div>
      </main>
    </div>
  );
}