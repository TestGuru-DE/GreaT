// REQ-4025: Benutzerverwaltung (Admin-only)
// REQ-6005: i18n
import { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useAuthStore } from "../store/authStore";
import {
  fetchUsers,
  createUser,
  updateUser,
  deleteUser,
  changePassword,
  type AppUser,
} from "../api/usersApi";
import ModalFrame from "./ui/ModalFrame";

const ROLES = ["admin", "editor", "viewer"] as const;
type Role = (typeof ROLES)[number];

export default function UserManagement() {
  const { t } = useTranslation();
  const user = useAuthStore((s) => s.user);

  const [users, setUsers] = useState<AppUser[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Dialog-Zustaende
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState<AppUser | null>(null);
  const [showPasswordDialog, setShowPasswordDialog] = useState<AppUser | null>(null);

  // Formular-Daten
  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState<Role>("viewer");
  const [changePasswordValue, setChangePasswordValue] = useState("");

  const isAdmin = user?.role === "admin";

  useEffect(() => {
    if (isAdmin) loadUsers();
  }, [isAdmin]);

  async function loadUsers() {
    try {
      const data = await fetchUsers();
      setUsers(data);
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    }
  }

  async function handleCreateUser() {
    if (!newUsername || !newPassword) return;
    setLoading(true);
    setError(null);
    setSuccess(null);
    try {
      await createUser({
        username: newUsername,
        password: newPassword,
        role: newRole,
      });
      setNewUsername("");
      setNewPassword("");
      setNewRole("viewer");
      setShowCreateDialog(false);
      setSuccess(t('userManagement.createSuccess'));
      await loadUsers();
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRoleChange(userId: number, newRole: Role) {
    setError(null);
    setSuccess(null);
    try {
      await updateUser(userId, { role: newRole });
      setSuccess(t('userManagement.roleChanged'));
      await loadUsers();
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    }
  }

  async function handleToggleActive(user: AppUser) {
    setError(null);
    setSuccess(null);
    try {
      await updateUser(user.id, { is_active: !user.is_active });
      setSuccess(!user.is_active ? t('userManagement.activated') : t('userManagement.deactivated'));
      await loadUsers();
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    }
  }

  async function handleDeleteUser() {
    if (!showDeleteDialog) return;
    setError(null);
    setSuccess(null);
    try {
      await deleteUser(showDeleteDialog.id);
      setSuccess(t('userManagement.deleted', { username: showDeleteDialog.username }));
      setShowDeleteDialog(null);
      await loadUsers();
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
      setShowDeleteDialog(null);
    }
  }

  async function handleChangePassword() {
    if (!showPasswordDialog || !changePasswordValue) return;
    setError(null);
    setSuccess(null);
    try {
      await changePassword(showPasswordDialog.id, changePasswordValue);
      setSuccess(t('userManagement.passwordChanged'));
      setChangePasswordValue("");
      setShowPasswordDialog(null);
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    }
  }

  function roleLabel(role: string): string {
    return t(`userManagement.roles.${role}`);
  }

  // Nur fuer Admins sichtbar (nach allen Hooks, Regeln der Hooks)
  if (!isAdmin) {
    return null;
  }

  return (
    <section className="bg-theme-surface rounded-2xl border border-theme-border shadow-sm p-6 mb-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-theme-text">{t('userManagement.title')}</h2>
        <button
          onClick={() => {
            setShowCreateDialog(true);
            setError(null);
            setSuccess(null);
          }}
          className="px-4 py-2 text-sm font-medium bg-theme-accent hover:bg-theme-accent-hover text-theme-accent-text rounded transition"
        >
          {t('userManagement.createUser')}
        </button>
      </div>

      {error && (
        <p className="mb-3 text-sm text-theme-danger bg-theme-danger-soft border border-theme-danger-border rounded-lg px-3 py-2">
          {error}
        </p>
      )}

      {success && (
        <p className="mb-3 text-sm text-theme-success bg-theme-success-soft border border-theme-success-border rounded-lg px-3 py-2">
          {success}
        </p>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-theme-border">
              <th scope="col" className="text-left py-2 px-3 text-theme-text-secondary font-medium">{t('userManagement.columns.username')}</th>
              <th scope="col" className="text-left py-2 px-3 text-theme-text-secondary font-medium">{t('userManagement.columns.role')}</th>
              <th scope="col" className="text-left py-2 px-3 text-theme-text-secondary font-medium">{t('userManagement.columns.status')}</th>
              <th scope="col" className="text-right py-2 px-3 text-theme-text-secondary font-medium">{t('userManagement.columns.actions')}</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b border-theme-border hover:bg-theme-surface-hover">
                <td className="py-2 px-3 font-medium text-theme-text">{u.username}</td>
                <td className="py-2 px-3">
                  <select
                    value={u.role}
                    onChange={(e) => handleRoleChange(u.id, e.target.value as Role)}
                    className="px-2 py-1 rounded border border-theme-border bg-theme-bg text-theme-text text-sm"
                    aria-label={`${t('userManagement.columns.role')} ${u.username}`}
                  >
                    {ROLES.map((r) => (
                      <option key={r} value={r}>{roleLabel(r)}</option>
                    ))}
                  </select>
                </td>
                <td className="py-2 px-3">
                  <button
                    onClick={() => handleToggleActive(u)}
                    className={`px-2 py-1 rounded text-xs font-medium transition ${
                      u.is_active
                        ? "bg-theme-success-soft text-theme-success border border-theme-success-border"
                        : "bg-theme-surface-2 text-theme-text-secondary border border-theme-border"
                    }`}
                    aria-label={`${u.username} ${u.is_active ? t('userManagement.actions.deactivate') : t('userManagement.actions.activate')}`}
                  >
                    {u.is_active ? t('userManagement.status.active') : t('userManagement.status.inactive')}
                  </button>
                </td>
                <td className="py-2 px-3 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <button
                      onClick={() => {
                        setShowPasswordDialog(u);
                        setChangePasswordValue("");
                        setError(null);
                      }}
                      className="text-xs text-theme-link hover:underline"
                    >
                      {t('userManagement.actions.changePassword')}
                    </button>
                    {u.id !== user.user_id && (
                      <button
                        onClick={() => {
                          setShowDeleteDialog(u);
                          setError(null);
                        }}
                        className="text-xs text-theme-danger hover:underline"
                      >
                        {t('userManagement.actions.delete')}
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Dialog: Neuen Nutzer anlegen */}
      {showCreateDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <ModalFrame aria-label={t('userManagement.createDialog.title')} onClose={() => { setShowCreateDialog(false); setError(null); }} className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
            <h3 className="text-lg font-semibold text-theme-text mb-4">{t('userManagement.createDialog.title')}</h3>

            <div className="space-y-3">
              <div>
                <label htmlFor="um-field-1" className="block text-sm text-theme-text-secondary mb-1">{t('userManagement.createDialog.username')}</label>
                <input id="um-field-1"
                  type="text"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                  placeholder={t('userManagement.createDialog.usernamePlaceholder')}
                  className="w-full px-3 py-2 rounded border border-theme-border bg-theme-bg text-theme-text placeholder-theme-text-muted"
                />
              </div>

              <div>
                <label htmlFor="um-field-2" className="block text-sm text-theme-text-secondary mb-1">{t('userManagement.createDialog.password')}</label>
                <input id="um-field-2"
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder={t('userManagement.createDialog.passwordPlaceholder')}
                  className="w-full px-3 py-2 rounded border border-theme-border bg-theme-bg text-theme-text placeholder-theme-text-muted"
                />
              </div>

              <div>
                <label htmlFor="um-field-3" className="block text-sm text-theme-text-secondary mb-1">{t('userManagement.createDialog.role')}</label>
                <select id="um-field-3"
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value as Role)}
                  className="w-full px-3 py-2 rounded border border-theme-border bg-theme-bg text-theme-text"
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>{roleLabel(r)}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex flex-col gap-2 mt-5">
              <button
                onClick={handleCreateUser}
                disabled={loading || !newUsername || !newPassword}
                className="w-full px-4 py-2 bg-theme-accent hover:bg-theme-accent-hover disabled:opacity-50 text-theme-accent-text rounded-lg font-medium text-sm transition"
              >
                {loading ? t('userManagement.createDialog.createLoading') : t('userManagement.createDialog.create')}
              </button>

              <button
                onClick={() => {
                  setShowCreateDialog(false);
                  setError(null);
                }}
                className="w-full px-4 py-2 border border-theme-border text-theme-text-muted rounded-lg hover:bg-theme-surface-hover text-sm"
              >
                {t('userManagement.createDialog.cancel')}
              </button>
            </div>
          </ModalFrame>
        </div>
      )}

      {/* Dialog: Nutzer loeschen */}
      {showDeleteDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <ModalFrame aria-label={t('userManagement.deleteDialog.title')} onClose={() => setShowDeleteDialog(null)} className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
            <h3 className="text-lg font-semibold text-theme-text mb-3">{t('userManagement.deleteDialog.title')}</h3>
            <p className="text-sm text-theme-text-secondary mb-2">
              {t('userManagement.deleteDialog.confirm', { username: showDeleteDialog.username })}
            </p>
            <p className="text-sm text-theme-warning bg-theme-bg border-2 border-theme-warning rounded-lg px-3 py-2 mb-5">
              {t('userManagement.deleteDialog.warning')}
            </p>

            <div className="flex flex-col gap-2">
              <button
                onClick={handleDeleteUser}
                className="w-full px-4 py-2 bg-theme-danger-fill text-theme-accent-text rounded-lg hover:opacity-90 font-medium text-sm"
              >
                {t('userManagement.deleteDialog.confirmBtn')}
              </button>

              <button
                onClick={() => setShowDeleteDialog(null)}
                className="w-full px-4 py-2 border border-theme-border text-theme-text-muted rounded-lg hover:bg-theme-surface-hover text-sm"
              >
                {t('userManagement.deleteDialog.cancel')}
              </button>
            </div>
          </ModalFrame>
        </div>
      )}

      {/* Dialog: Passwort aendern */}
      {showPasswordDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <ModalFrame aria-label={t('userManagement.passwordDialog.title', { username: showPasswordDialog.username })} onClose={() => { setShowPasswordDialog(null); setChangePasswordValue(""); }} className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
            <h3 className="text-lg font-semibold text-theme-text mb-3">
              {t('userManagement.passwordDialog.title', { username: showPasswordDialog.username })}
            </h3>

            <div className="space-y-3">
              <div>
                <label htmlFor="um-field-4" className="block text-sm text-theme-text-secondary mb-1">{t('userManagement.passwordDialog.newPassword')}</label>
                <input id="um-field-4"
                  type="password"
                  value={changePasswordValue}
                  onChange={(e) => setChangePasswordValue(e.target.value)}
                  placeholder={t('userManagement.passwordDialog.newPasswordPlaceholder')}
                  className="w-full px-3 py-2 rounded border border-theme-border bg-theme-bg text-theme-text placeholder-theme-text-muted"
                />
              </div>
            </div>

            <div className="flex flex-col gap-2 mt-5">
              <button
                onClick={handleChangePassword}
                disabled={!changePasswordValue}
                className="w-full px-4 py-2 bg-theme-accent hover:bg-theme-accent-hover disabled:opacity-50 text-theme-accent-text rounded-lg font-medium text-sm transition"
              >
                {t('userManagement.passwordDialog.change')}
              </button>

              <button
                onClick={() => {
                  setShowPasswordDialog(null);
                  setChangePasswordValue("");
                }}
                className="w-full px-4 py-2 border border-theme-border text-theme-text-muted rounded-lg hover:bg-theme-surface-hover text-sm"
              >
                {t('userManagement.passwordDialog.cancel')}
              </button>
            </div>
          </ModalFrame>
        </div>
      )}
    </section>
  );
}