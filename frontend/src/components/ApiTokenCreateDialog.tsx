// REQ-6012: API-Token-Erstellungs-Dialog

import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { createToken, CreateTokenRequest } from '../api/apiTokensApi';
import { expiresAtToDays, localDateInDays } from '../lib/tokenExpiry';
import { useAuthStore } from '../store/authStore';
import { usersApi, type AppUser } from '../api/usersApi';
import { TriangleAlert } from "lucide-react";
import ModalFrame from './ui/ModalFrame';

const ALL_SCOPES = [
  'projects:read',
  'projects:write',
  'generate',
  'export',
  'models:read',
  'models:write',
];

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}

export default function ApiTokenCreateDialog({ open, onClose, onCreated }: Props) {
  const { t } = useTranslation();
  const [name, setName] = useState('');
  // Vorschlag 90 Tage; lokales Datum, damit nachts nicht 89 Tage herauskommen
  const [expiresAt, setExpiresAt] = useState(() => localDateInDays(90));
  const [scopes, setScopes] = useState<string[]>(['projects:read']);
  const [createdToken, setCreatedToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  // BUG A-01: Admins koennen Tokens fuer technische Nutzer (api_user) anlegen
  const isAdmin = useAuthStore((s) => s.user?.role === 'admin');
  const [technicalUsers, setTechnicalUsers] = useState<AppUser[]>([]);
  const [ownerId, setOwnerId] = useState<number | ''>('');

  useEffect(() => {
    if (!open || !isAdmin) return;
    usersApi.list()
      .then((users) => setTechnicalUsers(users.filter((u) => u.role === 'api_user' && u.is_active)))
      .catch(() => setTechnicalUsers([]));
  }, [open, isAdmin]);

  const toggleScope = useCallback((s: string) => {
    setScopes(prev => prev.includes(s) ? prev.filter(x => x !== s) : [...prev, s]);
  }, []);

  const handleCreate = useCallback(async () => {
    if (!name.trim()) {
      setError(t('settings.apiTokens.nameRequired'));
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const req: CreateTokenRequest = { name: name.trim(), expires_in_days: expiresAtToDays(expiresAt), scopes }; // BUG A-04
      if (ownerId !== '') req.user_id = ownerId; // BUG A-01
      const res = await createToken(req);
      setCreatedToken(res.token);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e)); // ApiError liefert lesbare Meldung
    } finally {
      setLoading(false);
    }
  }, [name, expiresAt, scopes, ownerId, t]);

  const handleCopy = useCallback(() => {
    if (createdToken) navigator.clipboard.writeText(createdToken);
  }, [createdToken]);

  const handleClose = useCallback(() => {
    setName('');
    setCreatedToken(null);
    setError(null);
    onClose();
  }, [onClose]);

  const handleConfirm = useCallback(() => {
    setCreatedToken(null);
    onCreated();
    onClose();
  }, [onCreated, onClose]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <ModalFrame aria-labelledby="api-token-create-title" onClose={createdToken ? handleConfirm : handleClose}
        className="bg-theme-surface rounded-lg shadow-xl p-6 w-full max-w-lg max-h-[90vh] overflow-auto">
        <h2 id="api-token-create-title" className="text-xl font-bold mb-4 ">
          {t('settings.apiTokens.createTitle')}
        </h2>

        {!createdToken ? (
          <>
            <div className="mb-4">
              <label htmlFor="token-name" className="block text-sm font-medium mb-1 ">
                {t('settings.apiTokens.name')} *
              </label>
              <input
                id="token-name"
                type="text"
                required
                aria-required="true"
                value={name}
                onChange={e => setName(e.target.value)}
                className="w-full border rounded px-3 py-2 "
                placeholder={t('settings.apiTokens.namePlaceholder')}
              />
            </div>

            {isAdmin && technicalUsers.length > 0 && (
              <div className="mb-4">
                <label htmlFor="token-owner" className="block text-sm font-medium mb-1 ">
                  {t('settings.apiTokens.owner')}
                </label>
                <select
                  id="token-owner"
                  value={ownerId}
                  onChange={(e) => setOwnerId(e.target.value === '' ? '' : Number(e.target.value))}
                  className="w-full border rounded px-3 py-2 "
                >
                  <option value="">{t('settings.apiTokens.ownerSelf')}</option>
                  {technicalUsers.map((u) => (
                    <option key={u.id} value={u.id}>{u.username}</option>
                  ))}
                </select>
                <p className="text-xs text-theme-text-secondary mt-1">{t('settings.apiTokens.ownerHint')}</p>
              </div>
            )}

            <div className="mb-4">
              <label htmlFor="token-expires" className="block text-sm font-medium mb-1 ">
                {t('settings.apiTokens.expiresAt')} *
              </label>
              <input
                id="token-expires"
                aria-describedby="token-expires-hint"
                type="date"
                value={expiresAt}
                onChange={e => setExpiresAt(e.target.value)}
                min={localDateInDays(0)}
                max={localDateInDays(365)}
                className="w-full border rounded px-3 py-2 "
              />
              <p id="token-expires-hint" className="text-xs text-theme-text-secondary mt-1">{t('settings.apiTokens.expiresAtHint')}</p>
            </div>

            <fieldset className="mb-4">
              <legend className="block text-sm font-medium mb-2 ">
                {t('settings.apiTokens.scopes')}
              </legend>
              <div className="space-y-2">
                {ALL_SCOPES.map(scope => (
                  <label key={scope} className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={scopes.includes(scope)}
                      onChange={() => toggleScope(scope)}
                      className="rounded"
                    />
                    <span className="text-sm ">
                      <code className="bg-theme-surface-2 px-1 rounded">{scope}</code>
                      {' '}{t(`settings.apiTokens.scopeDescriptions.${scope}`)}
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            {error && <p role="alert" className="text-theme-danger text-sm mb-4">{error}</p>}

            <div className="flex justify-end gap-2">
              <button onClick={handleClose} className="px-4 py-2 rounded border ">
                {t('common.cancel')}
              </button>
              <button
                onClick={handleCreate}
                disabled={loading}
                className="px-4 py-2 rounded bg-theme-accent text-white disabled:opacity-50"
              >
                {loading ? t('common.loading') : t('settings.apiTokens.createButton')}
              </button>
            </div>
          </>
        ) : (
          <>
            <div className="bg-theme-warning-soft border border-theme-warning-border rounded p-4 mb-4">
              <p className="text-theme-warning text-sm mb-2">
                <TriangleAlert className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('settings.apiTokens.warning')}
              </p>
              <div className="flex items-center gap-2">
                <code className="flex-1 bg-theme-surface border rounded px-3 py-2 text-sm font-mono break-all">
                  {createdToken}
                </code>
                <button
                  onClick={handleCopy}
                  className="px-3 py-2 rounded border text-sm whitespace-nowrap"
                >
                  {t('settings.apiTokens.copyButton')}
                </button>
              </div>
            </div>
            <div className="flex justify-end">
              <button onClick={handleConfirm} className="px-4 py-2 rounded bg-theme-accent text-white">
                {t('settings.apiTokens.understood')}
              </button>
            </div>
          </>
        )}
      </ModalFrame>
    </div>
  );
}