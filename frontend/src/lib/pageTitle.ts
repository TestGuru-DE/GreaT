// Seitentitel je Route (WCAG 2.4.2): der Browser-Tab und Screenreader nennen die aktuelle Seite.
const ROUTES: Array<[RegExp, string]> = [
  [/^\/login$/, "pageTitle.login"],
  [/^\/account\/password$/, "pageTitle.changePassword"],
  [/^\/projects\/\d+/, "pageTitle.project"],
  [/^\/projects$/, "pageTitle.projects"],
  [/^\/dataclasses$/, "pageTitle.dataclasses"],
  [/^\/generations$/, "pageTitle.generations"],
  [/^\/analysis(\/|$)/, "pageTitle.analysis"],
  [/^\/reviews(\/|$)/, "pageTitle.reviews"],
  [/^\/settings$/, "pageTitle.settings"],
  [/^\/help$/, "pageTitle.help"],
];

/** i18n-Schluessel des Seitentitels fuer einen Pfad (Startseite als Rueckfall). */
export function pageTitleKey(pathname: string): string {
  return ROUTES.find(([re]) => re.test(pathname))?.[1] ?? "pageTitle.home";
}
