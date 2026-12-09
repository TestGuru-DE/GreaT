// Pruefung der KI-Vorschlaege absichern: Ablehnungsgrund, Pruefnachweis, Annahmequote, Rueckfrage bei "Alle annehmen"
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import i18n from "../../../i18n";
import type { AiSuggestion } from "../../../api/client";
import ReviewButtons from "../ReviewButtons";
import ReviewStats, { acceptanceRate, countUnquoted } from "../ReviewStats";
import ReviewToolbar from "../ReviewToolbar";

const base: AiSuggestion = {
  id: 1, parent_id: null, kind: "value", data: null, problem: null, position: 0, name: "Welt", value_kind: "valid",
  value_group: "ec", source_quote: "weltweit", quote_start: 3, quote_end: 11, status: "open", edited: false,
};
const sugg = (over: Partial<AiSuggestion>): AiSuggestion => ({ ...base, ...over });

beforeEach(async () => { await i18n.changeLanguage("de"); });

describe("Ablehnungsgrund", () => {
  it("erscheint nur bei abgelehnten Vorschlaegen und speichert Schnellwahl und Notiz", () => {
    const onReason = vi.fn();
    const { rerender } = render(<ReviewButtons s={base} label="Welt" onStatus={vi.fn()} onReason={onReason} />);
    expect(screen.queryByTestId("sugg-reason-1")).not.toBeInTheDocument();
    rerender(<ReviewButtons s={sugg({ status: "rejected", reviewed_by_name: "anna", reviewed_at: "2026-12-09T10:00:00" })}
      label="Welt" onStatus={vi.fn()} onReason={onReason} />);
    expect(screen.getByTestId("sugg-buttons-1").getAttribute("title")).toMatch(/^Geprüft von anna am /);
    fireEvent.click(screen.getByTestId("sugg-reason-1"));
    fireEvent.click(screen.getByTestId("reason-duplicate"));
    expect(screen.getByTestId("reason-duplicate")).toHaveAttribute("aria-pressed", "true");
    fireEvent.change(screen.getByTestId("reason-note"), { target: { value: "  steht unter EU " } });
    fireEvent.click(screen.getByTestId("reason-save"));
    expect(onReason).toHaveBeenCalledWith("duplicate", "steht unter EU");
    expect(screen.queryByTestId("sugg-reason-box-1")).not.toBeInTheDocument();
  });

  it("zeigt den gewaehlten Grund und kann ihn entfernen", () => {
    const onReason = vi.fn();
    render(<ReviewButtons s={sugg({ status: "rejected", reject_reason: "wrong" })} label="Welt" onStatus={vi.fn()} onReason={onReason} />);
    expect(screen.getByTestId("sugg-reason-1")).toHaveTextContent("falsch");
    fireEvent.click(screen.getByTestId("sugg-reason-1"));
    fireEvent.click(screen.getByText("Grund entfernen"));
    expect(onReason).toHaveBeenCalledWith("", "");
  });
});

describe("Annahmequote", () => {
  const list = [
    sugg({ id: 1, status: "accepted" }), sugg({ id: 2, status: "accepted" }), sugg({ id: 3, status: "accepted" }),
    sugg({ id: 4, status: "rejected", reject_reason: "wrong" }), sugg({ id: 5, status: "rejected" }),
    sugg({ id: 6, status: "open", quote_start: null }),
  ];
  it("berechnet Quote und ohne-Beleg-Anzahl", () => {
    expect(acceptanceRate(list)).toBe(60);
    expect(acceptanceRate([sugg({})])).toBeNull();
    expect(countUnquoted(list)).toBe(1);
    expect(countUnquoted(list, ["constraint"])).toBe(0);
  });
  it("zeigt Quote und Gruende", () => {
    render(<ReviewStats suggestions={list} />);
    expect(screen.getByTestId("run-review-stats")).toHaveTextContent("Annahmequote 60 %");
    expect(screen.getByTestId("run-reasons")).toHaveTextContent("Ablehnungsgründe: falsch 1, ohne Grund 1");
  });
  it("bleibt leer, solange nichts geprueft ist", () => {
    const { container } = render(<ReviewStats suggestions={[sugg({})]} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("Alle annehmen", () => {
  it("nimmt ohne unbelegte Vorschlaege direkt an", () => {
    const onReview = vi.fn();
    render(<ReviewToolbar onReview={onReview} unquoted={0} />);
    fireEvent.click(screen.getByTestId("review-all-accept"));
    expect(onReview).toHaveBeenCalledWith("accepted");
  });
  it("fragt bei unbelegten Vorschlaegen nach", () => {
    const onReview = vi.fn();
    render(<ReviewToolbar onReview={onReview} unquoted={2} />);
    fireEvent.click(screen.getByTestId("review-all-accept"));
    expect(onReview).not.toHaveBeenCalled();
    expect(screen.getByTestId("review-all-unquoted")).toHaveTextContent("2 Vorschläge haben keinen Beleg");
    fireEvent.click(screen.getByTestId("review-all-accept-quoted"));
    expect(onReview).toHaveBeenCalledWith("accepted", true);
    expect(screen.queryByTestId("review-all-unquoted")).not.toBeInTheDocument();
  });
});
