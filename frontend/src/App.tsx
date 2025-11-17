// src/App.tsx
import { useState } from "react";
import "./index.css";
import { analyzeTeam } from "./api/analyze";
import { PlayerEvaluationScreen } from "./screens/PlayerEvaluationScreen";
import { ErrorAnalysisScreen } from "./screens/ErrorAnalysisScreen";
import { HomeScreen } from "./screens/HomeScreen";
import { RecommendationScreen } from "./screens/RecommendationScreen";

type Page = "home" | "error" | "player" | "reco";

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
    <div className="min-h-screen flex bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside className="w-64 bg-black/70 border-r border-white/10 flex flex-col backdrop-blur">
        <div className="px-6 py-5 border-b border-white/10">
          <div className="text-3xl italic tracking-[0.35em] font-semibold">
            PRES
          </div>
          <div className="text-xs text-slate-400 mt-1 font-['Times New Roman',_serif]">
            Player Recommendation &amp; Evaluation System
          </div>
        </div>

        <nav className="flex-1 py-4 space-y-1 text-sm">
          <SidebarItem
            label="Home"
            active={page === "home"}
            onClick={() => setPage("home")}
          />
          <SidebarItem
            label="Error / Issue Analysis"
            active={page === "error"}
            onClick={() => setPage("error")}
          />
          <SidebarItem
            label="Player Evaluation Analysis"
            active={page === "player"}
            onClick={() => setPage("player")}
          />
          <SidebarItem
            label="Recommendation Analysis"
            active={page === "reco"}
            onClick={() => setPage("reco")}
          />
        </nav>

        <div className="px-6 py-4 text-xs text-slate-500 border-t border-white/10">
          Built for NU AI Hackathon
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 p-8 overflow-y-auto">
        {page === "home" && <HomeScreen />}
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
      </main>
    </div>
  );
}

function SidebarItem(props: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  const { label, active, onClick } = props;
  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-6 py-2.5 transition ${
        active
          ? "bg-white/10 text-white"
          : "text-slate-400 hover:bg-white/5 hover:text-slate-100"
      }`}
    >
      {label}
    </button>
  );
}

export default App;
