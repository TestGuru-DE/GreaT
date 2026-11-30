// REQ-4025: Tests fuer UserManagement-Komponente
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import UserManagement from "../UserManagement";
import { useAuthStore } from "../../store/authStore";

// REQ-6005: i18n mock for UserManagement tests
vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, params?: Record<string, unknown>) => {
      const tr: Record<string, string> = {
        "userManagement.title": "Benutzerverwaltung",
        "userManagement.createUser": "Neuen Nutzer anlegen",
        "userManagement.createSuccess": "Nutzer erfolgreich erstellt",
        "userManagement.roleChanged": "Rolle erfolgreich geaendert",
        "userManagement.activated": "Nutzer ist jetzt aktiv",
        "userManagement.deactivated": "Nutzer ist jetzt inaktiv",
        "userManagement.deleted": "Nutzer \"{{username}}\" erfolgreich geloescht",
        "userManagement.passwordChanged": "Passwort erfolgreich geaendert",
        "userManagement.columns.username": "Benutzername",
        "userManagement.columns.role": "Rolle",
        "userManagement.columns.status": "Status",
        "userManagement.columns.actions": "Aktionen",
        "userManagement.roles.admin": "Admin",
        "userManagement.roles.editor": "Editor",
        "userManagement.roles.viewer": "Viewer",
        "userManagement.status.active": "aktiv",
        "userManagement.status.inactive": "inaktiv",
        "userManagement.actions.changePassword": "Passwort aendern",
        "userManagement.actions.delete": "Loeschen",
        "userManagement.actions.deactivate": "deaktivieren",
        "userManagement.actions.activate": "aktivieren",
        "userManagement.createDialog.title": "Neuen Nutzer anlegen",
        "userManagement.createDialog.username": "Benutzername",
        "userManagement.createDialog.usernamePlaceholder": "Benutzername",
        "userManagement.createDialog.password": "Passwort",
        "userManagement.createDialog.passwordPlaceholder": "Passwort",
        "userManagement.createDialog.role": "Rolle",
        "userManagement.createDialog.create": "Erstellen",
        "userManagement.createDialog.createLoading": "...",
        "userManagement.createDialog.cancel": "Abbrechen",
        "userManagement.deleteDialog.title": "Nutzer loeschen",
        "userManagement.deleteDialog.confirm": "Moechtest du den Nutzer <strong>{{username}}</strong> wirklich loeschen?",
        "userManagement.deleteDialog.warning": "Diese Aktion kann nicht rueckgaengig gemacht werden.",
        "userManagement.deleteDialog.confirmBtn": "Ja - loeschen",
        "userManagement.deleteDialog.cancel": "Abbrechen",
        "userManagement.passwordDialog.title": "Passwort aendern fuer {{username}}",
        "userManagement.passwordDialog.newPassword": "Neues Passwort",
        "userManagement.passwordDialog.newPasswordPlaceholder": "Neues Passwort",
        "userManagement.passwordDialog.change": "Aendern",
        "userManagement.passwordDialog.cancel": "Abbrechen",
      };
      let v = tr[key] ?? key;
      if (params) v = v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(params[k] ?? ""));
      return v;
    },
    i18n: { language: "de" },
  }),
}));

// Mock useAuthStore
vi.mock("../../store/authStore", () => ({
  useAuthStore: vi.fn(),
}));

// Mock usersApi
vi.mock("../../api/usersApi", () => ({
  fetchUsers: vi.fn(),
  createUser: vi.fn(),
  updateUser: vi.fn(),
  deleteUser: vi.fn(),
  changePassword: vi.fn(),
}));

import { fetchUsers, createUser, updateUser, deleteUser, changePassword } from "../../api/usersApi";

// Typen fuer Mock-Daten
interface MockUser {
  id: number;
  username: string;
  role: string;
  is_active: boolean;
}

