// REQ-1207 + REQ-3053: Zustand Store fuer Kategorien und Werte mit Undo/Redo
// REQ-5002: Kategorie-Typ (Standard/Ursache/Wirkung)
// BUG C-18 (REQ-6006/REQ-3053): Undo/Redo wirken auf dem Server. Jede Aenderung legt einen
// Befehl mit Gegenoperation an; Undo/Redo rufen die API auf und laden den Stand neu.
// Wiederhergestellte Kategorien/Werte bekommen neue IDs; Befehle verweisen deshalb ueber
// "Refs" auf Elemente, deren ID beim Wiederherstellen nachgefuehrt wird.
import { create } from "zustand";
// 2.4: Die Historie liegt jetzt projektweit in projectHistoryStore (eine fuer alle Bereiche);
// dieser Store legt nur seine Befehle dort ab und laedt nach Undo/Redo neu.
import { categoriesApi, valuesApi, renameApi, reorderApi, categoryPropertiesApi } from "../api/client";
import type { ValueBulkItem } from "../api/client";
import type { Category, Value, CategoryType } from "../types";
import { useTourStore } from "./tourStore";
import { useProjectHistory, type HistoryCommand } from "./projectHistoryStore";
import {
  catRefs, valRefs, refFor, moveRef, clearRefs, rulesTouching, restoreRules, dependentsTouching, restoreDependents, type Ref,
} from "./modelRefs";

type ValuePropsUpdate = { risk_weight?: number; vtype?: string; allowed?: boolean };

interface CategoryStore {
  categories: Category[];
  values: Record<number, Value[]>;
  loading: boolean;
  error: string | null;
  // REQ-3053: Undo/Redo (serverseitig, projektweite Historie; hier gespiegelt)
  canUndo: boolean;
  canRedo: boolean;
  busy: boolean;
  undo: () => Promise<void>;
  redo: () => Promise<void>;
  resetHistory: () => void;
  // Laden
  fetchCategories: (projectId: number) => Promise<void>;
  /** Laedt die Werte einer Kategorie neu und liefert sie */
  fetchValues: (categoryId: number) => Promise<Value[]>;
  fetchAllValues: () => Promise<void>;  // BUG C-15
  // Aenderungen (jeweils mit Undo)
  createCategory: (projectId: number, name: string, categoryType?: CategoryType, isResult?: boolean) => Promise<Category>;
  deleteCategory: (categoryId: number, force?: boolean) => Promise<void>;
  renameCategory: (categoryId: number, name: string) => Promise<void>;
  reorderCategories: (projectId: number, order: number[]) => Promise<void>;
  createValue: (categoryId: number, value: string, riskWeight?: number) => Promise<Value>;
  deleteValue: (categoryId: number, valueId: number, force?: boolean) => Promise<void>;
  renameValue: (categoryId: number, valueId: number, name: string) => Promise<void>;
  reorderValues: (categoryId: number, order: number[]) => Promise<void>;
  // Massenbearbeitung (jeweils ein Undo-Schritt)
  pasteValues: (categoryId: number, values: string[]) => Promise<{ created: Value[]; skipped: string[] }>;
  updateValuesBulk: (items: ValueBulkItem[]) => Promise<void>;
  deleteValuesBulk: (valueIds: number[], force?: boolean) => Promise<void>;
  // Eigenschaften (jeweils mit Undo)
  updateValueProperties: (categoryId: number, valueId: number, props: ValuePropsUpdate) => Promise<void>;
  toggleDefault: (categoryId: number, valueId: number) => Promise<boolean>;
  setCategoryWeight: (categoryId: number, weight: number) => Promise<void>;
  setCategoryType: (categoryId: number, type: "standard" | "cause" | "effect") => Promise<void>;
  /** Von aussen angelegte Werte (z. B. Grenzwertanalyse) als ein Undo-Schritt eintragen */
  recordCreatedValues: (categoryId: number, created: Value[]) => void;
}

let currentProjectId: number | null = null;
// Nur die zuletzt gestartete Kategorienabfrage darf den Zustand setzen
let fetchSeq = 0;

