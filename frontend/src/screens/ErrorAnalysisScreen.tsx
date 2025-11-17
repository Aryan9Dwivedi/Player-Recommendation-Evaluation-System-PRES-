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

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top: logo + team + roster */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* BIG logo + team name */}
        <div className="lg:col-span-2 bg-slate-900/80 border border-white/10 rounded-3xl p-6 flex items-center gap-6 shadow-xl">
          <div className="w-24 h-24 rounded-full bg-white flex items-center justify-center overflow-hidden border border-white/20 shadow-[0_0_40px_rgba(248,113,113,0.35)]">
            <img
              src={chicagoLogo}
              alt="Chicago Fire"
              className="w-full h-full object-contain"
            />
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-[0.16em] text-slate-400 mb-1">
              Current Team Evaluation
            </div>
            <div className="text-2xl font-semibold tracking-wide">
              {team}
            </div>
            {styleProfile && (
              <div className="mt-2 text-[11px] text-slate-400">
                Style cluster:{" "}
                <span className="text-sky-400 font-medium">
                  {styleProfile.cluster_label}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Roster snapshot panel */}
        <div className="bg-slate-900/80 border border-white/10 rounded-3xl p-5 shadow-xl flex flex-col">
          <div className="text-[11px] uppercase tracking-[0.16em] text-slate-400 mb-3">
            Current Roster Snapshot
          </div>

          {rosterLoading && (
            <div className="text-[11px] text-slate-500">Loading roster…</div>
          )}

          {!rosterLoading && (!roster || roster.length === 0) && (
            <p className="text-[11px] text-slate-500">
              Roster data not available.
            </p>
          )}

          {!rosterLoading && roster && roster.length > 0 && (
            <div className="flex-1 -mx-3 max-h-72 overflow-y-auto pr-2">
              {roster.map((p, idx) => (
                <div
                  key={`${p.name}-${idx}`}
                  className="px-3 py-2 flex justify-between items-center border-b border-white/5 last:border-b-0"
                >
                  <div>
                    <div className="text-[12px] font-semibold text-slate-100">
                      {p.name}
                    </div>
                    <div className="text-[11px] text-slate-400">
                      {p.position ?? "—"}
                      {p.age ? ` · ${Math.round(p.age)} yrs` : ""}
                    </div>
                  </div>
                  <div className="text-right text-[11px] text-slate-400">
                    {p.minutes != null && (
                      <div className="text-slate-300">
                        {Math.round(p.minutes)} min
                      </div>
                    )}
                    <div>
                      {p.goals != null && (
                        <span className="mr-2">{p.goals} G</span>
                      )}
                      {p.xg != null && (
                        <span className="text-slate-400">
                          {p.xg.toFixed(2)} xG
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Input area */}
      <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl space-y-3">
        <div className="flex justify-between items-center">
          <div className="text-xs uppercase text-slate-400">
            Scout / Coach Input
          </div>
        </div>
        <textarea
          className="w-full bg-black/40 border border-white/10 rounded-xl p-3 text-sm outline-none focus:ring-1 focus:ring-sky-500"
          rows={4}
          placeholder="Example: We struggle to defend transitions and our striker misses clear chances..."
          value={userText}
          onChange={(e) => setUserText(e.target.value)}
        />
        <div className="flex gap-3">
          <button
            onClick={onRun}
            disabled={loading}
            className="px-4 py-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:bg-sky-900 text-sm font-medium transition"
          >
            {loading ? "Running analysis…" : "Start Error Engine Analysis"}
          </button>
        </div>
      </div>

      {/* Loading spinner */}
      {loading && (
        <div className="flex justify-center py-10">
          <div className="w-10 h-10 border-2 border-sky-500 border-t-transparent rounded-full animate-spin" />
        </div>
      )}

      {/* Results */}
      {!loading && result && (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-4">
            <StatsSection stats={result.stats} />
            <ReportSection report={result.report} />
          </div>

          <div className="space-y-4">
            <IssuesSection analysis={result.analysis_json} />
            <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4 space-y-3 shadow-xl">
              <button
                onClick={onUseForRecommendation}
                disabled={!result}
                className="w-full px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-sm font-medium transition"
              >
                Use this analysis for recommendations
              </button>
              <button
                onClick={() => window.print()}
                className="w-full px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sm transition"
              >
                Download / Print Report
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/* --- helper sections (same as before) --- */

function StatsSection({ stats }: { stats: any }) {
  if (!stats) return null;

  const groups: { key: string; label: string }[] = [
    { key: "attack", label: "Attack" },
    { key: "defense", label: "Defense" },
    { key: "possession", label: "Possession" },
    { key: "creation", label: "Chance Creation" },
  ];

  return (
    <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl">
      <div className="text-xs uppercase text-slate-400 mb-3">
        Team Metrics vs League
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        {groups.map((g) => {
          const block = (stats as Record<string, any>)[g.key];
          if (!block) return null;

          return (
            <div key={g.key} className="bg-black/30 rounded-xl p-3">
              <div className="text-[11px] text-slate-400 mb-1">{g.label}</div>
              {Object.entries(block as Record<string, any>).map(
                ([metricKey, metric]) => {
                  const m = metric as any;
                  const value =
                    typeof m.value === "number"
                      ? m.value.toFixed(2)
                      : String(m.value);
                  const pct =
                    typeof m.percentile === "number"
                      ? m.percentile.toFixed(1)
                      : String(m.percentile);

                  return (
                    <div
                      key={String(metricKey)}
                      className="flex justify-between items-center text-[11px] py-1"
                    >
                      <div className="text-slate-200">
                        {metricKey.replace(/_/g, " ")}
                      </div>
                      <div className="text-right text-slate-400">
                        <div>{value}</div>
                        <div className="text-[10px]">{pct}th pct</div>
                      </div>
                    </div>
                  );
                }
              )}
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
    <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4 shadow-xl space-y-4">
      <div>
        <div className="text-[11px] uppercase text-red-400 mb-1">
          Data-Driven Issues
        </div>
        {issues.length === 0 && (
          <div className="text-[11px] text-slate-500">
            No major red flags from error engine.
          </div>
        )}
        {issues.map((i: any, idx: number) => (
          <div key={idx} className="text-[11px] text-slate-200 mb-1">
            <span className="font-semibold">[{i.area}] </span>
            {i.metric} – {i.description}
          </div>
        ))}
      </div>

      <div>
        <div className="text-[11px] uppercase text-emerald-400 mb-1">
          Data-Driven Strengths
        </div>
        {strengths.length === 0 && (
          <div className="text-[11px] text-slate-500">
            No standout strengths detected.
          </div>
        )}
        {strengths.map((s: any, idx: number) => (
          <div key={idx} className="text-[11px] text-slate-200 mb-1">
            <span className="font-semibold">[{s.area}] </span>
            {s.metric} – {s.description}
          </div>
        ))}
      </div>

      <div>
        <div className="text-[11px] uppercase text-amber-400 mb-1">
          Coach / Scout Concerns
        </div>
        {userNeeds.length === 0 && (
          <div className="text-[11px] text-slate-500">
            No explicit coach input for this run.
          </div>
        )}
        {userNeeds.map((u: any, idx: number) => (
          <div key={idx} className="text-[11px] text-slate-200 mb-1">
            <span className="font-semibold">[{u.area}] </span>
            {u.sub_area} (priority: {u.priority})
          </div>
        ))}
      </div>
    </div>
  );
}

function ReportSection({ report }: { report: string }) {
  if (!report) return null;

  return (
    <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl">
      <div className="text-xs uppercase text-slate-400 mb-3">
        Analyst Report
      </div>
      <pre className="text-[11px] text-slate-200 whitespace-pre-wrap leading-relaxed max-h-[360px] overflow-auto">
        {report}
      </pre>
    </div>
  );
}
