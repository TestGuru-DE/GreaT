import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SettingsPage from '../SettingsPage';
import { useAuthStore } from '../../store/authStore';

// REQ-6005: i18n mock for SettingsPage tests
vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, params?: Record<string, unknown>) => {
      const tr: Record<string, string> = {
        "settings.title": "Einstellungen",
        "settings.appearance.title": "Erscheinungsbild",
        "settings.appearance.description": "Waehle ein Theme fuer die Oberflaeche. Die Einstellung wird automatisch gespeichert.",
        "settings.backup.title": "Datensicherung",
        "settings.backup.create.title": "Sicherung erstellen",
        "settings.backup.create.passwordPlaceholder": "Passwort (optional, fuer Verschluesselung)",
        "settings.backup.create.downloadBtn": "Sicherung herunterladen",
        "settings.backup.create.downloadBtnLoading": "Lädt...",
        "settings.backup.restore.title": "Sicherung wiederherstellen",
        "settings.backup.restore.passwordPlaceholder": "Passwort (falls verschluesselt)",
        "settings.backup.restore.restoreBtn": "Wiederherstellen",
        "settings.backup.restore.restoreBtnLoading": "Verarbeitet...",
        "settings.backup.restore.success": "OK {{count}} Projekte wiederhergestellt",
        "settings.backup.restore.error": "Fehler: {{message}}",
        "settings.database.title": "Datenbank",
        "settings.database.description": "Alle Projekte, Kategorien, Werte und Generierungen werden vollstaendig auf den Startzustand zurueckgesetzt.",
        "settings.database.resetBtn": "Datenbank zuruecksetzen",
        "settings.database.dialog.title": "Datenbank wirklich zuruecksetzen?",
        "settings.database.dialog.confirm": "Bist du sicher? Du loescht damit alles.",
        "settings.database.dialog.warning": "Das Zuruecksetzen entfernt alle Projekte, Kategorien, Werte, Regeln und Generierungen von der Datenbank.",
        "settings.database.dialog.yesDoIt": "Ja mach",
        "settings.database.dialog.backupFirst": "Vorher Backup",
        "settings.database.dialog.cancel": "Ups nein",
        "settings.database.resetSuccessAdmin": "OK Datenbank wurde zurueckgesetzt.\\n\\nEin Standard-Admin wurde erstellt:\\nBenutzername: {{username}}\\n\\nBitte aendere das Passwort nach dem Login!",
        "settings.database.resetSuccess": "OK Datenbank wurde zurueckgesetzt. Deine Session bleibt aktiv.",
        "settings.database.resetError": "Fehler: {{message}}",
        "settings.dataclasses.title": "Datenklassen",
        "settings.dataclasses.description": "Beispielklassen importieren von Bug Magnet Git.<br /><span class=\"text-xs text-theme-text-muted\">Fuer die Inhalte ist der Urheber verantwortlich.</span>",
        "settings.dataclasses.source": "github.com/gojko/bugmagnet/blob/master/template/config.json",
        "settings.dataclasses.importing": "Importiere...",
        "settings.dataclasses.refresh": "Aktualisieren",
        "settings.dataclasses.importBtn": "Importieren",
        "settings.dataclasses.importSuccess": "OK Import abgeschlossen ({{count}} Knoten)",
        "settings.dataclasses.importError": "Fehler: {{message}}",
        "portInfo.title": "Server-Port",
        "portInfo.text": "Die Oberfläche läuft auf Port {{port}}. Den Port legst du beim Start fest: Umgebungsvariable GREAT_PORT vor Start.bat oder Start.sh setzen und den Server neu starten.",
        "portInfo.example": "set GREAT_PORT=9000 && Start.bat",
        "maxTestCases.title": "Maximale Anzahl Testfälle",
        "maxTestCases.label": "Obergrenze pro Generierung",
        "maxTestCases.description": "Standard ist <strong>{{default}}</strong>. Verhindert, dass eine Generierung unbegrenzt viele Testfälle erzeugt.",
        "maxTestCases.currentLimit": "Aktuell gewählte Obergrenze:",
        "maxTestCases.save": "Speichern",
        "maxTestCases.success": "Obergrenze auf {{count}} Testfälle gesetzt. Wird ab der nächsten Generierung angewendet.",
        "maxTestCases.error": "Ungültiger Wert.",
        "themeSwitcher.normal": "☀️ Normal",
        "themeSwitcher.dark": "🌙 Dark",
        "themeSwitcher.steampunk": "⚙️ Steampunk",
        "themeSwitcher.rainbow": "🌈 Rainbow",
        "themeSwitcher.heavyMetal": "🤘 Heavy Metal",
        "themeSwitcher.system": "🖥️ System (OS)",
      };
      let v = tr[key] ?? key;
      if (params) v = v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(params[k] ?? ""));
      return v;
    },
    i18n: { language: "de" },
  }),
}));

