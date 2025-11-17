// src/screens/PlayerEvaluationScreen.tsx
import { useEffect, useState } from "react";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { fetchPlayerEvals } from "../api/players";
import type { PlayerEval } from "../api/players";

interface Props {
  team: string;
}

export function PlayerEvaluationScreen({ team }: Props) {
  const [players, setPlayers] = useState<PlayerEval[]>([]);
  const [meta, setMeta] = useState<{
    team: string;
    value_min: number;
    value_max: number;
    perf_min: number;
    perf_max: number;
  } | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [posFilter, setPosFilter] =
    useState<"ALL" | "ATT" | "MID" | "DEF" | "GK">("ALL");
  const [budgetMin, setBudgetMin] = useState<number | undefined>(undefined);
  const [budgetMax, setBudgetMax] = useState<number | undefined>(undefined);

  async function loadPlayers() {
    try {
      setLoading(true);
      setError(null);
      const data = await fetchPlayerEvals(team, budgetMin, budgetMax);
      setPlayers(data.players || []);
      setMeta(data.meta || null);

      if (data.meta && budgetMin == null && budgetMax == null) {
        setBudgetMin(data.meta.value_min);
        setBudgetMax(data.meta.value_max);
      }
    } catch (e: any) {
      console.error(e);
      setError(e.message ?? "Failed to load players");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPlayers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [team]);

  const filteredPlayers = players.filter((p) => {
    if (posFilter !== "ALL" && p.pos_group !== posFilter) return false;
    if (budgetMin != null && p.value < budgetMin) return false;
    if (budgetMax != null && p.value > budgetMax) return false;
    return true;
  });

  const undervalued = filteredPlayers.filter(
    (p) => p.valuation_flag === "undervalued"
  );
  const overvalued = filteredPlayers.filter(
    (p) => p.valuation_flag === "overvalued"
  );
  const fair = filteredPlayers.filter((p) => p.valuation_flag === "fair");

  // Chart data: All filtered players (scatter - value vs performance)
  const valuationChartData = filteredPlayers.map((p) => ({
    name: p.name,
    value: p.value,
    performance_score: p.performance_score,
    position: p.position,
    age: p.age,
    valuation_flag: p.valuation_flag,
  }));

  const getPointColor = (flag: string) => {
    if (flag === "undervalued") return "#22c55e";
    if (flag === "overvalued") return "#ef4444";
    return "#06b6d4";
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-8">
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&family=Inter:wght@300;400;500;600;700;800&display=swap');
        
        @keyframes slideIn {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        
        .slide-in { animation: slideIn 0.5s ease-out; }
      `}</style>

      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="slide-in">
          <div className="flex items-center gap-4 mb-3">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/30">
              <span className="text-2xl">📊</span>
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-[0.2em] text-slate-400 mb-1">
                Player Analysis
              </div>
              <h1 className="text-3xl font-black bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent" style={{ fontFamily: "'Poppins', sans-serif" }}>
                Player Valuation & Performance
              </h1>
            </div>
          </div>
          <p className="text-slate-400 text-sm ml-16" style={{ fontFamily: "'Inter', sans-serif" }}>
            Compare market value vs performance. <span className="text-emerald-400 font-semibold">Green = Undervalued</span>,{" "}
            <span className="text-red-400 font-semibold">Red = Overvalued</span>,{" "}
            <span className="text-cyan-400 font-semibold">Cyan = Fair Value</span>.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* FILTERS SIDEBAR */}
          <div className="lg:col-span-1">
            <div className="bg-slate-900/50 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-xl sticky top-8 space-y-6 hover:border-white/20 transition-all">
              {/* Title */}
              <div>
                <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2 mb-1" style={{ fontFamily: "'Poppins', sans-serif" }}>
                  <span>🔍</span>
                  Filters
                </h2>
                <p className="text-[10px] text-slate-500">Refine your player search</p>
              </div>

              {/* Position Group Filter */}
              <div className="space-y-3">
                <div className="text-xs font-medium text-slate-300" style={{ fontFamily: "'Poppins', sans-serif" }}>Position Group</div>
                <div className="grid grid-cols-3 gap-2">
                  {["ALL", "ATT", "MID", "DEF", "GK"].map((g) => (
                    <button
                      key={g}
                      onClick={() => setPosFilter(g as any)}
                      className={`px-3 py-2 rounded-lg text-xs font-bold border transition-all ${
                        posFilter === g
                          ? "bg-gradient-to-r from-cyan-500/30 to-blue-500/30 border-cyan-500/60 text-white shadow-lg shadow-cyan-500/20"
                          : "border-slate-700 text-slate-400 hover:bg-slate-800/50 hover:border-slate-600"
                      }`}
                    >
                      {g}
                    </button>
                  ))}
                </div>
              </div>

              {/* Budget Filter */}
              <div className="pt-4 border-t border-slate-700/50 space-y-4">
                <div className="text-xs font-medium text-slate-300 flex items-center gap-2" style={{ fontFamily: "'Poppins', sans-serif" }}>
                  <span>💰</span>
                  Budget Range
                </div>
                {meta ? (
                  <div className="space-y-4">
                    {/* Min Budget */}
                    <div className="space-y-2">
                      <div className="flex justify-between items-center text-[10px]">
                        <span className="text-slate-500">Minimum</span>
                        <span className="text-slate-200 font-semibold">${(budgetMin ?? meta.value_min).toFixed(1)}M</span>
                      </div>
                      <input
                        type="range"
                        min={meta.value_min}
                        max={meta.value_max}
                        step={0.1}
                        value={budgetMin ?? meta.value_min}
                        onChange={(e) => setBudgetMin(Number(e.target.value))}
                        className="w-full h-2 bg-slate-700 rounded-full appearance-none cursor-pointer accent-cyan-500"
                      />
                    </div>

                    {/* Max Budget */}
                    <div className="space-y-2">
                      <div className="flex justify-between items-center text-[10px]">
                        <span className="text-slate-500">Maximum</span>
                        <span className="text-slate-200 font-semibold">${(budgetMax ?? meta.value_max).toFixed(1)}M</span>
                      </div>
                      <input
                        type="range"
                        min={meta.value_min}
                        max={meta.value_max}
                        step={0.1}
                        value={budgetMax ?? meta.value_max}
                        onChange={(e) => setBudgetMax(Number(e.target.value))}
                        className="w-full h-2 bg-slate-700 rounded-full appearance-none cursor-pointer accent-blue-500"
                      />
                    </div>

                    {/* Apply Button */}
                    <button
                      onClick={loadPlayers}
                      disabled={loading}
                      className="w-full relative group px-4 py-2.5 rounded-lg font-semibold overflow-hidden disabled:opacity-50 transition-all"
                      style={{ fontFamily: "'Poppins', sans-serif" }}
                    >
                      <span className="absolute inset-0 bg-gradient-to-r from-cyan-600 to-blue-600 opacity-0 group-hover:opacity-100 transition-opacity" />
                      <span className="absolute inset-[1px] bg-slate-900 group-hover:bg-gradient-to-r group-hover:from-cyan-500/20 group-hover:to-blue-500/20 rounded-[6px]" />
                      <span className="relative z-10 text-sm text-slate-100 group-hover:text-white">
                        {loading ? "Applying..." : "Apply Filters"}
                      </span>
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center py-6">
                    <div className="w-6 h-6 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin mb-2" />
                    <p className="text-[10px] text-slate-500">Loading range...</p>
                  </div>
                )}
              </div>

              {/* Legend */}
              <div className="pt-4 border-t border-slate-700/50 space-y-3">
                <div className="text-xs font-medium text-slate-300">Legend</div>
                <div className="space-y-2 text-[11px]">
                  <div className="flex items-center gap-2 p-2 bg-emerald-500/10 rounded-lg">
                    <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 flex-shrink-0" />
                    <span className="text-emerald-300">Undervalued</span>
                  </div>
                  <div className="flex items-center gap-2 p-2 bg-cyan-500/10 rounded-lg">
                    <div className="w-2.5 h-2.5 rounded-full bg-cyan-500 flex-shrink-0" />
                    <span className="text-cyan-300">Fair Value</span>
                  </div>
                  <div className="flex items-center gap-2 p-2 bg-red-500/10 rounded-lg">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-500 flex-shrink-0" />
                    <span className="text-red-300">Overvalued</span>
                  </div>
                </div>
              </div>

              {/* Stats Cards */}
              <div className="pt-4 border-t border-slate-700/50">
                <div className="text-xs font-medium text-slate-300 mb-3">Current Filter</div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="bg-slate-800/40 rounded-lg p-3 border border-slate-700/50">
                    <div className="text-[10px] text-slate-500 mb-1">Total</div>
                    <div className="text-2xl font-bold text-slate-100">{filteredPlayers.length}</div>
                  </div>
                  <div className="bg-emerald-500/10 rounded-lg p-3 border border-emerald-500/30">
                    <div className="text-[10px] text-emerald-400 mb-1">Undervalued</div>
                    <div className="text-2xl font-bold text-emerald-300">{undervalued.length}</div>
                  </div>
                  <div className="bg-red-500/10 rounded-lg p-3 border border-red-500/30">
                    <div className="text-[10px] text-red-400 mb-1">Overvalued</div>
                    <div className="text-2xl font-bold text-red-300">{overvalued.length}</div>
                  </div>
                  <div className="bg-cyan-500/10 rounded-lg p-3 border border-cyan-500/30">
                    <div className="text-[10px] text-cyan-400 mb-1">Fair Value</div>
                    <div className="text-2xl font-bold text-cyan-300">{fair.length}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* MAIN CONTENT */}
          <div className="lg:col-span-3 space-y-6">
            {/* Chart: Valuation Scatter (Value vs Performance) */}
            <div className="bg-slate-900/50 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-xl hover:border-white/20 transition-all slide-in">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2 mb-1" style={{ fontFamily: "'Poppins', sans-serif" }}>
                    <span>🎯</span>
                    Market Value vs Performance
                  </h2>
                  <p className="text-[10px] text-slate-500">Each point is a player. Higher performance at lower value = Better value. Hover for details.</p>
                </div>
                <div className="px-3 py-1.5 bg-blue-500/20 border border-blue-500/40 text-blue-300 text-xs rounded-full font-bold">
                  {filteredPlayers.length} players
                </div>
              </div>

              {/* Chart Container */}
              <div style={{ width: "100%", height: "500px" }}>
                {loading ? (
                  <div className="flex flex-col items-center justify-center h-full">
                    <div className="w-8 h-8 border-3 border-blue-500 border-t-transparent rounded-full animate-spin mb-3" />
                    <p className="text-sm text-slate-400" style={{ fontFamily: "'Poppins', sans-serif" }}>Loading player data...</p>
                  </div>
                ) : error ? (
                  <div className="flex items-center justify-center h-full">
                    <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-center max-w-md">
                      <div className="text-red-400 text-sm font-bold mb-1">Error Loading Data</div>
                      <p className="text-[11px] text-slate-400">{error}</p>
                    </div>
                  </div>
                ) : valuationChartData.length === 0 ? (
                  <div className="flex items-center justify-center h-full">
                    <div className="text-center">
                      <div className="text-5xl mb-3">🔍</div>
                      <p className="text-slate-400 font-medium">No players match your filters</p>
                      <p className="text-[11px] text-slate-500 mt-1">Try adjusting position or budget range</p>
                    </div>
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart margin={{ top: 20, right: 20, bottom: 60, left: 60 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.2)" />
                      <XAxis
                        type="number"
                        dataKey="value"
                        name="Market Value"
                        tick={{ fontSize: 12, fill: "#94a3b8" }}
                        label={{ value: "Market Value ($M)", position: "bottom", offset: 10, fill: "#64748b", fontSize: 12, fontWeight: "bold" }}
                      />
                      <YAxis
                        type="number"
                        dataKey="performance_score"
                        name="Performance Score"
                        tick={{ fontSize: 12, fill: "#94a3b8" }}
                        label={{ value: "Performance Score", angle: -90, position: "left", offset: 10, fill: "#64748b", fontSize: 12, fontWeight: "bold" }}
                      />
                      <Tooltip
                        cursor={{ strokeDasharray: "3 3" }}
                        contentStyle={{
                          backgroundColor: "#020617",
                          border: "2px solid rgba(148, 163, 184, 0.5)",
                          borderRadius: "12px",
                          fontSize: 12,
                          padding: "12px 16px"
                        }}
                        formatter={(value: any, name: string) => {
                          if (name === "value") return [`$${(value as number).toFixed(1)}M`, "Market Value"];
                          if (name === "performance_score") return [`${(value as number).toFixed(1)}`, "Performance"];
                          return [value, name];
                        }}
                        labelFormatter={(_, payload) => {
                          const p = payload && payload[0]?.payload;
                          return p ? `${p.name}` : "";
                        }}
                      />
                      <Scatter 
                        name="Undervalued" 
                        data={undervalued} 
                        fill="#22c55e"
                        fillOpacity={0.8}
                      />
                      <Scatter 
                        name="Fair Value" 
                        data={fair} 
                        fill="#06b6d4"
                        fillOpacity={0.7}
                      />
                      <Scatter 
                        name="Overvalued" 
                        data={overvalued} 
                        fill="#ef4444"
                        fillOpacity={0.8}
                      />
                    </ScatterChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* Player Table Card */}
            <div className="bg-slate-900/50 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-xl hover:border-white/20 transition-all slide-in">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2 mb-1" style={{ fontFamily: "'Poppins', sans-serif" }}>
                    <span>👥</span>
                    Player Rankings
                  </h2>
                  <p className="text-[10px] text-slate-500">Sorted by market value (highest to lowest)</p>
                </div>
              </div>

              <div className="bg-slate-800/20 rounded-xl border border-slate-700/50 overflow-hidden">
                <div className="max-h-96 overflow-y-auto">
                  <table className="w-full text-[11px] text-slate-200">
                    <thead className="text-slate-400 sticky top-0 bg-slate-900/95 backdrop-blur">
                      <tr className="border-b border-white/10">
                        <th className="py-3 px-3 text-left font-semibold">Player</th>
                        <th className="py-3 px-3 text-center font-semibold text-[10px]">Pos</th>
                        <th className="py-3 px-3 text-center font-semibold text-[10px]">Age</th>
                        <th className="py-3 px-3 text-right font-semibold text-[10px]">Min</th>
                        <th className="py-3 px-3 text-right font-semibold text-[10px]">G</th>
                        <th className="py-3 px-3 text-right font-semibold text-[10px]">xG</th>
                        <th className="py-3 px-3 text-right font-semibold text-[10px]">Value</th>
                        <th className="py-3 px-3 text-right font-semibold text-[10px]">Perf</th>
                        <th className="py-3 px-3 text-center font-semibold text-[10px]">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredPlayers
                        .slice()
                        .sort((a, b) => b.value - a.value)
                        .map((p, idx) => (
                          <tr 
                            key={`player-${idx}-${p.name}`}
                            className="border-b border-white/5 hover:bg-white/5 transition-colors group"
                          >
                            <td className="py-3 px-3 font-semibold text-slate-100 group-hover:text-white">{p.name}</td>
                            <td className="py-3 px-3 text-center text-slate-400">{p.position}</td>
                            <td className="py-3 px-3 text-center text-slate-400">{p.age ?? "—"}</td>
                            <td className="py-3 px-3 text-right text-slate-400">{p.minutes ?? "—"}</td>
                            <td className="py-3 px-3 text-right text-slate-300 font-medium">{p.goals ?? "—"}</td>
                            <td className="py-3 px-3 text-right text-slate-400">{p.xg?.toFixed(1) ?? "—"}</td>
                            <td className="py-3 px-3 text-right font-bold text-blue-400">${p.value.toFixed(1)}M</td>
                            <td className="py-3 px-3 text-right font-medium text-emerald-400">
                              {p.performance_score.toFixed(1)}
                            </td>
                            <td className="py-3 px-3 text-center">
                              {p.valuation_flag === "undervalued" && (
                                <span className="px-2 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-[9px] font-bold inline-block">✓ Under</span>
                              )}
                              {p.valuation_flag === "overvalued" && (
                                <span className="px-2 py-1 rounded-full bg-red-500/20 border border-red-500/40 text-red-300 text-[9px] font-bold inline-block">✗ Over</span>
                              )}
                              {p.valuation_flag === "fair" && (
                                <span className="px-2 py-1 rounded-full bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 text-[9px] font-bold inline-block">≈ Fair</span>
                              )}
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}