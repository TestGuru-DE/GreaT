// REQ-4023: Freigabe-Dialog. Mitglieder anzeigen, Person mit Rolle freigeben, Rolle aendern, entfernen.
// Nur Admins und Editoren mit Freigabe "Bearbeiten" koennen aendern.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import ProjectMembers from "../ProjectMembers";
import { sharingApi } from "../../api/sharingApi";
import { useAuthStore } from "../../store/authStore";
import i18n from "../../i18n";

vi.mock("../../api/sharingApi", () => ({
  sharingApi: {
    getProjectMembers: vi.fn(),
    listUsers: vi.fn(),
    addProjectMember: vi.fn(),
    updateProjectMember: vi.fn(),
    removeProjectMember: vi.fn(),
  },
}));

const MEMBERS = [
  { user_id: 2, username: "erika", role: "editor" },
  { user_id: 3, username: "lea", role: "viewer" },
];
const USERS = [
  { id: 1, username: "admin", role: "admin" },
  { id: 2, username: "erika", role: "editor" },
  { id: 3, username: "lea", role: "viewer" },
  { id: 4, username: "max", role: "editor" },
];

function login(id: number, role: string) {
  useAuthStore.setState({ user: { user_id: id, username: `u${id}`, role, is_active: true } });
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(sharingApi.getProjectMembers).mockReset().mockResolvedValue(MEMBERS as never);
  vi.mocked(sharingApi.listUsers).mockReset().mockResolvedValue(USERS);
  vi.mocked(sharingApi.addProjectMember).mockReset().mockResolvedValue();
  vi.mocked(sharingApi.updateProjectMember).mockReset().mockResolvedValue();
  vi.mocked(sharingApi.removeProjectMember).mockReset().mockResolvedValue();
});

describe("Freigabe-Dialog", () => {
  it("zeigt die Mitglieder und bietet nur noch nicht freigegebene Nicht-Admins an", async () => {
    login(2, "editor");
    render(<ProjectMembers projectId={7} onClose={vi.fn()} />);
    const list = await screen.findByTestId("project-members");
    expect(within(list).getByText(/erika/)).toHaveTextContent("(du)");
    expect(within(list).getByLabelText("Rolle für lea")).toHaveValue("viewer");
    const person = await screen.findByRole("combobox", { name: "Person" });
    await waitFor(() => expect(within(person).getAllByRole("option").map((o) => o.textContent))
      .toEqual(["Person auswählen …", "max"]));
  });

  it("gibt frei, aendert die Rolle und entfernt nach Rueckfrage", async () => {
    login(1, "admin");
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(true);
    render(<ProjectMembers projectId={7} onClose={vi.fn()} />);
    await screen.findByTestId("project-members");
    const person = await screen.findByRole("combobox", { name: "Person" });
    await waitFor(() => expect(within(person).getAllByRole("option")).toHaveLength(2));
    fireEvent.change(person, { target: { value: "4" } });
    fireEvent.change(screen.getByRole("combobox", { name: "Rolle" }), { target: { value: "editor" } });
    fireEvent.click(screen.getByRole("button", { name: "Freigeben" }));
    await waitFor(() => expect(sharingApi.addProjectMember).toHaveBeenCalledWith(7, 4, "editor"));

    fireEvent.change(screen.getByLabelText("Rolle für lea"), { target: { value: "editor" } });
    await waitFor(() => expect(sharingApi.updateProjectMember).toHaveBeenCalledWith(7, 3, "editor"));

    fireEvent.click(screen.getByRole("button", { name: "Freigabe für lea entfernen" }));
    await waitFor(() => expect(sharingApi.removeProjectMember).toHaveBeenCalledWith(7, 3));
    confirmSpy.mockRestore();
  });

  it("zeigt Lesern nur die Liste ohne Bedienelemente", async () => {
    login(3, "viewer");
    render(<ProjectMembers projectId={7} onClose={vi.fn()} />);
    await screen.findByTestId("project-members");
    expect(screen.queryByRole("button", { name: "Freigeben" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Rolle für lea")).not.toBeInTheDocument();
    expect(screen.getByText(/Freigaben ändern können Administratoren/)).toBeInTheDocument();
    expect(sharingApi.listUsers).not.toHaveBeenCalled();
  });

  it("schliesst mit Esc", async () => {
    login(1, "admin");
    const onClose = vi.fn();
    render(<ProjectMembers projectId={7} onClose={onClose} />);
    await screen.findByTestId("project-members");
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalled();
  });
});
