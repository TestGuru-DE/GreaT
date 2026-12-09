// REQ-4024: Zuletzt geändert – Symbol mit Tooltip und Screenreader-Text
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import type { TFunction } from "i18next";
import AuditTooltip, { auditText } from "../AuditTooltip";

const t = ((key: string, opts?: Record<string, unknown>) => `${key} ${JSON.stringify(opts ?? {})}`) as unknown as TFunction;

describe("AuditTooltip – REQ-4024", () => {
  it("zeigt nichts ohne Änderungsdaten", () => {
    const { container } = render(<AuditTooltip />);
    expect(container.firstChild).toBeNull();
    const { container: c2 } = render(<AuditTooltip lastModifiedBy={null} lastModifiedAt={null} />);
    expect(c2.firstChild).toBeNull();
  });

  it("zeigt ein Symbol mit Name und Zeitpunkt als Tooltip und Label", () => {
    render(<AuditTooltip lastModifiedBy="anna" lastModifiedAt="2026-12-09T10:30:00Z" />);
    const el = screen.getByTestId("audit-info");
    expect(el).toHaveAttribute("role", "img");
    expect(el.getAttribute("title")).toContain("audit.byAt");
    expect(el.getAttribute("aria-label")).toBe(el.getAttribute("title"));
  });

  it("wählt den Text je nach vorhandenen Angaben", () => {
    expect(auditText(t, "anna", "09.12.2026")).toContain("audit.byAt");
    expect(auditText(t, "anna", "09.12.2026")).toContain("anna");
    expect(auditText(t, "anna", null)).toContain("audit.by ");
    expect(auditText(t, null, "09.12.2026")).toContain("audit.at");
  });
});
