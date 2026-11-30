// REQ-4023: Projektfreigaben als Dialog. Nur freigegebene Personen sehen ein Projekt; "Bearbeiten"
// erlaubt Aenderungen (fuer Admins und Editoren), "Lesen" nur Ansehen. Admins sehen alle Projekte.
import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Trash2, UserPlus, X } from "lucide-react";
import { sharingApi, type Member, type MemberRole, type ShareableUser } from "../api/sharingApi";
import { ApiError } from "../api/ApiError";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "./Toast";

type AsyncAction = () => Promise<void>;

interface ProjectMembersProps {
  projectId: number;
  onClose: () => void;
}

function message(e: unknown): string {
  return e instanceof ApiError || e instanceof Error ? e.message : String(e);
}

export default function ProjectMembers({ projectId, onClose }: ProjectMembersProps) {
  const { t } = useTranslation();
  const me = useAuthStore((s) => s.user);
  const toast = useToastStore.getState().add;
  const [members, setMembers] = useState<Member[]>([]);
  const [users, setUsers] = useState<ShareableUser[]>([]);
  const [newUser, setNewUser] = useState("");
  const [newRole, setNewRole] = useState<MemberRole>("viewer");
  const [busy, setBusy] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  const personId = useId();
  const roleId = useId();

  const isAdmin = me?.role === "admin";
  const own = members.find((m) => m.user_id === me?.user_id);
  const canEdit = isAdmin || (me?.role === "editor" && own?.role === "editor");

  const load = useCallback(async () => {
    try {
      setMembers(await sharingApi.getProjectMembers(projectId));
    } catch (e) {
      toast(message(e), "error");
    }
  }, [projectId, toast]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!canEdit) return;
    sharingApi.listUsers().then(setUsers).catch(() => setUsers([]));
  }, [canEdit]);
  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  // Admins brauchen keine Freigabe; bereits freigegebene Personen nicht erneut anbieten
  const candidates = useMemo(
    () => users.filter((u) => u.role !== "admin" && !members.some((m) => m.user_id === u.id)),
    [users, members],
  );

  async function run(action: AsyncAction) {
    setBusy(true);
    try {
      await action();
      await load();
    } catch (e) {
      toast(message(e), "error");
    } finally {
      setBusy(false);
    }
  }

  const add = () => {
    const id = Number(newUser);
    if (!id) return;
    run(async () => {
      await sharingApi.addProjectMember(projectId, id, newRole);
      setNewUser("");
    });
  };

  const roleLabel = (role: MemberRole) => (role === "editor" ? t("projectMembers.roleEditor") : t("projectMembers.roleViewer"));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div role="dialog" aria-modal="true" aria-labelledby="project-members-title"
        className="bg-theme-surface rounded-2xl shadow-xl max-w-lg w-full mx-4 p-6 border border-theme-border">
        <div className="flex items-start gap-3 mb-2">
          <h3 id="project-members-title" className="text-lg font-semibold text-theme-text flex-1">
            {t("projectMembers.title")}
          </h3>
          <button ref={closeRef} type="button" className="btn-icon btn-ghost" onClick={onClose}
            aria-label={t("projectMembers.close")} title={t("projectMembers.close")}>
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
        <p className="text-sm text-theme-text-secondary mb-4">{t("projectMembers.intro")}</p>

        {members.length === 0 ? (
          <p className="text-sm text-theme-text-secondary mb-4">{t("projectMembers.empty")}</p>
        ) : (
          <ul className="divide-y divide-theme-border mb-4" data-testid="project-members">
            {members.map((m) => (
              <li key={m.user_id} className="flex items-center gap-3 py-2">
                <span className="flex-1 text-sm text-theme-text truncate">
                  {m.username || t("projectMembers.userFallback", { id: m.user_id })}
                  {m.user_id === me?.user_id && <span className="text-theme-text-secondary"> {t("projectMembers.you")}</span>}
                </span>
                {canEdit ? (
                  <select className="input !w-36" value={m.role} disabled={busy}
                    aria-label={t("projectMembers.roleFor", { name: m.username ?? m.user_id })}
                    onChange={(e) => run(() => sharingApi.updateProjectMember(projectId, m.user_id, e.target.value as MemberRole))}>
                    <option value="editor">{t("projectMembers.roleEditor")}</option>
                    <option value="viewer">{t("projectMembers.roleViewer")}</option>
                  </select>
                ) : (
                  <span className="badge">{roleLabel(m.role)}</span>
                )}
                {canEdit && (
                  <button type="button" className="btn-icon btn-ghost" disabled={busy}
                    aria-label={t("projectMembers.removeFor", { name: m.username ?? m.user_id })}
                    title={t("projectMembers.remove")}
                    onClick={() => {
                      if (window.confirm(t("projectMembers.removeConfirm", { name: m.username ?? m.user_id }))) {
                        run(() => sharingApi.removeProjectMember(projectId, m.user_id));
                      }
                    }}>
                    <Trash2 className="w-4 h-4" aria-hidden="true" />
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}

        {canEdit ? (
          <div className="flex flex-wrap items-end gap-2">
            <div className="flex-1 min-w-[10rem]">
              <label className="field-label" htmlFor={personId}>{t("projectMembers.person")}</label>
              <select id={personId} className="input" value={newUser} onChange={(e) => setNewUser(e.target.value)} disabled={busy}>
                <option value="">{t("projectMembers.choose")}</option>
                {candidates.map((u) => (
                  <option key={u.id} value={u.id}>{u.username}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="field-label" htmlFor={roleId}>{t("projectMembers.role")}</label>
              <select id={roleId} className="input !w-36" value={newRole} onChange={(e) => setNewRole(e.target.value as MemberRole)} disabled={busy}>
                <option value="viewer">{t("projectMembers.roleViewer")}</option>
                <option value="editor">{t("projectMembers.roleEditor")}</option>
              </select>
            </div>
            <button type="button" className="btn-primary" onClick={add} disabled={busy || !newUser}>
              <UserPlus className="w-4 h-4" aria-hidden="true" />
              {t("projectMembers.add")}
            </button>
          </div>
        ) : (
          <p className="text-xs text-theme-text-secondary">{t("projectMembers.readOnly")}</p>
        )}
        <p className="text-xs text-theme-text-secondary mt-4">{t("projectMembers.adminHint")}</p>
      </div>
    </div>
  );
}
