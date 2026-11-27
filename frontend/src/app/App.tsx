// The application shell: sidebar, navigation and the route table.
// It knows which page belongs to which URL and nothing about what pages do.

import { lazy, Suspense, useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";

import { useMeta } from "../features/catalog";
import AssistantPage from "../features/assistant/AssistantPage";
import BranchesPage from "../features/branches/BranchesPage";
import DatasetPage from "../features/dataset/DatasetPage";
import CustomersPage from "../features/customers/CustomersPage";
import FlyerPage from "../features/flyer/FlyerPage";
import ForecastPage from "../features/forecast/ForecastPage";
import ModelQualityPage from "../features/model-quality/ModelQualityPage";
import OverviewPage from "../features/overview/OverviewPage";
import SegmentsPage from "../features/segments/SegmentsPage";
import { DemoNotice, useMode } from "./DemoNotice";
import Tour from "../features/tour/Tour";
import { longDate, num } from "../shared/lib/format";
import { usePersisted } from "../shared/lib/usePersisted";
import { Icon, type IconName, Logo } from "../shared/ui/Icon";
import { ThemeToggle } from "../shared/ui/ThemeToggle";

// The business-intelligence pages are downloaded when first opened.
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

const NAV = [
  {
    title: "Learn",
    items: [
      { to: "/statistics", icon: "book" as IconName, label: "Statistics in practice" },
      { to: "/experiments", icon: "split" as IconName, label: "A/B experiments" },
    ],
  },
  {
    title: "Business",
    items: [
      { to: "/", icon: "home" as IconName, label: "Overview" },
      { to: "/performance", icon: "quarter" as IconName, label: "Quarterly performance" },
      { to: "/outlook", icon: "outlook" as IconName, label: "Business outlook" },
      { to: "/kpis", icon: "target" as IconName, label: "KPIs and targets" },
      { to: "/dashboard", icon: "board" as IconName, label: "My dashboard" },
    ],
  },
  {
    title: "Operations",
    items: [
      { to: "/branches", icon: "store" as IconName, label: "Branches" },
      { to: "/flyer", icon: "tag" as IconName, label: "Weekly flyer" },
      { to: "/planner", icon: "calendar" as IconName, label: "Flyer planner" },
      { to: "/forecast", icon: "wave" as IconName, label: "Demand forecast" },
      { to: "/segments", icon: "people" as IconName, label: "Customer segments" },
      { to: "/customers", icon: "person" as IconName, label: "Customers & offers" },
    ],
  },
  {
    title: "Analyse",
    items: [
      { to: "/lab", icon: "flask" as IconName, label: "Analytics lab" },
      { to: "/analyst", icon: "chat" as IconName, label: "AI analyst" },
      { to: "/explore", icon: "table" as IconName, label: "Data and SQL" },
    ],
  },
  {
    title: "Project",
    items: [
      { to: "/quality", icon: "check" as IconName, label: "Model quality" },
      { to: "/assistant", icon: "search" as IconName, label: "Document search" },
      { to: "/data", icon: "database" as IconName, label: "Dataset" },
    ],
  },
];

export default function App() {
  const meta = useMeta();
  const noSearch = useMode()?.document_search === false;
  const { pathname } = useLocation();
  const [seenTour, setSeenTour] = usePersisted("gi-tour-seen", false);
  const [touring, setTouring] = useState(!seenTour);   // opens by itself on the first visit
  const endTour = () => {
    setTouring(false);
    setSeenTour(true);
  };

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <Logo />
          <div>
            <strong>Albert Heijn Analytics Study</strong>
            <small>Statistics on open retail data</small>
            <span className="mockup-tag">Unofficial study mock-up</span>
          </div>
        </div>
        <nav>
          {NAV.map((group) => (
            <div key={group.title} className="nav-group">
              <span>{group.title}</span>
              {group.items.filter((item) => !(noSearch && item.to === "/assistant")).map((item) => (
                <NavLink key={item.to} to={item.to} end={item.to === "/"}>
                  <Icon name={item.icon} />
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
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
        <button className="tour-button" onClick={() => setTouring(true)}>▶ Take the tour</button>
        <ThemeToggle />
        <p className="disclaimer">Independent study project. Not affiliated with Albert Heijn.</p>
      </aside>
      <main key={pathname.split("/")[1]} className="page">
        <DemoNotice />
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
      {touring && <Tour onClose={endTour} />}
    </div>
  );
}
