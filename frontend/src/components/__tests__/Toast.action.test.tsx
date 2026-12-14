// Hinweis mit Aktion (z. B. "Rückgängig" nach dem Löschen)
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { ToastContainer, useToastStore } from "../Toast";

describe("Toast mit Aktion", () => {
  it("zeigt die Aktion, führt sie aus und schließt den Hinweis", () => {
    const run = vi.fn();
    render(<ToastContainer />);
    act(() => { useToastStore.getState().add("Wert gelöscht", "success", 6000, { label: "Rückgängig", run }); });
    fireEvent.click(screen.getByRole("button", { name: "Rückgängig" }));
    expect(run).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("Wert gelöscht")).not.toBeInTheDocument();
  });
});
