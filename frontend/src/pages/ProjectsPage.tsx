// REQ-1204 + REQ-2002: Projektliste mit Checkboxen fuer Bulk-Delete und Generierungs-Pruefung
// REQ-6005: i18n
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Archive, ArchiveRestore, Check, ChevronRight, Download, FolderOpen, FolderPlus, FolderTree, Pencil, Plus, Trash2, Ungroup, Upload, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useProjectStore } from "../store/projectStore";
import { generateApi, groupsApi, projectsApi, type ProjectGroup } from "../api/client";
import ProjectGroupBar from "../components/ProjectGroupBar";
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

  // Projektgruppen: zugeklappte Gruppen, Umbenennen
  const [groups, setGroups] = useState<ProjectGroup[]>([]);
  const [closedGroups, setClosedGroups] = useState<Set<number>>(new Set());
  const [renaming, setRenaming] = useState<{ id: number; name: string } | null>(null);
  // Gruppe fuer ein neues Projekt ("" = ohne Gruppe), neue leere Gruppe, Projekt direkt in einer Gruppe anlegen
  const [newGroupId, setNewGroupId] = useState<string>("");
  const [newGroup, setNewGroup] = useState<string | null>(null);
  const [addingTo, setAddingTo] = useState<{ id: number; name: string } | null>(null);
  const fetchGroups = useCallback(async () => {
    try { setGroups(await groupsApi.list()); } catch { setGroups([]); }
  }, []);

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

  useEffect(() => { fetchProjects(); fetchArchived(); fetchGroups(); }, [fetchProjects, fetchArchived, fetchGroups]);

  const refreshGroups = async () => { await Promise.all([fetchProjects(), fetchGroups()]); };

  const saveRename = async () => {
    if (!renaming || !renaming.name.trim()) return;
    try {
      await groupsApi.rename(renaming.id, renaming.name.trim());
      setRenaming(null);
      await fetchGroups();
    } catch (e) {
      setMsg({ text: e instanceof ApiError && e.status === 409 ? t('projects.groups.exists') : String(e instanceof Error ? e.message : e), ok: false });
    }
  };

  const dissolveGroup = async (g: ProjectGroup) => {
    try {
      await groupsApi.remove(g.id);
      setMsg({ text: t('projects.groups.dissolved', { name: g.name }), ok: true });
      await refreshGroups();
    } catch (e) { showError(e); }
  };

  const toggleGroup = (id: number) => setClosedGroups((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });

  useEffect(() => {
    setSelected((prev) => {
      const ids = new Set(projects.map((p) => p.id));
      return new Set([...prev].filter((id) => ids.has(id)));
    });
  }, [projects]);

  /** Projekt anlegen, wahlweise gleich in einer Projektgruppe. */
  const createIn = async (name: string, groupId: number | null) => {
    const project = await createProject(name);
    if (groupId != null) {
      await groupsApi.assign([project.id], groupId);
      await refreshGroups();
    }
    useTourStore.getState().complete("create_project");
  };

  const groupError = (e: unknown) =>
    setMsg({ text: e instanceof ApiError && e.status === 409 ? t('projects.groups.exists') : String(e instanceof Error ? e.message : e), ok: false });

  const createGroup = async () => {
    if (!newGroup?.trim()) return;
    try {
      const g = await groupsApi.create(newGroup.trim());
      setNewGroup(null);
      setMsg({ text: t('projects.groups.created', { name: g.name }), ok: true });
      useTourStore.getState().complete("project_group");
      await fetchGroups();
      setAddingTo({ id: g.id, name: "" });
    } catch (e) { groupError(e); }
  };

  const createInGroup = async () => {
    if (!addingTo?.name.trim()) return;
    setCreating(true);
    try {
      await createIn(addingTo.name.trim(), addingTo.id);
      setAddingTo(null);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setMsg({ text: t('projects.duplicateName'), ok: false });
      else showError(e);
    } finally {
      setCreating(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      await createIn(newName.trim(), newGroupId ? Number(newGroupId) : null);
      setNewName("");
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

  // Liste nach Gruppen: erst die Gruppen (alphabetisch), dann Projekte ohne Gruppe.
  // Die Suche trifft Projekt- und Gruppennamen.
  const matches = (p: Project, g?: ProjectGroup) =>
    !query || p.name.toLowerCase().includes(query) || (!!g && g.name.toLowerCase().includes(query));
  const groupIds = new Set(groups.map((g) => g.id));
  const sections: { group: ProjectGroup | null; items: Project[] }[] = [
    ...groups.map((g) => ({ group: g, items: projects.filter((p) => p.group_id === g.id && matches(p, g)) }))
      .filter((s) => s.items.length > 0 || (!query && s.group.project_ids.length === 0)),
    { group: null, items: projects.filter((p) => (p.group_id == null || !groupIds.has(p.group_id)) && matches(p)) },
  ];

  // Ueberschrift "Ohne Gruppe" nur, wenn es Gruppen gibt
  const noGroupRow = (count: number) => (groups.length > 0 && count > 0 ? (
    <tr key="g-none" className="border-b border-theme-border">
      <td />
      <td colSpan={3} className="px-4 py-2 text-xs font-semibold uppercase tracking-wide text-theme-text-muted">{t('projects.groups.noGroup')}</td>
    </tr>
  ) : null);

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
          <form onSubmit={handleCreate} className="flex flex-wrap gap-3 mb-6" data-tour="project-create">
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder={t('projects.newProject')}
              aria-label={t('projects.newProject')}
              className="input flex-1 min-w-[16rem]"
            />
            {groups.length > 0 && (
              <select className="input !w-56" value={newGroupId} data-testid="new-project-group"
                aria-label={t('projects.groups.newProjectGroup')} onChange={(e) => setNewGroupId(e.target.value)}>
                <option value="">{t('projects.groups.noGroupOption')}</option>
                {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
              </select>
            )}
            <button type="submit" disabled={creating || !newName.trim()}
              className="btn-primary">
              <Plus className="w-4 h-4" aria-hidden="true" />
              {creating ? t('projects.createBtnLoading') : t('projects.createBtn')}
            </button>
            <button type="button" className="btn-secondary" data-testid="group-create" data-tour="group-create"
              title={t('projects.groups.createHint')} onClick={() => setNewGroup(newGroup === null ? "" : null)}>
              <FolderPlus className="w-4 h-4" aria-hidden="true" />{t('projects.groups.create')}
            </button>
            <button type="button" className="btn-secondary" disabled={working}
              onClick={() => importRef.current?.click()} title={t('projects.importArchiveHint')}>
              <Upload className="w-4 h-4" aria-hidden="true" />{t('projects.importArchive')}
            </button>
            <input ref={importRef} type="file" accept=".zip,application/zip" className="hidden"
              data-testid="import-archive-input" aria-label={t('projects.importArchive')}
              onChange={(e) => importArchive(e.target.files?.[0])} />
          </form>

          {newGroup !== null && (
            <div className="flex gap-3 mb-6 items-center" data-testid="group-create-form">
              <FolderTree className="w-4 h-4 text-theme-accent" aria-hidden="true" />
              <input className="input flex-1" value={newGroup} maxLength={200} autoFocus data-testid="group-create-name"
                placeholder={t('projects.groups.newGroupName')} aria-label={t('projects.groups.newGroupName')}
                onChange={(e) => setNewGroup(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") void createGroup(); if (e.key === "Escape") setNewGroup(null); }} />
              <button type="button" className="btn-primary" disabled={!newGroup.trim()} data-testid="group-create-save"
                onClick={() => void createGroup()}><Check className="w-4 h-4" aria-hidden="true" />{t('projects.groups.createSave')}</button>
              <button type="button" className="btn-ghost" onClick={() => setNewGroup(null)}>{t('projects.groups.cancel')}</button>
            </div>
          )}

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
              <ProjectGroupBar groups={groups} projectIds={[...selected]}
                onDone={async (text) => { setMsg({ text, ok: true }); setSelected(new Set()); await refreshGroups(); }}
                onError={(text) => setMsg({ text, ok: false })} />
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
          ) : projects.length === 0 && groups.length === 0 ? (
            <p className="text-theme-text-muted text-sm">{t('projects.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <caption className="sr-only">{t('projects.tableCaption')}</caption>
              <thead>
                <tr className="border-b-2 border-theme-border">
                  <th scope="col" className="px-2 py-2 w-8">
                    <input type="checkbox"
                      checked={selected.size === projects.length && projects.length > 0}
                      onChange={toggleAll}
                      className="rounded" title={t('projects.selectCheckbox')} aria-label={t('projects.selectCheckbox')} />
                  </th>
                  <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium w-12">{t('projects.id')}</th>
                  <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.name')}</th>
                  <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium w-56">{t('projects.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {sections.map(({ group: g, items }) => [
                  g ? (
                    <tr key={`g${g.id}`} className="border-b border-theme-border bg-theme-surface-2" data-testid={`group-${g.id}`}>
                      <td className="px-2 py-2">
                        <button type="button" className="p-0.5 rounded text-theme-text-muted hover:text-theme-text"
                          aria-expanded={!closedGroups.has(g.id)} data-testid={`group-toggle-${g.id}`}
                          aria-label={t(closedGroups.has(g.id) ? 'projects.groups.expand' : 'projects.groups.collapse', { name: g.name })}
                          onClick={() => toggleGroup(g.id)}>
                          <ChevronRight className={`w-4 h-4 transition-transform ${closedGroups.has(g.id) ? "" : "rotate-90"}`} aria-hidden="true" />
                        </button>
                      </td>
                      <td colSpan={2} className="px-4 py-2">
                        {renaming?.id === g.id ? (
                          <span className="flex items-center gap-2">
                            <input className="input !py-1 text-sm max-w-sm" value={renaming.name} maxLength={200} autoFocus
                              aria-label={t('projects.groups.rename')} data-testid={`group-rename-input-${g.id}`}
                              onChange={(e) => setRenaming({ id: g.id, name: e.target.value })}
                              onKeyDown={(e) => { if (e.key === "Enter") void saveRename(); if (e.key === "Escape") setRenaming(null); }} />
                            <button type="button" className="btn-ghost btn-icon !p-1" aria-label={t('projects.groups.save')}
                              data-testid={`group-rename-save-${g.id}`} onClick={() => void saveRename()}><Check className="w-4 h-4" aria-hidden="true" /></button>
                            <button type="button" className="btn-ghost btn-icon !p-1" aria-label={t('projects.groups.cancel')}
                              onClick={() => setRenaming(null)}><X className="w-4 h-4" aria-hidden="true" /></button>
                          </span>
                        ) : (
                          <span className="flex items-center gap-2 font-semibold text-theme-text">
                            <FolderTree className="w-4 h-4 text-theme-accent" aria-hidden="true" />{g.name}
                            <span className="text-xs font-normal text-theme-text-muted">{t('projects.groups.count', { count: items.length })}</span>
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2 whitespace-nowrap">
                        <button type="button" className="btn-ghost !py-1 mr-1" data-testid={`group-add-${g.id}`}
                          title={t('projects.groups.addProjectHint', { name: g.name })}
                          onClick={() => { setAddingTo({ id: g.id, name: "" }); setClosedGroups((prev) => { const n = new Set(prev); n.delete(g.id); return n; }); }}>
                          <Plus className="w-4 h-4" aria-hidden="true" />{t('projects.groups.addProject')}</button>
                        <button type="button" className="btn-ghost !py-1 mr-1" data-testid={`group-rename-${g.id}`}
                          onClick={() => setRenaming({ id: g.id, name: g.name })}><Pencil className="w-4 h-4" aria-hidden="true" />{t('projects.groups.rename')}</button>
                        <button type="button" className="btn-ghost !py-1" data-testid={`group-dissolve-${g.id}`}
                          title={t('projects.groups.dissolveHint')}
                          onClick={() => void dissolveGroup(g)}><Ungroup className="w-4 h-4" aria-hidden="true" />{t('projects.groups.dissolve')}</button>
                      </td>
                    </tr>
                  ) : noGroupRow(items.length),
                  g && addingTo?.id === g.id && (
                    <tr key={`add${g.id}`} className="border-b border-theme-border" data-testid={`group-add-form-${g.id}`}>
                      <td />
                      <td colSpan={3} className="px-4 py-2 pl-8">
                        <span className="flex items-center gap-2">
                          <input className="input !py-1 text-sm max-w-sm" value={addingTo.name} maxLength={200} autoFocus
                            placeholder={t('projects.newProject')} aria-label={t('projects.groups.addProjectHint', { name: g.name })}
                            data-testid={`group-add-name-${g.id}`}
                            onChange={(e) => setAddingTo({ id: g.id, name: e.target.value })}
                            onKeyDown={(e) => { if (e.key === "Enter") void createInGroup(); if (e.key === "Escape") setAddingTo(null); }} />
                          <button type="button" className="btn-primary !py-1" disabled={creating || !addingTo.name.trim()}
                            data-testid={`group-add-save-${g.id}`} onClick={() => void createInGroup()}>
                            <Plus className="w-4 h-4" aria-hidden="true" />{t('projects.createBtn')}</button>
                          <button type="button" className="btn-ghost !py-1" onClick={() => setAddingTo(null)}>{t('projects.groups.cancel')}</button>
                        </span>
                      </td>
                    </tr>
                  ),
                  g && items.length === 0 && addingTo?.id !== g.id && (
                    <tr key={`empty${g.id}`} className="border-b border-theme-border">
                      <td />
                      <td colSpan={3} className="px-4 py-2 pl-8 text-xs text-theme-text-muted" data-testid={`group-empty-${g.id}`}>
                        {t('projects.groups.empty')}
                      </td>
                    </tr>
                  ),
                  ...(g && closedGroups.has(g.id) ? [] : items).map((p) => (
                  <tr key={p.id}
                    className={"border-b border-theme-border hover:bg-theme-surface-hover " + (selected.has(p.id) ? "bg-theme-surface-hover" : "")}>
                    <td className="px-2 py-2">
                      <input type="checkbox" checked={selected.has(p.id)} onChange={() => toggleSelect(p.id)} className="rounded"
                        aria-label={t('projects.selectProject', { name: p.name })} />
                    </td>
                    <td className="px-4 py-2 text-theme-text-muted">{p.id}</td>
                    <th scope="row" className={"px-4 py-2 text-left font-medium text-theme-text" + (g ? " pl-8" : "")}>{p.name}</th>
                    <td className="px-4 py-2">
                      {/* B-34: Beschriftung in Textfarbe (Kontrast), Gefahr ueber den Rahmen */}
                      <button onClick={() => navigate("/projects/" + p.id)} data-tour="project-open"
                        className="btn-secondary !py-1 mr-2"><FolderOpen className="w-4 h-4" aria-hidden="true" />{t('projects.open')}</button>
                      <button onClick={() => handleDeleteSingle(p)} disabled={working}
                        className="btn-secondary !py-1 !border-theme-danger-border hover:!text-theme-danger"><Trash2 className="w-4 h-4" aria-hidden="true" />{t('projects.delete')}</button>
                    </td>
                  </tr>
                  )),
                ])}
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
                <caption className="sr-only">{t('projects.archiveCaption')}</caption>
                <thead>
                  <tr className="border-b-2 border-theme-border">
                    <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.name')}</th>
                    <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium w-40">{t('projects.archivedAt')}</th>
                    <th scope="col" className="px-4 py-2 text-left text-theme-text-secondary font-medium">{t('projects.actions')}</th>
                  </tr>
                </thead>
                <tbody>
                  {archived.map((p) => (
                    <tr key={p.id} className="border-b border-theme-border">
                      <th scope="row" className="px-4 py-2 text-left font-normal text-theme-text">{p.name}</th>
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