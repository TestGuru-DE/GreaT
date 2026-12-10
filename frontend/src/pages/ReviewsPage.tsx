// Statischer Test (Reviews): eigener Bereich. Reviews, Story-Splitting, Schnellpruefung ohne KI, Bad-Word-Liste und Checkliste.
import { useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ClipboardCheck } from "lucide-react";
import ReviewQuickCheck from "../components/review/ReviewQuickCheck";
import ReviewListEditor from "../components/review/ReviewListEditor";
import ReviewSessionList from "../components/review/ReviewSessionList";
import SplitList from "../components/review/SplitList";

type Tab = "sessions" | "split" | "check" | "badwords" | "checklist";
const TABS: Tab[] = ["sessions", "split", "check", "badwords", "checklist"];

export default function ReviewsPage() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const tab: Tab = TABS.includes(params.get("tab") as Tab) ? (params.get("tab") as Tab) : "sessions";
  const setTab = (x: Tab) => setParams(x === "sessions" ? {} : { tab: x }, { replace: true });
  const tabs: { id: Tab; label: string }[] = [
    { id: "sessions", label: t("reviews.tabs.sessions") },
    { id: "split", label: t("reviews.tabs.split") },
    { id: "check", label: t("reviews.tabs.quickCheck") },
    { id: "badwords", label: t("reviews.tabs.badwords") },
    { id: "checklist", label: t("reviews.tabs.checklist") },
  ];
  return (
    <main className="page">
      <header className="page-header">
        <h1 className="page-title text-theme-text flex items-center gap-2">
          <ClipboardCheck className="w-6 h-6" aria-hidden="true" />{t("reviews.title")}
        </h1>
      </header>
      <p className="text-sm text-theme-text-secondary mb-4">{t("reviews.intro")}</p>
      <div className="segmented mb-4" role="tablist" aria-label={t("reviews.tabs.label")}>
        {tabs.map((x) => (
          <button key={x.id} type="button" role="tab" aria-selected={tab === x.id} data-testid={`reviews-tab-${x.id}`}
            onClick={() => setTab(x.id)}>
            {x.label}
          </button>
        ))}
      </div>
      {tab === "sessions" && <ReviewSessionList />}
      {tab === "split" && <SplitList />}
      {tab === "check" && <ReviewQuickCheck />}
      {tab === "badwords" && <ReviewListEditor kind="badword" />}
      {tab === "checklist" && <ReviewListEditor kind="check" />}
    </main>
  );
}
