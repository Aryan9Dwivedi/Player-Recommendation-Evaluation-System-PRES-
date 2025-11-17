// src/App.tsx
import { useState } from "react";
import "./index.css";
import { analyzeTeam } from "./api/analyze";
import { PlayerEvaluationScreen } from "./screens/PlayerEvaluationScreen";
import { ErrorAnalysisScreen } from "./screens/ErrorAnalysisScreen";
import { HomeScreen } from "./screens/HomeScreen";
import { RecommendationScreen } from "./screens/RecommendationScreen";
import presLogo from "./assets/1534935620.svg";

type Page = "home" | "error" | "player" | "reco" | "dashboard";

interface AnalyzeResult {
  stats: any;
  analysis_json: any;
  report: string;
}

function App() {
  const [page, setPage] = useState<Page>("home");
  const [team] = useState("Chicago Fire");

  const [userText, setUserText] = useState("");
  const [loading, setLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<AnalyzeResult | null>(
    null
  );
  const [recommendationContext, setRecommendationContext] =
    useState<any | null>(null);

  async function handleRunAnalysis() {
    try {
      setLoading(true);
      const data = await analyzeTeam(team, userText);
      setAnalysisResult(data);
    } catch (err) {
      console.error(err);
      alert("Something went wrong talking to the backend.");
    } finally {
      setLoading(false);
    }
  }

  function handleUseForRecommendation() {
    if (!analysisResult) return;
    setRecommendationContext(
      analysisResult.analysis_json?.recommendation_input ?? null
    );
    setPage("reco");
  }

  return (
    <div className="min-h-screen flex bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-slate-100 overflow-hidden">
      {/* PERFECT SIDEBAR - FULLY ALIGNED */}
      <aside className="w-20 hover:w-72 bg-gradient-to-b from-slate-900/95 via-slate-900/90 to-slate-900/95 border-r border-white/20 flex flex-col backdrop-blur-xl shadow-[0_8px_32px_rgba(0,0,0,0.8)] transition-all duration-300 ease-in-out group flex-shrink-0 overflow-hidden">
        
        {/* Logo Section - PERFECT ALIGNMENT */}
        <div className="px-3 py-6 border-b border-white/20 flex-shrink-0 flex flex-col items-center">
          {/* Logo Container - Always Visible, Centered */}
          <div className="w-12 h-12 mb-3 flex items-center justify-center bg-white/10 rounded-xl p-2 backdrop-blur flex-shrink-0">
            <img 
              src={presLogo} 
              alt="PRES Logo" 
              className="w-full h-full object-contain filter brightness-110"
            />
          </div>
          
          {/* Content Container - Shows on hover, Perfectly Centered */}
          <div className="w-full text-center opacity-0 group-hover:opacity-100 transition-opacity duration-300">
            {/* PRES Title */}
            <div className="text-xl font-black tracking-[0.2em] bg-gradient-to-r from-sky-300 via-emerald-300 to-sky-300 bg-clip-text text-transparent mb-2 whitespace-nowrap" style={{ fontFamily: "'Poppins', 'Inter', sans-serif" }}>
              PRES
            </div>
            
            {/* Tagline */}
            <div className="text-[8px] text-slate-300 tracking-widest leading-tight px-2 whitespace-normal break-words">
              Next-gen analytics for football
            </div>
          </div>
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 py-6 px-2 space-y-2 overflow-y-auto overflow-x-hidden">
          <NavItem
            label="Home"
            icon="🏠"
            active={page === "home"}
            onClick={() => setPage("home")}
          />
          <NavItem
            label="Error Analysis"
            icon="⚠️"
            active={page === "error"}
            onClick={() => setPage("error")}
            badge="AI"
          />
          <NavItem
            label="Player Evaluation"
            icon="📊"
            active={page === "player"}
            onClick={() => setPage("player")}
          />
          <NavItem
            label="Recommendations"
            icon="🎯"
            active={page === "reco"}
            onClick={() => setPage("reco")}
            badge={recommendationContext ? "Ready" : undefined}
          />
          <NavItem
            label="Player Dashboard"
            icon="📈"
            active={page === "dashboard"}
            onClick={() => setPage("dashboard")}
            badge="Live"
          />
        </nav>

        {/* Footer - NO GLITCH */}
        <div className="px-3 py-4 border-t border-white/20 flex-shrink-0">
          <div className="flex items-center justify-center group-hover:justify-start gap-2 text-[10px] text-slate-400 transition-all overflow-hidden">
            <div className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse shadow-lg shadow-emerald-500/50 flex-shrink-0" />
            <span className="opacity-0 group-hover:opacity-100 transition-opacity duration-300 whitespace-nowrap">System Active</span>
          </div>
          <div className="text-[8px] text-slate-600 text-center group-hover:text-left mt-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300 overflow-hidden">
            <div className="whitespace-normal break-words px-1">FROM NU FOR SOCCER</div>
          </div>
        </div>
      </aside>

      {/* Main content - smooth transitions */}
      <main className="flex-1 overflow-y-auto overflow-x-hidden" key={`page-${page}`}>
        {page === "home" && <HomeScreen key="home-screen-component" />}
        {page === "error" && (
          <ErrorAnalysisScreen
            team={team}
            userText={userText}
            setUserText={setUserText}
            loading={loading}
            result={analysisResult}
            onRun={handleRunAnalysis}
            onUseForRecommendation={handleUseForRecommendation}
          />
        )}
        {page === "player" && <PlayerEvaluationScreen team={team} />}
        {page === "reco" && (
          <RecommendationScreen
            team={team}
            recommendationContext={recommendationContext}
          />
        )}
        {page === "dashboard" && (
          <div className="w-full h-screen flex flex-col">
            {/* Dashboard Header */}
            <div className="bg-gradient-to-r from-slate-900/90 to-slate-800/80 border-b border-white/20 px-8 py-4 backdrop-blur-sm flex-shrink-0">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold text-slate-100">Chicago Fire Player Dashboard</h2>
                  <p className="text-sm text-slate-400 mt-1">Interactive performance analytics and visualizations</p>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" />
                  <span className="text-xs text-slate-400">Live Data</span>
                </div>
              </div>
            </div>
            
            {/* iFrame Container */}
            <div className="flex-1 relative bg-slate-950 overflow-hidden">
              <iframe
                src="http://localhost:8051"
                className="absolute inset-0 w-full h-full border-0"
                title="Player Dashboard"
                style={{ colorScheme: "dark" }}
              />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

/* ENHANCED NAV ITEM - SMOOTH & PERFECT */
interface NavItemProps {
  label: string;
  icon: string;
  active: boolean;
  onClick: () => void;
  badge?: string;
}

function NavItem({ label, icon, active, onClick, badge }: NavItemProps) {
  return (
    <button
      onClick={onClick}
      className={`
        w-full px-3 py-3 rounded-lg
        transition-all duration-300 ease-out
        flex items-center gap-3 relative group/item
        flex-shrink-0 overflow-hidden
        ${
          active
            ? "bg-gradient-to-r from-sky-500/30 to-emerald-500/30 text-white shadow-lg shadow-sky-500/20 border border-sky-400/50"
            : "text-slate-400 hover:bg-white/10 hover:text-slate-100 border border-transparent hover:border-white/20"
        }
      `}
      title={label}
    >
      {/* Icon - Always visible */}
      <span className="text-lg flex-shrink-0 min-w-[24px] text-center">{icon}</span>
      
      {/* Label - Shows on sidebar hover - NO OVERFLOW */}
      <span className="font-semibold text-sm flex-1 text-left opacity-0 group-hover:opacity-100 transition-opacity duration-300 whitespace-nowrap overflow-hidden text-ellipsis">
        {label}
      </span>
      
      {/* Badge - Shows on sidebar hover */}
      {badge && (
        <span
          className={`
            px-2 py-0.5 rounded-full text-[7px] font-bold whitespace-nowrap flex-shrink-0
            opacity-0 group-hover:opacity-100 transition-opacity duration-300
            ${
              badge === "Ready"
                ? "bg-emerald-500/30 border border-emerald-400/60 text-emerald-200"
                : badge === "Live"
                ? "bg-red-500/30 border border-red-400/60 text-red-200 animate-pulse"
                : "bg-sky-500/30 border border-sky-400/60 text-sky-200"
            }
          `}
        >
          {badge}
        </span>
      )}
      
      {/* Active Indicator Bar - PERFECT POSITIONING */}
      {active && (
        <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-7 bg-gradient-to-b from-sky-400 to-emerald-400 rounded-r shadow-lg shadow-sky-500/50 flex-shrink-0" />
      )}
    </button>
  );
}

export default App;