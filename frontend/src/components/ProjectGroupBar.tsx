// Ausgewaehlte Projekte einer Projektgruppe zuordnen (bestehende oder neue Gruppe) oder herausnehmen.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { FolderTree } from "lucide-react";
import { groupsApi, type ProjectGroup } from "../api/client";
import { ApiError } from "../api/ApiError";
import { useTourStore } from "../store/tourStore";

interface Props {
  groups: ProjectGroup[];
  projectIds: number[];
  onDone: (message: string) => void;
  onError: (message: string) => void;
}

const NEW = "new";
const NONE = "none";

export default function ProjectGroupBar({ groups, projectIds, onDone, onError }: Props) {
  const { t } = useTranslation();
  const [target, setTarget] = useState<string>(groups[0] ? String(groups[0].id) : NEW);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);

  const apply = async () => {
    setBusy(true);
    try {
      let gid: number | null = null;
      if (target === NEW) gid = (await groupsApi.create(name.trim())).id;
      else if (target !== NONE) gid = Number(target);
      await groupsApi.assign(projectIds, gid);
      if (gid !== null) useTourStore.getState().complete("project_group");
      setName("");
      onDone(t(gid === null ? "projects.groups.removed" : "projects.groups.moved", { count: projectIds.length }));
    } catch (e) {
      onError(e instanceof ApiError && e.status === 409 ? t("projects.groups.exists") : e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex items-center gap-2 flex-wrap" data-testid="group-bar">
      <FolderTree className="w-4 h-4 text-theme-text-secondary" aria-hidden="true" />
      <label className="sr-only" htmlFor="group-target">{t("projects.groups.moveTo")}</label>
      <select id="group-target" className="input !py-1 !w-auto text-sm" value={target} data-testid="group-target"
        onChange={(e) => setTarget(e.target.value)}>
        {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        <option value={NEW}>{t("projects.groups.newGroup")}</option>
        <option value={NONE}>{t("projects.groups.removeFromGroup")}</option>
      </select>
      {target === NEW && (
        <input className="input !py-1 !w-56 text-sm" value={name} maxLength={200} data-testid="group-new-name"
          placeholder={t("projects.groups.newGroupName")} aria-label={t("projects.groups.newGroupName")}
          onChange={(e) => setName(e.target.value)} />
      )}
      <button type="button" className="btn-secondary !py-1" data-testid="group-apply"
        disabled={busy || (target === NEW && !name.trim())} onClick={() => void apply()}>
        {t("projects.groups.apply")}
      </button>
    </div>
  );
}