describe("UserManagement - REQ-4025", () => {
  const mockUsers: MockUser[] = [
    { id: 1, username: "admin", role: "admin", is_active: true },
    { id: 2, username: "editor1", role: "editor", is_active: true },
    { id: 3, username: "viewer1", role: "viewer", is_active: false },
  ];

  // So liefert /auth/me den angemeldeten Nutzer (ID als user_id)
  const mockCurrentUser = {
    user_id: 1,
    username: "admin",
    role: "admin",
    is_active: true,
  };

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  function setupAuth(user: MockUser) {
    vi.mocked(useAuthStore).mockImplementation((selector: any) => {
      const state = {
        user,
        isLoading: false,
        error: null,
        login: vi.fn(),
        logout: vi.fn(),
        loadUser: vi.fn(),
        refresh: vi.fn(),
      };
      // @ts-expect-error - selector returns the right value
      return selector(state);
    });
  }

  it("zeigt nichts fuer nicht-Admin-User", () => {
    setupAuth({ ...mockCurrentUser, role: "editor" });
    (fetchUsers as any).mockResolvedValue(mockUsers);

    const { container } = render(<UserManagement />);
    expect(container.textContent).toBe("");
  });

  it("zeigt die Komponente fuer Admin-User", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("Benutzerverwaltung")).toBeInTheDocument();
    });
  });

  it("zeigt alle Nutzer in der Tabelle", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("admin")).toBeInTheDocument();
      expect(screen.getByText("editor1")).toBeInTheDocument();
      expect(screen.getByText("viewer1")).toBeInTheDocument();
    });
  });

  it("zeigt Rollen und Status in der Tabelle", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    render(<UserManagement />);

    await waitFor(() => {
      // Die Rolle-Spalte zeigt die selected Option des <select>
      // Die Optionen sind "Admin", "Editor", "Viewer" (kapitalisiert)
      // Der erste User (admin) hat Rolle "admin" -> zeigt "Admin"
      // Der zweite User (editor1) hat Rolle "editor" -> zeigt "Editor"
      // Der dritte User (viewer1) hat Rolle "viewer" -> zeigt "Viewer"
      // Wir pruefen, dass die select-Elemente die korrekten Rollen als selected haben
      const selects = screen.getAllByRole("combobox");
      expect(selects.length).toBe(3);
      expect(selects[0].value).toBe("admin");
      expect(selects[1].value).toBe("editor");
      expect(selects[2].value).toBe("viewer");

      // Status-Toggles sollten sichtbar sein
      const activeBtns = screen.getAllByText("aktiv");
      expect(activeBtns.length).toBe(2); // admin und editor1 sind aktiv
    });
  });

  it("zeigt 'Neuen Nutzer anlegen' Button", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Neuen Nutzer anlegen/i })).toBeInTheDocument();
    });
  });

  it("oeffnet den 'Neuen Nutzer' Dialog beim Klick", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    render(<UserManagement />);

    await waitFor(async () => {
      const btn = screen.getByRole("button", { name: /Neuen Nutzer anlegen/i });
      fireEvent.click(btn);

      // Nach dem Klick sollte der Dialog sichtbar sein
      expect(screen.getByPlaceholderText(/Benutzername/i)).toBeInTheDocument();
      expect(screen.getByPlaceholderText(/Passwort/i)).toBeInTheDocument();
    });
  });

  it("sendet POST beim Erstellen eines neuen Nutzers", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (createUser as any).mockResolvedValue({ id: 99, username: "newuser", role: "viewer", is_active: true });

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(async () => {
      const btn = screen.getByRole("button", { name: /Neuen Nutzer anlegen/i });
      fireEvent.click(btn);

      const usernameInput = screen.getByPlaceholderText(/Benutzername/i);
      fireEvent.change(usernameInput, { target: { value: "newuser" } });

      const passwordInput = screen.getByPlaceholderText(/Passwort/i);
      fireEvent.change(passwordInput, { target: { value: "secret123" } });

      const roleSelect = screen.getByRole("combobox");
      fireEvent.change(roleSelect, { target: { value: "editor" } });

      const createBtn = screen.getByRole("button", { name: /Erstellen/i });
      fireEvent.click(createBtn);
    });

    await waitFor(() => {
      expect(createUser).toHaveBeenCalledWith(
        expect.objectContaining({
          username: "newuser",
          password: "secret123",
          role: "editor",
        })
      );
    });
  });

  it("sendet PUT beim Aendern der Rolle", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (updateUser as any).mockResolvedValue(undefined);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("editor1")).toBeInTheDocument();
    });

    // Finde den Rolle-Dropdown und aendere ihn
    const roleSelects = screen.getAllByRole("combobox");
    if (roleSelects.length > 0) {
      const targetSelect = roleSelects[1] || roleSelects[0];
      fireEvent.change(targetSelect, { target: { value: "admin" } });
    }

    await waitFor(() => {
      expect(updateUser).toHaveBeenCalled();
    });
  });

  it("zeigt Bestaetigungsdialog beim Loeschen eines Nutzers", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("editor1")).toBeInTheDocument();
    });

    // Klicke Loesch-Button
    const deleteButtons = screen.getAllByRole("button", { name: /Loeschen/i });
    if (deleteButtons.length > 0) {
      fireEvent.click(deleteButtons[0]);
    }

    await waitFor(() => {
      expect(screen.getByText(/wirklich loeschen/i)).toBeInTheDocument();
    });
  });

  it("sendet DELETE beim Bestaetigen des Loeschens", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (deleteUser as any).mockResolvedValue(undefined);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("editor1")).toBeInTheDocument();
    });

    // Klicke Loesch-Button und bestaetige
    const deleteButtons = screen.getAllByRole("button", { name: /Loeschen/i });
    if (deleteButtons.length > 0) {
      fireEvent.click(deleteButtons[0]);
    }

    await waitFor(() => {
      const confirmBtn = screen.getByRole("button", { name: /Ja.*loeschen/i });
      fireEvent.click(confirmBtn);
    });

    await waitFor(() => {
      expect(deleteUser).toHaveBeenCalled();
    });
  });

  it("versteckt Loesch-Button fuer den eigenen Account", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("admin")).toBeInTheDocument();
    });

    // Der Admin (id=1) sollte keinen Loesch-Button haben
    // Nur 2 Loesch-Buttons (fuer editor1 und viewer1), nicht 3
    const deleteButtons = screen.getAllByRole("button", { name: /Loeschen/i });
    expect(deleteButtons.length).toBe(2);
  });

  it("oeffnet den Passwort-Dialog beim Klick auf 'Passwort aendern'", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("editor1")).toBeInTheDocument();
    });

    // Klicke Passwort-aendern Button
    const passwordButtons = screen.getAllByRole("button", { name: /Passwort aendern/i });
    if (passwordButtons.length > 0) {
      fireEvent.click(passwordButtons[0]);
    }

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Neues Passwort/i)).toBeInTheDocument();
    });
  });

  it("sendet PUT beim Aendern des Passworts", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (changePassword as any).mockResolvedValue(undefined);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(async () => {
      expect(screen.getByText("editor1")).toBeInTheDocument();

      // Oeffne Passwort-Dialog und aendere Passwort
      const passwordButtons = screen.getAllByRole("button", { name: /Passwort aendern/i });
      if (passwordButtons.length > 0) {
        fireEvent.click(passwordButtons[0]);
      }

      const passwordInput = screen.getByPlaceholderText(/Neues Passwort/i);
      fireEvent.change(passwordInput, { target: { value: "newpass123" } });

      // Der Button im Dialog hat den Text "Aendern" (oder "Aendern" mit Umlaut)
      const buttons = screen.getAllByRole("button");
      const changeBtn = buttons.find(b => /Aendern/.test(b.textContent || ""));
      if (changeBtn) {
        fireEvent.click(changeBtn);
      }
    });

    await waitFor(() => {
      expect(changePassword).toHaveBeenCalled();
    });
  });

  it("zeigt Fehlermeldung bei fehlgeschlagenem API-Aufruf", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (createUser as any).mockRejectedValue(new Error("Benutzername existiert bereits"));

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(async () => {
      const btn = screen.getByRole("button", { name: /Neuen Nutzer anlegen/i });
      fireEvent.click(btn);

      const usernameInput = screen.getByPlaceholderText(/Benutzername/i);
      fireEvent.change(usernameInput, { target: { value: "admin" } });

      const passwordInput = screen.getByPlaceholderText(/Passwort/i);
      fireEvent.change(passwordInput, { target: { value: "secret" } });

      const createBtn = screen.getByRole("button", { name: /Erstellen/i });
      fireEvent.click(createBtn);
    });

    await waitFor(() => {
      expect(screen.getByText("Benutzername existiert bereits")).toBeInTheDocument();
    });
  });

  it("schaltet Nutzer aktiv/inaktiv mit Toggle", async () => {
    (fetchUsers as any).mockResolvedValue(mockUsers);
    (updateUser as any).mockResolvedValue(undefined);

    setupAuth(mockCurrentUser);

    render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("viewer1")).toBeInTheDocument();
    });

    // Finde und klicke den Aktiv/Toggle-Button fuer viewer1 (is_active: false)
    const toggleButtons = screen.getAllByRole("button", { name: /aktiv/i });
    if (toggleButtons.length > 0) {
      fireEvent.click(toggleButtons[0]);
    }

    await waitFor(() => {
      expect(updateUser).toHaveBeenCalled();
    });
  });

  it("nutzt Theme-Tokens statt hartkodierter Farben", async () => {
    setupAuth(mockCurrentUser);
    (fetchUsers as any).mockResolvedValue(mockUsers);

    const { container } = render(<UserManagement />);

    await waitFor(() => {
      expect(screen.getByText("Benutzerverwaltung")).toBeInTheDocument();
    });

    // Sollte theme-tokens verwenden
    const themed = container.querySelector(".bg-theme-surface");
    expect(themed).not.toBeNull();
  });
});