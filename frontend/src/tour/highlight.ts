// Einsteiger-Tour: Rundgang und "Zeig mir wo" mit driver.js (MIT-Lizenz).
import { driver, type DriveStep } from "driver.js";
import "driver.js/dist/driver.css";
import i18n from "i18next";

/** Wartet, bis ein Element im DOM steht (z. B. nach einem Seitenwechsel). */
export function waitForElement(selector: string, timeoutMs = 3000): Promise<Element | null> {
  return new Promise((resolve) => {
    const started = Date.now();
    const check = () => {
      const el = document.querySelector(selector);
      if (el) return resolve(el);
      if (Date.now() - started > timeoutMs) return resolve(null);
      window.setTimeout(check, 100);
    };
    check();
  });
}

function baseConfig() {
  return {
    animate: !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches,
    allowClose: true,
    overlayOpacity: 0.55,
    stagePadding: 6,
    popoverClass: "great-tour-popover",
    nextBtnText: i18n.t("tour.next"),
    prevBtnText: i18n.t("tour.back"),
    doneBtnText: i18n.t("tour.done"),
    progressText: i18n.t("tour.stepOf"),
  };
}

/** Hebt ein Element hervor und erklaert die Aufgabe. */
export async function highlight(selector: string, title: string, description: string): Promise<boolean> {
  const el = await waitForElement(selector);
  if (!el) return false;
  el.scrollIntoView({ block: "center", behavior: "auto" });
  const d = driver(baseConfig());
  d.highlight({ element: el, popover: { title, description, showButtons: ["close"] } });
  return true;
}

/** Kurzer Rundgang durch die Seitenleiste; danach oeffnet sich der Lernpfad. */
export function startOverview(onDone: () => void): void {
  const steps: DriveStep[] = [
    { element: '[data-tour="nav-projects"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.projects.title"), description: i18n.t("tour.overview.projects.text") } },
    { element: '[data-tour="nav-generations"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.generations.title"), description: i18n.t("tour.overview.generations.text") } },
    { element: '[data-tour="nav-analysis"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.analysis.title"), description: i18n.t("tour.overview.analysis.text") } },
    { element: '[data-tour="nav-reviews"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.reviews.title"), description: i18n.t("tour.overview.reviews.text") } },
    { element: '[data-tour="nav-tour"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.tour.title"), description: i18n.t("tour.overview.tour.text") } },
    { element: '[data-tour="nav-help"]', popover: { side: "right" as const, align: "start" as const, title: i18n.t("tour.overview.help.title"), description: i18n.t("tour.overview.help.text") } },
  ].filter((s) => document.querySelector(s.element as string));
  if (steps.length === 0) {
    onDone();
    return;
  }
  const d = driver({ ...baseConfig(), showProgress: true, steps, onDestroyed: onDone });
  d.drive();
}