export const useCategoryStore = create<CategoryStore>((set, get) => {
  /** Kategorien und alle bereits geladenen Werte neu vom Server holen (ohne History-Reset). */
  const reload = async () => {
    if (currentProjectId === null) return;
    const categories = await categoriesApi.list(currentProjectId);
    const loaded = Object.keys(get().values).map(Number);
    const ids = new Set(categories.map((c) => c.id));
    const entries = await Promise.all(
      categories
        .filter((c) => loaded.includes(c.id))
        .map(async (c) => [c.id, await valuesApi.list(c.id)] as const),
    );
    set((s) => ({
      categories,
      values: Object.fromEntries([
        ...Object.entries(s.values).filter(([k]) => ids.has(Number(k)) && !loaded.includes(Number(k))),
        ...entries,
      ]),
    }));
  };

  const push = (cmd: HistoryCommand) => { useProjectHistory.getState().push(cmd); };

  // Projektweite Historie spiegeln und nach jedem Undo/Redo neu laden
  useProjectHistory.subscribe((h, prev) => {
    if (h.canUndo !== prev.canUndo || h.canRedo !== prev.canRedo || h.busy !== prev.busy) {
      set({ canUndo: h.canUndo, canRedo: h.canRedo, busy: h.busy });
    }
    if (h.revision !== prev.revision) void reload();
  });

  /** Werte einer Kategorie inkl. Eigenschaften wiederherstellen; aktualisiert die Refs. */
  const restoreValues = async (categoryId: number, saved: { ref: Ref; value: Value }[]) => {
    for (const { ref, value } of saved) {
      const created = await valuesApi.create(categoryId, { value: value.value, risk_weight: value.risk_weight });
      moveRef(valRefs, ref, created.id);
      if (value.allowed === false || (value.vtype && value.vtype !== created.vtype)) {
        await categoriesApi.updateProperties(created.id, { allowed: value.allowed, vtype: value.vtype });
      }
      if (value.is_default && !created.is_default) await categoriesApi.setDefault(created.id);
      if (!value.is_default && created.is_default) await categoriesApi.unsetDefault(created.id);
    }
  };

  return {
    categories: [],
    values: {},
    loading: false,
    error: null,
    canUndo: false,
    canRedo: false,
    busy: false,

    undo: () => useProjectHistory.getState().undo(),
    redo: () => useProjectHistory.getState().redo(),

    resetHistory: () => useProjectHistory.getState().reset(),

    fetchCategories: async (projectId) => {
      if (currentProjectId !== projectId) {
        set({ values: {} });
        clearRefs();
      }
      currentProjectId = projectId;
      // Neue Historie nur beim Projektwechsel (erneutes Laden behaelt sie)
      useProjectHistory.getState().setProject(projectId);
      const seq = ++fetchSeq;
      set({ loading: true, error: null });
      try {
        const categories = await categoriesApi.list(projectId);
        if (seq === fetchSeq) set({ categories, loading: false });
      } catch (e) {
        if (seq === fetchSeq) set({ error: String(e), loading: false });
      }
    },

    fetchValues: async (categoryId) => {
      const vals = await valuesApi.list(categoryId);
      set((s) => ({ values: { ...s.values, [categoryId]: vals } }));
      return vals;
    },

    // BUG C-15: alle Klassen laden (der Baum zeigt alle Kategorien gleichzeitig)
    fetchAllValues: async () => {
      const missing = get().categories.filter((c) => !(c.id in get().values));
      const entries = await Promise.all(missing.map(async (c) => [c.id, await valuesApi.list(c.id)] as const));
      set((s) => ({ values: { ...s.values, ...Object.fromEntries(entries) } }));
    },

    createCategory: async (projectId, name, categoryType = "standard", isResult = false) => {
      const cat = await categoriesApi.create(projectId, { name, category_type: categoryType, is_result: isResult });
      set((s) => ({ categories: [...s.categories, cat], values: { ...s.values, [cat.id]: [] } }));
      useTourStore.getState().complete("create_category");
      const ref = refFor(catRefs, cat.id);
      push({
        label: "createCategory",
        undo: async () => { await categoriesApi.delete(ref.id, true); },
        redo: async () => {
          const again = await categoriesApi.create(projectId, { name, category_type: categoryType, is_result: isResult });
          moveRef(catRefs, ref, again.id);
        },
      });
      return cat;
    },

    deleteCategory: async (categoryId, force = false) => {
      const cat = get().categories.find((c) => c.id === categoryId);
      const vals = get().values[categoryId] ?? (await valuesApi.list(categoryId));
      const order = get().categories.map((c) => refFor(catRefs, c.id));
      const rules = currentProjectId === null ? [] : await rulesTouching(currentProjectId, (cid) => cid === categoryId);
      const deps = currentProjectId === null ? null
        : await dependentsTouching(currentProjectId, [categoryId], vals.map((v) => v.id));
      await (force ? categoriesApi.delete(categoryId, true) : categoriesApi.delete(categoryId));
      set((s) => ({
        categories: s.categories.filter((c) => c.id !== categoryId),
        values: Object.fromEntries(Object.entries(s.values).filter(([k]) => Number(k) !== categoryId)),
      }));
      if (!cat || currentProjectId === null) return;
      const projectId = currentProjectId;
      const ref = refFor(catRefs, categoryId);
      const saved = vals.map((v) => ({ ref: refFor(valRefs, v.id), value: v }));
      push({
        label: "deleteCategory",
        undo: async () => {
          const again = await categoriesApi.create(projectId, {
            name: cat.name,
            category_type: cat.category_type as CategoryType | undefined,
            is_result: cat.is_result,
          });
          moveRef(catRefs, ref, again.id);
          if ((cat.risk_weight ?? 1) !== 1) await categoryPropertiesApi.updateRiskWeight(again.id, cat.risk_weight ?? 1);
          await restoreValues(again.id, saved);
          await reorderApi.categories(projectId, order.map((r) => r.id));
          await restoreRules(projectId, rules);
          if (deps) await restoreDependents(projectId, deps);
        },
        redo: async () => { await categoriesApi.delete(ref.id, true); },
      });
    },

    renameCategory: async (categoryId, name) => {
      const current = get().categories.find((c) => c.id === categoryId);
      const old = current?.name;
      const updated = await renameApi.category(categoryId, name, current?.version);
      const apply = (u: Category | undefined) => {
        if (!u) return;
        set((s) => ({ categories: s.categories.map((c) => (c.id === u.id ? { ...c, ...u } : c)) }));
      };
      apply(updated);
      if (old === undefined || old === name) return;
      const ref = refFor(catRefs, categoryId);
      push({
        label: "renameCategory",
        undo: async () => { apply(await renameApi.category(ref.id, old)); },
        redo: async () => { apply(await renameApi.category(ref.id, name)); },
      });
    },

    reorderCategories: async (projectId, order) => {
      const before = get().categories.map((c) => refFor(catRefs, c.id));
      const after = order.map((id) => refFor(catRefs, id));
      await reorderApi.categories(projectId, order);
      const byId = new Map(get().categories.map((c) => [c.id, c]));
      set({ categories: order.map((id) => byId.get(id)).filter((c): c is Category => !!c) });
      push({
        label: "reorderCategories",
        undo: async () => { await reorderApi.categories(projectId, before.map((r) => r.id)); },
        redo: async () => { await reorderApi.categories(projectId, after.map((r) => r.id)); },
      });
    },

    createValue: async (categoryId, value, riskWeight = 1) => {
      const val = await valuesApi.create(categoryId, { value, risk_weight: riskWeight });
      set((s) => ({ values: { ...s.values, [categoryId]: [...(s.values[categoryId] ?? []), val] } }));
      useTourStore.getState().complete("create_values");
      const catRef = refFor(catRefs, categoryId);
      const ref = refFor(valRefs, val.id);
      push({
        label: "createValue",
        undo: async () => { await valuesApi.delete(ref.id, true); },
        redo: async () => {
          const again = await valuesApi.create(catRef.id, { value, risk_weight: riskWeight });
          moveRef(valRefs, ref, again.id);
        },
      });
      return val;
    },

    deleteValue: async (categoryId, valueId, force = false) => {
      const list = get().values[categoryId] ?? [];
      const val = list.find((v) => v.id === valueId);
      const order = list.map((v) => refFor(valRefs, v.id));
      const rules = val && currentProjectId !== null
        ? await rulesTouching(currentProjectId, (cid, value) => cid === categoryId && value === val.value) : [];
      const deps = val && currentProjectId !== null ? await dependentsTouching(currentProjectId, [], [valueId]) : null;
      await (force ? valuesApi.delete(valueId, true) : valuesApi.delete(valueId));
      set((s) => ({
        values: { ...s.values, [categoryId]: (s.values[categoryId] ?? []).filter((v) => v.id !== valueId) },
      }));
      if (!val) return;
      const catRef = refFor(catRefs, categoryId);
      const ref = refFor(valRefs, valueId);
      push({
        label: "deleteValue",
        undo: async () => {
          await restoreValues(catRef.id, [{ ref, value: val }]);
          await valuesApi.reorder(catRef.id, order.map((r) => r.id));
          if (currentProjectId !== null) await restoreRules(currentProjectId, rules);
          if (deps && currentProjectId !== null) await restoreDependents(currentProjectId, deps);
        },
        redo: async () => { await valuesApi.delete(ref.id, true); },
      });
    },

    renameValue: async (categoryId, valueId, name) => {
      const old = (get().values[categoryId] ?? []).find((v) => v.id === valueId)?.value;
      const updated = await renameApi.value(valueId, name);
      set((s) => ({
        values: {
          ...s.values,
          [categoryId]: (s.values[categoryId] ?? []).map((v) => (v.id === valueId ? { ...v, ...updated } : v)),
        },
      }));
      if (old === undefined || old === name) return;
      const ref = refFor(valRefs, valueId);
      push({
        label: "renameValue",
        undo: async () => { await renameApi.value(ref.id, old); },
        redo: async () => { await renameApi.value(ref.id, name); },
      });
    },

    reorderValues: async (categoryId, order) => {
      const before = (get().values[categoryId] ?? []).map((v) => refFor(valRefs, v.id));
      const after = order.map((id) => refFor(valRefs, id));
      const catRef = refFor(catRefs, categoryId);
      await valuesApi.reorder(categoryId, order);
      const byId = new Map((get().values[categoryId] ?? []).map((v) => [v.id, v]));
      set((s) => ({
        values: { ...s.values, [categoryId]: order.map((id) => byId.get(id)).filter((v): v is Value => !!v) },
      }));
      push({
        label: "reorderValues",
        undo: async () => { await valuesApi.reorder(catRef.id, before.map((r) => r.id)); },
        redo: async () => { await valuesApi.reorder(catRef.id, after.map((r) => r.id)); },
      });
    },

    pasteValues: async (categoryId, list) => {
      const res = await valuesApi.createBulk(categoryId, list);
      set((s) => ({ values: { ...s.values, [categoryId]: [...(s.values[categoryId] ?? []), ...res.created] } }));
      if (res.created.length === 0) return res;
      useTourStore.getState().complete("create_values");
      const catRef = refFor(catRefs, categoryId);
      const refs = res.created.map((v) => refFor(valRefs, v.id));
      const names = res.created.map((v) => v.value);
      push({
        label: "pasteValues",
        undo: async () => { await valuesApi.deleteBulk(currentProjectId!, refs.map((r) => r.id), true); },
        redo: async () => {
          const again = await valuesApi.createBulk(catRef.id, names);
          again.created.forEach((v, i) => { if (refs[i]) moveRef(valRefs, refs[i], v.id); });
        },
      });
      return res;
    },

    updateValuesBulk: async (items) => {
      if (currentProjectId === null || items.length === 0) return;
      const all = Object.values(get().values).flat();
      const before = items.map((it) => {
        const v = all.find((x) => x.id === it.id);
        return { ref: refFor(valRefs, it.id), risk_weight: v?.risk_weight, allowed: v?.allowed };
      });
      const after = items.map((it) => ({ ...it, ref: refFor(valRefs, it.id) }));
      const updated = await valuesApi.updateBulk(currentProjectId, items);
      const byId = new Map(updated.map((v) => [v.id, v]));
      set((s) => ({
        values: Object.fromEntries(Object.entries(s.values).map(([k, list]) =>
          [k, list.map((v) => (byId.has(v.id) ? { ...v, ...byId.get(v.id) } : v))])),
      }));
      if (items.some((it) => (it.risk_weight ?? 1) > 1)) useTourStore.getState().complete("risk_weight");
      const pid = currentProjectId;
      push({
        label: "updateValuesBulk",
        undo: async () => {
          await valuesApi.updateBulk(pid, before.map((b) => ({ id: b.ref.id, risk_weight: b.risk_weight, allowed: b.allowed })));
        },
        redo: async () => {
          await valuesApi.updateBulk(pid, after.map(({ ref, ...rest }) => ({ ...rest, id: ref.id })));
        },
      });
    },

    deleteValuesBulk: async (valueIds, force = false) => {
      if (currentProjectId === null || valueIds.length === 0) return;
      const ids = new Set(valueIds);
      // je Kategorie: geloeschte Werte und die Reihenfolge davor (fuer Undo)
      const saved = Object.entries(get().values)
        .map(([k, list]) => ({
          catRef: refFor(catRefs, Number(k)),
          order: list.map((v) => refFor(valRefs, v.id)),
          removed: list.filter((v) => ids.has(v.id)).map((v) => ({ ref: refFor(valRefs, v.id), value: v })),
        }))
        .filter((e) => e.removed.length > 0);
      const removedKeys = new Set(saved.flatMap((e) => e.removed.map((r) => `${e.catRef.id}\u0000${r.value.value}`)));
      const rules = await rulesTouching(currentProjectId, (cid, value) => removedKeys.has(`${cid}\u0000${value}`));
      const deps = await dependentsTouching(currentProjectId, [], valueIds);
      await valuesApi.deleteBulk(currentProjectId, valueIds, force);
      set((s) => ({
        values: Object.fromEntries(Object.entries(s.values).map(([k, list]) => [k, list.filter((v) => !ids.has(v.id))])),
      }));
      const pid = currentProjectId;
      const refs = saved.flatMap((e) => e.removed.map((r) => r.ref));
      push({
        label: "deleteValuesBulk",
        undo: async () => {
          for (const e of saved) {
            await restoreValues(e.catRef.id, e.removed);
            await valuesApi.reorder(e.catRef.id, e.order.map((r) => r.id));
          }
          await restoreRules(pid, rules);
          await restoreDependents(pid, deps);
        },
        redo: async () => { await valuesApi.deleteBulk(pid, refs.map((r) => r.id), true); },
      });
    },

    updateValueProperties: async (categoryId, valueId, props) => {
      const old = (get().values[categoryId] ?? []).find((v) => v.id === valueId);
      const updated = await categoriesApi.updateProperties(valueId, props);
      set((s) => ({
        values: {
          ...s.values,
          [categoryId]: (s.values[categoryId] ?? []).map((v) => (v.id === valueId ? { ...v, ...updated } : v)),
        },
      }));
      if (!old) return;
      const before: ValuePropsUpdate = {};
      if (props.risk_weight !== undefined) before.risk_weight = old.risk_weight;
      if (props.vtype !== undefined) before.vtype = old.vtype;
      if (props.allowed !== undefined) before.allowed = old.allowed;
      const ref = refFor(valRefs, valueId);
      push({
        label: "valueProperties",
        undo: async () => { await categoriesApi.updateProperties(ref.id, before); },
        redo: async () => { await categoriesApi.updateProperties(ref.id, props); },
      });
    },

    toggleDefault: async (categoryId, valueId) => {
      const list = get().values[categoryId] ?? [];
      const wasDefault = list.find((v) => v.id === valueId)?.is_default === true;
      const previous = list.find((v) => v.is_default && v.id !== valueId);
      const ref = refFor(valRefs, valueId);
      const prevRef = previous ? refFor(valRefs, previous.id) : null;
      const apply = async (on: boolean) => {
        if (on) await categoriesApi.setDefault(ref.id);
        else await categoriesApi.unsetDefault(ref.id);
      };
      await apply(!wasDefault);
      await get().fetchValues(categoryId);
      push({
        label: wasDefault ? "unsetDefault" : "setDefault",
        undo: async () => {
          if (wasDefault) await apply(true);
          else if (prevRef) await categoriesApi.setDefault(prevRef.id);
          else await apply(false);
        },
        redo: async () => { await apply(!wasDefault); },
      });
      return !wasDefault;
    },

    setCategoryWeight: async (categoryId, weight) => {
      const old = get().categories.find((c) => c.id === categoryId)?.risk_weight ?? 1;
      const updated = await categoryPropertiesApi.updateRiskWeight(categoryId, weight);
      set((s) => ({ categories: s.categories.map((c) => (c.id === categoryId ? { ...c, ...updated } : c)) }));
      if (old === weight) return;
      const ref = refFor(catRefs, categoryId);
      push({
        label: "categoryWeight",
        undo: async () => { await categoryPropertiesApi.updateRiskWeight(ref.id, old); },
        redo: async () => { await categoryPropertiesApi.updateRiskWeight(ref.id, weight); },
      });
    },

    setCategoryType: async (categoryId, type) => {
      const old = (get().categories.find((c) => c.id === categoryId)?.category_type ?? "standard") as
        "standard" | "cause" | "effect";
      await categoryPropertiesApi.updateCategoryType(categoryId, type);
      if (currentProjectId !== null) {
        const categories = await categoriesApi.list(currentProjectId);
        set({ categories });
      }
      if (old === type) return;
      const ref = refFor(catRefs, categoryId);
      push({
        label: "categoryType",
        undo: async () => { await categoryPropertiesApi.updateCategoryType(ref.id, old); },
        redo: async () => { await categoryPropertiesApi.updateCategoryType(ref.id, type); },
      });
    },

    recordCreatedValues: (categoryId, created) => {
      if (created.length === 0 || currentProjectId === null) return;
      const pid = currentProjectId;
      const catRef = refFor(catRefs, categoryId);
      const saved = created.map((v) => ({ ref: refFor(valRefs, v.id), value: v }));
      push({
        label: "addValues",
        undo: async () => { await valuesApi.deleteBulk(pid, saved.map((x) => x.ref.id), true); },
        redo: async () => { await restoreValues(catRef.id, saved); },
      });
    },
  };
});
