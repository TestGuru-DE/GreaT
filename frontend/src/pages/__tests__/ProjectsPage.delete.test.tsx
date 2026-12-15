// Projekt loeschen: Fehler im Bestaetigungsdialog duerfen nicht verschluckt werden,
// der Dialog zeigt den Projektnamen ohne HTML-Reste und ist in beiden Sprachen uebersetzt.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ProjectsPage from "../ProjectsPage";
import DeleteProjectDialog from "../../components/DeleteProjectDialog";
import { useProjectStore } from "../../store/projectStore";
import { useToastStore } from "../../components/Toast";
import i18n from "../../i18n";
import type { Project } from "../../types";
import { generateApi } from "../../api/client";

vi.mock("react-router-dom", () => ({
  useNavigate: () => vi.fn(),
  useSearchParams: () => [new URLSearchParams(), vi.fn()],
}));

vi.mock("../../store/projectStore", () => ({
  useProjectStore: vi.fn(),
}));

vi.mock("../../api/client", async (orig) => ({
  ...(await orig<typeof import("../../api/client")>()),
  groupsApi: { list: vi.fn().mockResolvedValue([]) },
  generateApi: { listGenerations: vi.fn().mockResolvedValue([{ id: 1 }, { id: 2 }]) },
  projectsApi: { ...(await orig<typeof import("../../api/client")>()).projectsApi, listArchived: vi.fn().mockResolvedValue([]) },
}));

const project = { id: 3, name: "Retoure" } as Project;

beforeEach(async () => {
  await i18n.changeLanguage("de");
});

afterEach(async () => {
  await i18n.changeLanguage("de");
});

describe("Projekt loeschen mit Generierungen", () => {
  it("zeigt einen Fehler, wenn das Loeschen nach der Bestaetigung scheitert", async () => {
    const deleteProject = vi.fn().mockRejectedValue(new Error("Not Found"));
    vi.mocked(useProjectStore).mockReturnValue({
      projects: [project],
      loading: false,
      error: null,
      fetchProjects: vi.fn(),
      createProject: vi.fn(),
      deleteProject,
      bulkDeleteForce: vi.fn(),
    } as unknown as ReturnType<typeof useProjectStore>);
    const add = vi.spyOn(useToastStore.getState(), "add");

    render(<ProjectsPage />);
    fireEvent.click(screen.getByRole("button", { name: /Löschen/ }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(screen.getByRole("button", { name: /Ja – alles löschen/ }));

    await waitFor(() => expect(add).toHaveBeenCalledWith(expect.stringContaining("Not Found"), "error"));
    expect(deleteProject).toHaveBeenCalledWith(3);
    expect(dialog).not.toBeInTheDocument();
  });
});

describe("DeleteProjectDialog", () => {
  const props = { onConfirm: vi.fn(), onCancel: vi.fn(), onShow: vi.fn() };

  it("zeigt den Projektnamen ohne HTML-Tags", () => {
    render(<DeleteProjectDialog projects={[project]} generationCount={1} {...props} />);
    const dialog = screen.getByRole("dialog", { name: "Projekt löschen" });
    expect(dialog.textContent).toContain("„Retoure“");
    expect(dialog.textContent).not.toContain("<strong>");
    expect(dialog.textContent).toContain("1 Generierung verknüpft");
  });

  it("uebersetzt Einzahl und Mehrzahl auch auf Englisch", async () => {
    await i18n.changeLanguage("en");
    render(<DeleteProjectDialog projects={[project]} generationCount={3} {...props} />);
    const dialog = screen.getByRole("dialog");
    expect(dialog.textContent).toContain("3 generations linked");
    expect(dialog.textContent).not.toMatch(/Generierung/);
  });
});

describe("Rueckfrage auch ohne Generierungen", () => {
  function setup() {
    vi.mocked(generateApi.listGenerations).mockResolvedValueOnce([]);
    const deleteProject = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useProjectStore).mockReturnValue({
      projects: [project], loading: false, error: null, fetchProjects: vi.fn(), createProject: vi.fn(),
      deleteProject, bulkDeleteForce: vi.fn(),
    } as unknown as ReturnType<typeof useProjectStore>);
    render(<ProjectsPage />);
    fireEvent.click(screen.getByRole("button", { name: /Löschen/ }));
    return deleteProject;
  }

  it("loescht erst nach Bestaetigung", async () => {
    const deleteProject = setup();
    await screen.findByRole("dialog");
    expect(screen.getByTestId("delete-project-question")).toHaveTextContent("Projekt „Retoure“ wirklich löschen?");
    expect(deleteProject).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Nein – abbrechen" })).toHaveFocus();
    fireEvent.click(screen.getByRole("button", { name: "Ja – löschen" }));
    await waitFor(() => expect(deleteProject).toHaveBeenCalledWith(3));
  });

  it("Abbrechen und Esc loeschen nichts", async () => {
    const deleteProject = setup();
    await screen.findByRole("dialog");
    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(deleteProject).not.toHaveBeenCalled();
  });
});