// Admin-Karten mit eigener API (hier nicht Gegenstand)
vi.mock('../../components/UpdatesCard', () => ({ default: () => null }));
vi.mock('../../components/UserManagement', () => ({ default: () => null }));
vi.mock('../../components/ApiTokensCard', () => ({ default: () => null }));
vi.mock('../../components/AiSettingsCard', () => ({ default: () => null }));
vi.mock('../../components/AiChainCard', () => ({ default: () => null }));

vi.mock('../../api/client', () => ({
  backupApi: {
    create: vi.fn(),
    restore: vi.fn(),
    reset: vi.fn(),
  },
  datanodesApi: {
    importBugMagnet: vi.fn(),
    getBugMagnetStatus: vi.fn(),
    importUser: vi.fn(),
  },
}));

import { backupApi, datanodesApi } from '../../api/client';

beforeEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();

  vi.stubGlobal('URL.createObjectURL', vi.fn(() => 'blob:test-url'));

  (backupApi.create as any).mockResolvedValue(new Blob(['backup-zip']));
  (backupApi.reset as any).mockResolvedValue({ status: 'ok', reset: true });
  (backupApi.restore as any).mockResolvedValue({ projects_restored: 0 });
  (datanodesApi.getBugMagnetStatus as any).mockResolvedValue({ imported: false });
  // Datensicherung und Zuruecksetzen sind Admins vorbehalten
  useAuthStore.setState({ user: { user_id: 1, username: "admin", role: "admin", is_active: true } });
});

