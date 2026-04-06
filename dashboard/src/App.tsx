import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "./api/client";
import Overview from "./pages/Overview";
import Treasury from "./pages/Treasury";
import TradeDetail from "./pages/TradeDetail";
import Analytics from "./pages/Analytics";
import "./App.css";

const NAV_ITEMS = [
  { to: "/", label: "Overview" },
  { to: "/treasury", label: "Treasury" },
  { to: "/analytics", label: "Analytics" },
] as const;

function NavBar() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.getHealth, refetchInterval: 5000 });

  return (
    <header className="flex items-center justify-between border-b border-[#2a2a3e] pb-4 mb-6">
      <div className="flex items-center gap-6">
        <h1 className="text-lg font-bold text-white tracking-tight">Trade Tribunal</h1>
        <nav className="flex gap-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-blue-600/20 text-blue-400"
                    : "text-zinc-400 hover:text-zinc-200 hover:bg-[#1a1a2e]"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>
      {health.data && (
        <div className="flex items-center gap-3 text-xs">
          <div className="flex items-center gap-1.5">
            <div className={`w-2 h-2 rounded-full ${health.data.status === "ok" ? "bg-green-500" : "bg-red-500"}`} />
            <span className="text-zinc-400">System</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className={`w-2 h-2 rounded-full ${health.data.watchdog_healthy ? "bg-green-500" : "bg-yellow-500"}`} />
            <span className="text-zinc-400">Watchdog</span>
          </div>
          <span className="px-2 py-0.5 rounded bg-blue-900/50 text-blue-400 font-semibold">
            {health.data.treasury_tier.replace("_", " ").toUpperCase()}
          </span>
          <span className="text-zinc-500">{health.data.total_outcomes} trades</span>
        </div>
      )}
    </header>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0a0a0f] p-6">
        <div className="max-w-6xl mx-auto">
          <NavBar />
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/treasury" element={<Treasury />} />
            <Route path="/trades/:cycleId" element={<TradeDetail />} />
            <Route path="/analytics" element={<Analytics />} />
          </Routes>
        </div>
      </div>
    </BrowserRouter>
  );
}
