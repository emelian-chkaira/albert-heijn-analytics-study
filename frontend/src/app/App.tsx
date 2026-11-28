// The application shell: sidebar, navigation and the route table.
// It knows which page belongs to which URL and nothing about what pages do.

import { lazy, Suspense, useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";

import { useMeta } from "../features/catalog";
import AssistantPage from "../features/assistant/AssistantPage";
import BranchesPage from "../features/branches/BranchesPage";
import DatasetPage from "../features/dataset/DatasetPage";
import CustomersPage from "../features/customers/CustomersPage";
import FlyerPage from "../features/flyer/FlyerPage";
import ForecastPage from "../features/forecast/ForecastPage";
import ModelQualityPage from "../features/model-quality/ModelQualityPage";
import OverviewPage from "../features/overview/OverviewPage";
import { PageGuide, section, StageBar } from "../features/journey";
import JourneyPage from "../features/journey/JourneyPage";
import SegmentsPage from "../features/segments/SegmentsPage";
import { DemoNotice, useMode } from "./DemoNotice";
import { menuOf, type Mode, modeFor } from "./modes";
import { TopBar } from "./TopBar";
import Tour from "../features/tour/Tour";
import { longDate, num } from "../shared/lib/format";
import { usePersisted } from "../shared/lib/usePersisted";
import { Icon } from "../shared/ui/Icon";

// The other pages are downloaded when first opened.
const CasesPage = lazy(() => import("../features/cases/CasesPage"));
const ConceptsPage = lazy(() => import("../features/concepts/ConceptsPage"));
const GlossaryPage = lazy(() => import("../features/glossary/GlossaryPage"));
const WorkbenchPage = lazy(() => import("../features/workbench/WorkbenchPage"));
const AnalystPage = lazy(() => import("../features/analyst/AnalystPage"));
const ExperimentsPage = lazy(() => import("../features/experiments/ExperimentsPage"));
const LearnPage = lazy(() => import("../features/learn/LearnPage"));
const DashboardPage = lazy(() => import("../features/dashboard/DashboardPage"));
const ExplorePage = lazy(() => import("../features/explore/ExplorePage"));
const KpisPage = lazy(() => import("../features/kpis/KpisPage"));
const LabPage = lazy(() => import("../features/lab/LabPage"));
const OutlookPage = lazy(() => import("../features/outlook/OutlookPage"));
const PlannerPage = lazy(() => import("../features/planner/PlannerPage"));
const PerformancePage = lazy(() => import("../features/performance/PerformancePage"));

/** The menu of the chosen tab. In Learn, only the current step is open. */
function Menu({ mode, hidden }: { mode: Mode; hidden: string[] }) {
  const { pathname } = useLocation();
  const here = menuOf(mode).find((g) => g.pages.some((p) => p.to === section(pathname)))?.id;
  const [opened, setOpened] = useState<Record<string, boolean>>({});
  return (
    <nav aria-label="Pages">
      {menuOf(mode).map((group) => {
        const number = "number" in group ? (group as { number: number }).number : null;
        const open = number === null || (opened[group.id] ?? group.id === here);
        return (
          <div key={group.id} className="nav-group">
            {number === null ? <span>{group.name}</span> : (
              <button type="button" className={group.id === here ? "nav-stage here" : "nav-stage"}
                aria-expanded={open} onClick={() => setOpened({ ...opened, [group.id]: !open })}>
                <b>{number}</b>{group.name}<i aria-hidden="true" />
              </button>
            )}
            <div className={open ? "nav-links" : "nav-links closed"}>
              {group.pages.filter((p) => !hidden.includes(p.to)).map((item) => (
                <NavLink key={item.to} to={item.to} end={item.to === "/"}>
                  <Icon name={item.icon} />
                  {item.label}
                </NavLink>
              ))}
            </div>
          </div>
        );
      })}
    </nav>
  );
}

export default function App() {
  const meta = useMeta();
  const noSearch = useMode()?.document_search === false;
  const { pathname } = useLocation();
  const [seenTour, setSeenTour] = usePersisted("gi-tour-seen", false);
  const [touring, setTouring] = useState(!seenTour);   // opens by itself on the first visit
  const [chosen, setChosen] = usePersisted<Mode>("study-mode", "analytics");
  const mode = modeFor(section(pathname), chosen);
  useEffect(() => { if (mode !== chosen) setChosen(mode); }, [mode, chosen, setChosen]);
  const endTour = () => {
    setTouring(false);
    setSeenTour(true);
  };

  return (
    <div className="shell">
      <TopBar mode={mode} onMode={setChosen} onTour={() => setTouring(true)} />
      <div className="layout">
      <aside className="sidebar">
        <Menu mode={mode} hidden={noSearch ? ["/assistant"] : []} />
        {meta.data && (
          <dl className="data-note">
            <dt>Data up to</dt>
            <dd>week of {longDate(meta.data.last_week)}</dd>
            <dt>Stores, products</dt>
            <dd>real (open data)</dd>
            <dt>Shoppers</dt>
            <dd>{num(meta.data.customers)} simulated</dd>
            <dt>Receipt lines</dt>
            <dd>{num(meta.data.transaction_lines)}</dd>
          </dl>
        )}
        <p className="disclaimer">A learning project. Not affiliated with Albert Heijn.</p>
      </aside>
      <main key={pathname.split("/")[1]} className="page">
        <DemoNotice />
        {mode === "learn" && <StageBar />}
        <PageGuide key={mode} mode={mode} />
        <Suspense fallback={<p className="state">Loading…</p>}>
        <Routes>
          <Route path="/statistics" element={<LearnPage />} />
          <Route path="/experiments" element={<ExperimentsPage />} />
          <Route path="/performance" element={<PerformancePage />} />
          <Route path="/outlook" element={<OutlookPage />} />
          <Route path="/kpis" element={<KpisPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/lab" element={<LabPage />} />
          <Route path="/analyst" element={<AnalystPage />} />
          <Route path="/explore" element={<ExplorePage />} />
          <Route path="/" element={<OverviewPage />} />
          <Route path="/learn" element={<JourneyPage onTour={() => setTouring(true)} />} />
          <Route path="/workbench" element={<WorkbenchPage />} />
          <Route path="/business" element={<Navigate to="/" replace />} />
          <Route path="/concepts" element={<ConceptsPage />} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/cases/:id" element={<CasesPage />} />
          <Route path="/glossary" element={<GlossaryPage />} />
          <Route path="/branches" element={<BranchesPage />} />
          <Route path="/branches/:id" element={<BranchesPage />} />
          <Route path="/flyer" element={<FlyerPage />} />
          <Route path="/planner" element={<PlannerPage />} />
          <Route path="/forecast" element={<ForecastPage />} />
          <Route path="/segments" element={<SegmentsPage />} />
          <Route path="/customers" element={<CustomersPage />} />
          <Route path="/customers/:id" element={<CustomersPage />} />
          <Route path="/quality" element={<ModelQualityPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/data" element={<DatasetPage />} />
          <Route path="/data/:table" element={<DatasetPage />} />
        </Routes>
        </Suspense>
      </main>
      </div>
      {touring && <Tour onClose={endTour} />}
    </div>
  );
}
