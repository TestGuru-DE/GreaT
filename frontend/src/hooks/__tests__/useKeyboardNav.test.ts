// REQ-3054: Tests für useKeyboardNav Hook
// Der Hook reagiert nur auf Tasten an Navigationselementen im Container (kein globaler Listener).
import { renderHook, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";
import { useKeyboardNav, type NavigableItem } from "../useKeyboardNav";

let container: HTMLUListElement;
let nodes: HTMLButtonElement[];

beforeEach(() => {
  container = document.createElement("ul");
  nodes = [0, 1, 2].map((i) => {
    const b = document.createElement("button");
    b.setAttribute("data-nav-item", "item");
    b.textContent = `Element ${i}`;
    container.appendChild(b);
    return b;
  });
  document.body.appendChild(container);
});
afterEach(() => container.remove());

function press(handler: (e: ReactKeyboardEvent<HTMLElement>) => void, target: HTMLElement, key: string, init: Partial<KeyboardEvent> = {}) {
  const preventDefault = vi.fn();
  act(() => {
    handler({ key, target, currentTarget: container, preventDefault, altKey: false, shiftKey: false, ...init } as unknown as ReactKeyboardEvent<HTMLElement>);
  });
  return preventDefault;
}

describe("useKeyboardNav", () => {
  const mockItems = (): NavigableItem[] => [
    { id: 1, onDelete: vi.fn(), onRename: vi.fn(), onMoveDown: vi.fn() },
    { id: 2, onDelete: vi.fn(), onRename: vi.fn(), onMoveUp: vi.fn(), onMoveDown: vi.fn() },
    { id: 3, onDelete: vi.fn(), onRename: vi.fn(), onMoveUp: vi.fn() },
  ];

  it("initializes with focusedIndex -1", () => {
    const { result } = renderHook(() => useKeyboardNav(mockItems()));
    expect(result.current.focusedIndex).toBe(-1);
  });

  it("ArrowDown/ArrowUp verschieben den Fokus zwischen den Elementen", () => {
    const { result } = renderHook(() => useKeyboardNav(mockItems()));
    press(result.current.onKeyDown, nodes[0], "ArrowDown");
    expect(document.activeElement).toBe(nodes[1]);
    expect(result.current.focusedIndex).toBe(1);
    press(result.current.onKeyDown, nodes[1], "ArrowUp");
    expect(document.activeElement).toBe(nodes[0]);
  });

  it("bleibt an den Enden stehen; Pos1/Ende springen", () => {
    const { result } = renderHook(() => useKeyboardNav(mockItems()));
    press(result.current.onKeyDown, nodes[0], "ArrowUp");
    expect(document.activeElement).toBe(nodes[0]);
    press(result.current.onKeyDown, nodes[0], "End");
    expect(document.activeElement).toBe(nodes[2]);
    press(result.current.onKeyDown, nodes[2], "ArrowDown");
    expect(document.activeElement).toBe(nodes[2]);
    press(result.current.onKeyDown, nodes[2], "Home");
    expect(document.activeElement).toBe(nodes[0]);
  });

  it("Entf, F2 und Alt+Pfeil rufen die Aktionen des Elements auf", () => {
    const items = mockItems();
    const { result } = renderHook(() => useKeyboardNav(items));
    press(result.current.onKeyDown, nodes[1], "Delete");
    expect(items[1].onDelete).toHaveBeenCalled();
    press(result.current.onKeyDown, nodes[1], "F2");
    expect(items[1].onRename).toHaveBeenCalled();
    press(result.current.onKeyDown, nodes[1], "ArrowUp", { altKey: true });
    expect(items[1].onMoveUp).toHaveBeenCalled();
    expect(document.activeElement).not.toBe(nodes[0]);
  });

  it("Enter wird nicht abgefangen (Standardverhalten des Knopfs)", () => {
    const { result } = renderHook(() => useKeyboardNav(mockItems()));
    const prevent = press(result.current.onKeyDown, nodes[0], "Enter");
    expect(prevent).not.toHaveBeenCalled();
  });

  it("ignoriert Tasten von anderen Elementen und Eingabefeldern", () => {
    const items = mockItems();
    const { result } = renderHook(() => useKeyboardNav(items));
    const input = document.createElement("input");
    input.setAttribute("data-nav-item", "item");
    container.appendChild(input);
    const other = document.createElement("button");
    container.appendChild(other);
    expect(press(result.current.onKeyDown, input, "Delete")).not.toHaveBeenCalled();
    expect(press(result.current.onKeyDown, other, "ArrowDown")).not.toHaveBeenCalled();
    expect(items[0].onDelete).not.toHaveBeenCalled();
  });

  it("ignoriert Auswahllisten und bearbeitbare Bereiche; Escape bleibt beim Element", () => {
    const items = mockItems();
    const { result } = renderHook(() => useKeyboardNav(items));
    const select = document.createElement("select");
    select.setAttribute("data-nav-item", "item");
    const editable = document.createElement("div");
    editable.setAttribute("data-nav-item", "item");
    editable.contentEditable = "true";
    Object.defineProperty(editable, "isContentEditable", { value: true });
    container.append(select, editable);
    expect(press(result.current.onKeyDown, select, "ArrowDown")).not.toHaveBeenCalled();
    expect(press(result.current.onKeyDown, editable, "Delete")).not.toHaveBeenCalled();
    expect(press(result.current.onKeyDown, nodes[0], "Escape")).not.toHaveBeenCalled();
    expect(items[0].onDelete).not.toHaveBeenCalled();
  });

  it("does nothing when disabled", () => {
    const items = mockItems();
    const { result } = renderHook(() => useKeyboardNav(items, false));
    expect(press(result.current.onKeyDown, nodes[0], "Delete")).not.toHaveBeenCalled();
    expect(items[0].onDelete).not.toHaveBeenCalled();
  });

  it("haengt keinen globalen Listener an window", () => {
    const spy = vi.spyOn(window, "addEventListener");
    renderHook(() => useKeyboardNav(mockItems()));
    expect(spy).not.toHaveBeenCalledWith("keydown", expect.anything());
    spy.mockRestore();
  });
});
