// src/screens/ErrorAnalysisScreen.tsx
import { useEffect, useState } from "react";
import chicagoLogo from "../assets/Chicago_Fire_logo,_2021.svg.png";

interface ErrorAnalysisProps {
  team: string;
  userText: string;
  setUserText: (v: string) => void;
  loading: boolean;
  result: {
    stats: any;
    analysis_json: any;
    report: string;
  } | null;
  onRun: () => void;
  onUseForRecommendation: () => void;
}

export function ErrorAnalysisScreen({
  team,
  userText,
  setUserText,
  loading,
  result,
  onRun,
  onUseForRecommendation,
}: ErrorAnalysisProps) {
  const styleProfile = result?.analysis_json?.style_profile;

  // Roster state
  const [roster, setRoster] = useState<any[] | null>(null);
  const [rosterLoading, setRosterLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    async function loadRoster() {
      try {
        setRosterLoading(true);
        const res = await fetch(
          `http://127.0.0.1:8000/roster/${encodeURIComponent(team)}`
        );
        if (!res.ok) {
          throw new Error(`Roster fetch failed: ${res.status}`);
        }
        const data = await res.json();
        setRoster(data.players ?? []);
      } catch (err) {
        console.error("Roster fetch error", err);
        setRoster(null);
      } finally {
        setRosterLoading(false);
      }
    }
    loadRoster();
  }, [team]);

  const handleCopyReport = () => {
    if (result?.report) {
      navigator.clipboard.writeText(result.report);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-8">
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&family=Inter:wght@300;400;500;600;700;800&display=swap');
        
        @keyframes slideIn {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        
        .slide-in { animation: slideIn 0.5s ease-out; }
        .fade-in { animation: fadeIn 0.3s ease-out; }
      `}</style>

      <div className="space-y-6 max-w-7xl mx-auto">
        {/* HEADER */}
        <div className="slide-in">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-11 h-11 rounded-lg bg-gradient-to-br from-red-500 to-orange-600 flex items-center justify-center shadow-lg shadow-red-500/30">
              <span className="text-xl">⚙️</span>
            </div>
            <h1 className="text-3xl font-black bg-gradient-to-r from-red-400 via-orange-400 to-red-400 bg-clip-text text-transparent" style={{ fontFamily: "'Poppins', sans-serif" }}>
              Error Analysis Engine
            </h1>
          </div>
          <p className="text-slate-400 ml-14" style={{ fontFamily: "'Inter', sans-serif" }}>
            Identify tactical issues, performance bottlenecks, and strategic opportunities for {team}
          </p>
        </div>

        {/* TOP SECTION: Team + Roster */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 slide-in">
          
          {/* Team Card */}
          <div className="lg:col-span-2 card p-6 flex items-center gap-6 relative overflow-hidden group">
            <div className="absolute inset-0 bg-gradient-to-r from-red-500/10 to-orange-500/10 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none" />
            
            <div className="relative w-28 h-28 rounded-2xl bg-white/95 flex items-center justify-center overflow-hidden shadow-xl shadow-red-500/20 ring-2 ring-white/30 transform group-hover:scale-105 transition-all z-10">
              <img src={chicagoLogo} alt="Chicago Fire" className="w-full h-full object-contain" />
            </div>
            
            <div className="relative z-10 flex-1">
              <div className="text-[10px] uppercase tracking-[0.2em] text-slate-400 mb-2 flex items-center gap-2">
                <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
                Current Evaluation
              </div>
              <div className="text-4xl font-black tracking-wide bg-gradient-to-r from-slate-100 to-slate-300 bg-clip-text text-transparent mb-3" style={{ fontFamily: "'Poppins', sans-serif" }}>
                {team}
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                {styleProfile && (
                  <span className="px-3 py-1 bg-red-500/20 border border-red-500/40 text-red-300 text-[11px] rounded-full font-medium">
                    {styleProfile.cluster_label}
                  </span>
                )}
                <span className="text-[11px] text-slate-500">2024/25 Season</span>
              </div>
            </div>
          </div>

          {/* Roster Card */}
          <div className="card p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2" style={{ fontFamily: "'Poppins', sans-serif" }}>
                <span>👥</span>
                Active Roster
              </h3>
              {roster && roster.length > 0 && (
                <span className="px-2.5 py-1 bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-[10px] rounded-full font-bold">
                  {roster.length}
                </span>
              )}
            </div>

            {rosterLoading && (
              <div className="flex items-center justify-center py-12">
                <div className="w-6 h-6 border-2 border-slate-600 border-t-slate-300 rounded-full animate-spin" />
              </div>
            )}

            {!rosterLoading && (!roster || roster.length === 0) && (
              <p className="text-[11px] text-slate-500 text-center py-8">Roster data unavailable</p>
            )}

            {!rosterLoading && roster && roster.length > 0 && (
              <div className="space-y-2 max-h-80 overflow-y-auto pr-2 custom-scrollbar">
                {roster.map((p, idx) => (
                  <div key={`${p.name}-${idx}`} className="p-3 bg-slate-800/40 hover:bg-slate-800/60 border border-slate-700/40 hover:border-slate-600 rounded-lg transition-all group cursor-pointer">
                    <div className="flex justify-between items-start gap-3">
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-semibold text-slate-100 group-hover:text-white transition-colors truncate">
                          {p.name}
                        </div>
                        <div className="text-[10px] text-slate-500 mt-0.5">
                          {p.position ?? "—"} {p.age ? `· ${Math.round(p.age)}yo` : ""}
                        </div>
                      </div>
                      <div className="text-right flex-shrink-0">
                        <div className="text-[11px] font-medium text-slate-200">
                          {p.minutes != null ? Math.round(p.minutes) : "—"}m
                        </div>
                        <div className="text-[10px] text-slate-500 mt-0.5">
                          {p.goals != null ? `${p.goals}G` : ""}
                          {p.goals != null && p.xg != null ? " " : ""}
                          {p.xg != null ? `${p.xg.toFixed(1)}xG` : "—"}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* INPUT SECTION */}
        <div className="card p-6 slide-in">
          <div className="flex justify-between items-start mb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2 mb-1" style={{ fontFamily: "'Poppins', sans-serif" }}>
                <span>💬</span>
                Describe the Issue
              </h2>
              <p className="text-[11px] text-slate-500">Be specific about tactical weaknesses, performance concerns, or tactical adjustments needed</p>
            </div>
            <span className="px-3 py-1 bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 text-[10px] rounded-full font-bold">AI POWERED</span>
          </div>
          
          <textarea
            className="w-full bg-slate-800/50 border border-slate-700 rounded-xl p-4 text-slate-100 placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-red-500/50 focus:border-red-500 resize-none transition-all text-sm leading-relaxed"
            rows={4}
            placeholder="Example: We concede too many chances on the left flank. Striker isn't clinical enough in the box. Midfield lacks creativity in transitions. Need defensive reinforcement and attacking support..."
            value={userText}
            onChange={(e) => setUserText(e.target.value)}
            style={{ fontFamily: "'Inter', sans-serif" }}
          />
          
          <div className="flex gap-3 mt-4">
            <button
              onClick={onRun}
              disabled={loading || !userText.trim()}
              className="relative group px-6 py-3 rounded-lg font-semibold transition-all overflow-hidden disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
              style={{ fontFamily: "'Poppins', sans-serif" }}
            >
              <span className="absolute inset-0 bg-gradient-to-r from-red-600 to-orange-600 opacity-0 group-hover:opacity-100 transition-opacity" />
              <span className="absolute inset-[1px] bg-slate-900 group-hover:bg-gradient-to-r group-hover:from-red-500/20 group-hover:to-orange-500/20 rounded-[6px]" />
              <span className="relative z-10 flex items-center gap-2 text-slate-100">
                {loading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-red-400 border-t-transparent rounded-full animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <span>🔍</span>
                    Start Analysis
                  </>
                )}
              </span>
            </button>
            
            {userText.trim() && !loading && (
              <button
                onClick={() => setUserText("")}
                className="px-4 py-3 bg-slate-800/50 hover:bg-slate-800 border border-slate-700 rounded-lg text-slate-300 font-medium transition-all text-sm"
              >
                Clear
              </button>
            )}
          </div>
        </div>

        {/* LOADING STATE */}
        {loading && (
          <div className="flex flex-col items-center justify-center py-20 fade-in">
            <div className="w-12 h-12 border-3 border-red-500 border-t-transparent rounded-full animate-spin mb-4" />
            <p className="text-slate-300 font-medium" style={{ fontFamily: "'Poppins', sans-serif" }}>Analyzing performance data...</p>
            <p className="text-slate-500 text-sm mt-1" style={{ fontFamily: "'Inter', sans-serif" }}>This may take a moment</p>
          </div>
        )}

        {/* RESULTS */}
        {!loading && result && (
          <div className="grid grid-cols-1 xl:grid-cols-3 gap-6 fade-in">
            {/* Left: Stats + Report */}
            <div className="xl:col-span-2 space-y-6">
              <StatsSection stats={result.stats} />
              <ReportSection report={result.report} copied={copied} onCopy={handleCopyReport} />
            </div>

            {/* Right: Issues + Actions */}
            <div className="space-y-4">
              <IssuesSection analysis={result.analysis_json} />
              <ActionsCard onUseForRecommendation={onUseForRecommendation} hasResult={!!result} />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ==================== COMPONENTS ==================== */

function StatsSection({ stats }: { stats: any }) {
  if (!stats) return null;

  const groups = [
    { key: "attack", label: "Attack", icon: "⚔️", color: "from-red-500 to-orange-500" },
    { key: "defense", label: "Defense", icon: "🛡️", color: "from-blue-500 to-cyan-500" },
    { key: "possession", label: "Possession", icon: "⚽", color: "from-emerald-500 to-teal-500" },
    { key: "creation", label: "Creation", icon: "🎯", color: "from-purple-500 to-pink-500" },
  ];

  return (
    <div className="card p-6 fade-in">
      <div className="flex items-center justify-between mb-5">
        <div>
          <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2" style={{ fontFamily: "'Poppins', sans-serif" }}>
            <span>📊</span>
            Team Metrics
          </h2>
          <p className="text-[10px] text-slate-500 mt-1">Performance vs League Average</p>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {groups.map((g, idx) => {
          const block = (stats as Record<string, any>)[g.key];
          if (!block) return null;

          const avgPercentile = Object.values(block).reduce((acc: number, m: any) => 
            acc + (typeof m.percentile === "number" ? m.percentile : 50), 0
          ) / Object.values(block).length;

          return (
            <div key={g.key} className={`bg-gradient-to-br from-slate-800/50 to-slate-900/30 border border-slate-700/50 hover:border-slate-600 rounded-xl p-4 transition-all fade-in`} style={{ animationDelay: `${idx * 0.1}s` }}>
              <div className="flex items-center justify-between mb-4">
                <div className="text-sm font-bold text-slate-100 flex items-center gap-2">
                  <span className="text-lg">{g.icon}</span>
                  {g.label}
                </div>
                <span className={`px-2 py-1 bg-gradient-to-r ${g.color} bg-clip-text text-transparent font-bold text-xs`}>
                  {Math.round(avgPercentile)}th %ile
                </span>
              </div>

              <div className="space-y-2.5">
                {Object.entries(block as Record<string, any>).map(([metricKey, metric]) => {
                  const m = metric as any;
                  const value = typeof m.value === "number" ? m.value.toFixed(2) : String(m.value);
                  const pct = typeof m.percentile === "number" ? m.percentile : 50;

                  return (
                    <div key={String(metricKey)} className="space-y-1">
                      <div className="flex justify-between items-center text-[11px]">
                        <span className="text-slate-300 capitalize font-medium">
                          {metricKey.replace(/_/g, " ")}
                        </span>
                        <span className="text-slate-400">{value}</span>
                      </div>
                      <div className="h-1.5 bg-slate-700/50 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all duration-500 bg-gradient-to-r ${g.color}`}
                          style={{ width: `${Math.min(pct, 100)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function IssuesSection({ analysis }: { analysis: any }) {
  if (!analysis) return null;

  const issues = analysis.team_issues ?? [];
  const strengths = analysis.team_strengths ?? [];
  const userNeeds = analysis.user_needs ?? [];

  return (
    <div className="card p-6 space-y-4 fade-in">
      {/* Critical Issues */}
      <div>
        <h3 className="text-sm font-bold text-red-400 flex items-center gap-2 mb-3" style={{ fontFamily: "'Poppins', sans-serif" }}>
          <span>⚠️</span>
          Critical Issues
        </h3>
        {issues.length === 0 ? (
          <p className="text-[11px] text-slate-500">No critical issues detected</p>
        ) : (
          <div className="space-y-2">
            {issues.map((i: any, idx: number) => (
              <div key={idx} className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 hover:bg-red-500/15 transition-all">
                <div className="text-[11px] font-bold text-red-300 mb-1">
                  [{i.area}] {i.metric}
                </div>
                <p className="text-[10px] text-slate-400">{i.description}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Key Strengths */}
      <div>
        <h3 className="text-sm font-bold text-emerald-400 flex items-center gap-2 mb-3" style={{ fontFamily: "'Poppins', sans-serif" }}>
          <span>✓</span>
          Key Strengths
        </h3>
        {strengths.length === 0 ? (
          <p className="text-[11px] text-slate-500">No standout strengths detected</p>
        ) : (
          <div className="space-y-2">
            {strengths.map((s: any, idx: number) => (
              <div key={idx} className="bg-emerald-500/10 border border-emerald-500/30 rounded-lg p-3 hover:bg-emerald-500/15 transition-all">
                <div className="text-[11px] font-bold text-emerald-300 mb-1">
                  [{s.area}] {s.metric}
                </div>
                <p className="text-[10px] text-slate-400">{s.description}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Coach Concerns */}
      {userNeeds.length > 0 && (
        <div>
          <h3 className="text-sm font-bold text-amber-400 flex items-center gap-2 mb-3" style={{ fontFamily: "'Poppins', sans-serif" }}>
            <span>📝</span>
            Focus Areas
          </h3>
          <div className="space-y-2">
            {userNeeds.map((u: any, idx: number) => (
              <div key={idx} className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3">
                <div className="text-[11px] font-medium text-amber-300">
                  [{u.area}] {u.sub_area}
                </div>
                <span className="text-[10px] text-amber-400/70">Priority: {u.priority}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function ReportSection({ report, copied, onCopy }: { report: string; copied: boolean; onCopy: () => void }) {
  if (!report) return null;

  return (
    <div className="card p-6 fade-in">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2" style={{ fontFamily: "'Poppins', sans-serif" }}>
          <span>📋</span>
          AI Analysis Report
        </h2>
        <button
          onClick={onCopy}
          className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-[10px] font-medium text-slate-300 transition-all"
        >
          {copied ? "✓ Copied" : "Copy Report"}
        </button>
      </div>
      
      <div className="bg-slate-800/30 border border-slate-700/50 rounded-lg p-5">
        <pre className="text-[12px] text-slate-200 whitespace-pre-wrap leading-relaxed max-h-[450px] overflow-y-auto custom-scrollbar" style={{ fontFamily: "'Inter', sans-serif" }}>
          {report}
        </pre>
      </div>
    </div>
  );
}

function ActionsCard({ onUseForRecommendation, hasResult }: { onUseForRecommendation: () => void; hasResult: boolean }) {
  return (
    <div className="card p-6 space-y-3 fade-in">
      <h3 className="text-sm font-bold text-slate-100 flex items-center gap-2" style={{ fontFamily: "'Poppins', sans-serif" }}>
        <span>🚀</span>
        Next Steps
      </h3>
      
      <button
        onClick={onUseForRecommendation}
        disabled={!hasResult}
        className="w-full relative group px-4 py-3 rounded-lg font-semibold overflow-hidden disabled:opacity-50 disabled:cursor-not-allowed transition-all"
        style={{ fontFamily: "'Poppins', sans-serif" }}
      >
        <span className="absolute inset-0 bg-gradient-to-r from-emerald-600 to-teal-600 opacity-0 group-hover:opacity-100 transition-opacity" />
        <span className="absolute inset-[1px] bg-slate-900 group-hover:bg-gradient-to-r group-hover:from-emerald-500/20 group-hover:to-teal-500/20 rounded-[6px]" />
        <span className="relative z-10 flex items-center justify-center gap-2 text-slate-100 group-hover:text-white">
          <span>🎯</span>
          Get Player Recommendations
          <span className="group-hover:translate-x-1 transition-transform">→</span>
        </span>
      </button>

      <button className="w-full px-4 py-3 bg-slate-800/50 hover:bg-slate-800 border border-slate-700 rounded-lg text-slate-300 font-medium transition-all text-sm flex items-center justify-center gap-2">
        <span>📄</span>
        Export Report
      </button>
    </div>
  );
}