describe('SettingsPage', () => {
  // B-49: Kein Eingabefeld mehr (wirkte nur im Browser), sondern Hinweis auf GREAT_PORT
  it('shows the server port hint instead of a port input', () => {
    render(<SettingsPage />);

    expect(screen.getByText(/Server-Port/i)).toBeInTheDocument();
    expect(screen.getByText(/GREAT_PORT=9000/)).toBeInTheDocument();
    expect(screen.queryByLabelText(/Bevorzugter Port/i)).not.toBeInTheDocument();
  });

  it('does not render mojibake artifacts anywhere on the page', () => {
    // Bugfix-Scope: kaputte Emoji-Escapes (z.B. ðŸ'¾, ðŸ—‚ï¸, â³, âœ…, âŒ) duerfen nicht sichtbar sein.
    const { container } = render(<SettingsPage />);

    expect(container.textContent).not.toMatch(/ðŸ/);
    expect(container.textContent).not.toMatch(/â³|âœ…|âŒ/);
  });

  it('does not render a visible "(REQ-4011)" traceability marker in the UI', () => {
    // Bugfix-Scope: Requirement-IDs sind Doku-Traceability, keine UI-Texte.
    render(<SettingsPage />);

    expect(screen.queryByText(/\(REQ-4011\)/)).not.toBeInTheDocument();
  });

  it('renders the backup section heading with a real emoji instead of a mojibake sequence', () => {
    render(<SettingsPage />);

    expect(screen.getByText(/Datensicherung/i)).toBeInTheDocument();
  });

  it('renders the data classes section heading without mojibake', () => {
    render(<SettingsPage />);

    expect(screen.getByText(/Datenklassen/i)).toBeInTheDocument();
  });

  // REQ-4018
  it('renders the max-testcases settings block with default 1000', () => {
    render(<SettingsPage />);

    expect(screen.getByText(/Maximale Anzahl Testfälle/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Obergrenze pro Generierung/i)).toHaveValue(1000);
  });

  it('renders the reset database button and protection dialog', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    const button = screen.getByRole('button', { name: /Datenbank zuruecksetzen|Datenbank loeschen/i });
    expect(button).toBeInTheDocument();

    await user.click(button);

    const dialog = screen.getByRole('dialog', { name: /Datenbank wirklich zuruecksetzen\?/i });
    expect(dialog).toBeInTheDocument();
    expect(within(dialog).getByRole('button', { name: /Ja mach/i })).toBeInTheDocument();
    expect(within(dialog).getByRole('button', { name: /Vorher Backup/i })).toBeInTheDocument();
    expect(within(dialog).getByRole('button', { name: /Ups nein/i })).toBeInTheDocument();
  });

  it('triggers backup before database reset when choosing backup option', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    await user.click(screen.getByRole('button', { name: /Datenbank zuruecksetzen|Datenbank loeschen/i }));
    // Zuruecksetzen ersetzt alle Daten: erst nach Eingabe des eigenen Passworts moeglich
    await user.type(screen.getByLabelText('settings.database.dialog.currentPassword'), 'geheim-123');
    await user.click(screen.getByRole('button', { name: /Vorher Backup/i }));

    expect(backupApi.create).toHaveBeenCalled();
    expect(backupApi.reset).toHaveBeenCalledWith('geheim-123');
  });

  it('resets the database when the confirmation is accepted', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    await user.click(screen.getByRole('button', { name: /Datenbank zuruecksetzen|Datenbank loeschen/i }));
    expect(screen.getByRole('button', { name: /Ja mach/i })).toBeDisabled();
    await user.type(screen.getByLabelText('settings.database.dialog.currentPassword'), 'geheim-123');
    await user.click(screen.getByRole('button', { name: /Ja mach/i }));

    expect(backupApi.reset).toHaveBeenCalledWith('geheim-123');
  });

  it('restores a backup only with the current password', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    const file = new File(['zip'], 'b.zip', { type: 'application/zip' });
    const fileInput = document.querySelector('input[type="file"][accept=".zip"]') as HTMLInputElement;
    await user.upload(fileInput, file);
    const restoreBtn = screen.getByRole('button', { name: /Wiederherstellen/i });
    expect(restoreBtn).toBeDisabled();
    await user.type(screen.getByLabelText('settings.backup.restore.currentPassword'), 'geheim-123');
    await user.click(restoreBtn);

    expect(backupApi.restore).toHaveBeenCalledWith(file, undefined, 'geheim-123');
  });

  it('rejects a too short password for an encrypted backup', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    await user.type(screen.getByPlaceholderText(/Passwort \(optional, fuer Verschluesselung\)/), 'kurz');
    expect(screen.getByRole('button', { name: /Sicherung herunterladen/i })).toBeDisabled();
    expect(screen.getByText('settings.backup.create.passwordTooShort')).toBeInTheDocument();
  });

  // REQ-4027 AK-12 / REQ-4028: Kein Passwort mehr nach Reset anzeigen
  it('does not display any password in the reset status message (REQ-4027 AK-12)', () => {
    // Nach REQ-4027/4028 duerfe keine Passwoerter mehr im Klartext angezeigt werden.
    // Vorher wurde "Passwort: admin123" angezeigt.
    const { container } = render(<SettingsPage />);

    // Kein "admin123" oder "changeme123!" im Text
    expect(container.textContent).not.toMatch(/admin123/);
    expect(container.textContent).not.toMatch(/changeme123!/);
    // Kein generisches "Passwort:" mit Klartext-Wert
    expect(container.textContent).not.toMatch(/Passwort:\s*\S+/i);
  });

  it('cancels the database reset without sending reset request', async () => {
    const user = userEvent.setup();
    render(<SettingsPage />);

    await user.click(screen.getByRole('button', { name: /Datenbank zuruecksetzen|Datenbank loeschen/i }));
    await user.click(screen.getByRole('button', { name: /Ups nein/i }));

    expect(screen.queryByRole('dialog', { name: /Datenbank wirklich zuruecksetzen\?/i })).not.toBeInTheDocument();
    // reset should not have been called - only create might have been called for backup
    expect(backupApi.reset).not.toHaveBeenCalled();
  });
});

describe('SettingsPage fuer Nicht-Admins', () => {
  it('zeigt statt Sicherung und Zuruecksetzen nur einen Hinweis', () => {
    useAuthStore.setState({ user: { user_id: 2, username: "ed", role: "editor", is_active: true } });
    render(<SettingsPage />);
    expect(screen.getByTestId('settings-admin-only')).toBeInTheDocument();
    expect(screen.queryByText('Sicherung herunterladen')).not.toBeInTheDocument();
    expect(screen.queryByText('Datenbank zuruecksetzen')).not.toBeInTheDocument();
  });
});
