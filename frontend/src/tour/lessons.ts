// Einsteiger-Tour: Lektionskatalog mit Lernpunkten.
// Punkte gibt es nur, wenn die Aktion tatsaechlich ausgefuehrt wurde (siehe useTourStore.complete).
// Texte stehen in den Uebersetzungen unter tour.lessons.<id>.title / .hint.

export type LessonId =
  | "open_project" | "create_project" | "create_category" | "create_values" | "set_default"
  | "create_rule" | "generate" | "rename_testcases" | "view_coverage"
  | "export" | "classification_tree" | "project_info"
  | "decision_table" | "risk_weight" | "project_group" | "stable_regenerate"
  | "ai_requirements" | "ai_review" | "ai_transfer"
  | "quick_check" | "review_import" | "review_ai" | "review_report" | "story_split" | "split_use";

/** Wo die Lektion stattfindet: Projektliste, Generierungsuebersicht, Anforderungs-Analyse, Reviews oder in einem Projekt. */
export type LessonPlace = "projects" | "generations" | "analysis" | "reviews" | "project";

export interface Lesson {
  id: LessonId;
  chapter: "model" | "generate" | "results" | "advanced" | "ai" | "review";
  points: number;
  /** Nur mit Schreibrechten moeglich (fuer Leser ausgeblendet). */
  write: boolean;
  place: LessonPlace;
  /** CSS-Selektor des Elements, das "Zeig mir wo" hervorhebt. */
  target: string;
}

export const LESSONS: Lesson[] = [
  { id: "open_project", chapter: "model", points: 1, write: false, place: "projects", target: '[data-tour="project-open"]' },
  { id: "create_project", chapter: "model", points: 1, write: true, place: "projects", target: '[data-tour="project-create"]' },
  { id: "create_category", chapter: "model", points: 1, write: true, place: "project", target: '[data-tour="category-tree"]' },
  { id: "create_values", chapter: "model", points: 1, write: true, place: "project", target: '[data-tour="category-tree"]' },
  { id: "set_default", chapter: "model", points: 1, write: true, place: "project", target: '[data-tour="category-tree"]' },
  { id: "create_rule", chapter: "generate", points: 2, write: true, place: "project", target: '[data-tour="tab-rules"]' },
  { id: "generate", chapter: "generate", points: 2, write: true, place: "project", target: '[data-tour="tab-generate"]' },
  { id: "rename_testcases", chapter: "generate", points: 1, write: true, place: "project", target: '[data-tour="tab-generate"]' },
  { id: "view_coverage", chapter: "generate", points: 1, write: false, place: "generations", target: '[data-tour="generations-list"]' },
  { id: "export", chapter: "results", points: 2, write: false, place: "generations", target: '[data-tour="generations-list"]' },
  { id: "classification_tree", chapter: "results", points: 1, write: false, place: "project", target: '[data-tour="tab-classification"]' },
  { id: "project_info", chapter: "results", points: 2, write: true, place: "project", target: '[data-testid="view-info"]' },
  { id: "decision_table", chapter: "advanced", points: 2, write: true, place: "project", target: '[data-tour="tab-decision"]' },
  { id: "risk_weight", chapter: "advanced", points: 2, write: true, place: "project", target: '[data-tour="category-tree"]' },
  { id: "project_group", chapter: "advanced", points: 1, write: true, place: "projects", target: '[data-tour="group-create"]' },
  { id: "stable_regenerate", chapter: "advanced", points: 2, write: true, place: "project", target: '[data-tour="tab-generate"]' },
  { id: "ai_requirements", chapter: "ai", points: 2, write: true, place: "analysis", target: '[data-tour="analysis-create"]' },
  { id: "ai_review", chapter: "ai", points: 2, write: true, place: "analysis", target: '[data-tour="analysis-create"]' },
  { id: "ai_transfer", chapter: "ai", points: 2, write: true, place: "analysis", target: '[data-tour="analysis-create"]' },
  { id: "quick_check", chapter: "review", points: 1, write: false, place: "reviews", target: '[data-testid="reviews-tab-check"]' },
  { id: "review_import", chapter: "review", points: 1, write: true, place: "reviews", target: '[data-testid="reviews-tab-sessions"]' },
  { id: "review_ai", chapter: "review", points: 2, write: true, place: "reviews", target: '[data-testid="reviews-tab-sessions"]' },
  { id: "review_report", chapter: "review", points: 1, write: false, place: "reviews", target: '[data-testid="reviews-tab-sessions"]' },
  { id: "story_split", chapter: "review", points: 2, write: true, place: "reviews", target: '[data-testid="reviews-tab-split"]' },
  { id: "split_use", chapter: "review", points: 2, write: false, place: "reviews", target: '[data-testid="reviews-tab-split"]' },
];

export const CHAPTERS = ["model", "generate", "results", "advanced", "ai", "review"] as const;

/** Lektionen, die fuer diese Rolle moeglich sind (Leser koennen nichts anlegen). */
export function lessonsFor(role: string | undefined): Lesson[] {
  const canWrite = role === "admin" || role === "editor";
  return LESSONS.filter((l) => canWrite || !l.write);
}

export function pointsOf(lessons: Lesson[], completed: Iterable<string>): { done: number; total: number } {
  const set = new Set(completed);
  return {
    done: lessons.filter((l) => set.has(l.id)).reduce((s, l) => s + l.points, 0),
    total: lessons.reduce((s, l) => s + l.points, 0),
  };
}
