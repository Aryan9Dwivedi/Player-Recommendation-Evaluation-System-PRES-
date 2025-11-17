// src/screens/RecommendationScreen.tsx

import { useEffect, useMemo, useState } from "react";
import { fetchRecommendations } from "../api/recommend";
import type {
  RecommendationResponse,
  RecommendationPlayer,
} from "../api/recommend";

interface RecommendationScreenProps {
  team?: string;
  recommendationContext: any | null;
}

type SortKey = "score" | "minutes" | "age" | "value";

export function RecommendationScreen({
  team = "Chicago Fire",
  recommendationContext,
}: RecommendationScreenProps) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<RecommendationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // FRONTEND FILTERS (simplified to: age, budget, position, minutes)
  const [ageMin, setAgeMin] = useState(16);
  const [ageMax, setAgeMax] = useState(40);
  const [budgetMin, setBudgetMin] = useState(0);
  const [budgetMax, setBudgetMax] = useState(100000000); // 100M upper limit
  const [minMinutes, setMinMinutes] = useState(0);
  const [selectedPosition, setSelectedPosition] = useState<string | "all">("all");
  const [sortBy, setSortBy] = useState<SortKey>("score");

  // Automatically run when we arrive here with a valid context from /analyze
  useEffect(() => {
    async function run() {
      if (!recommendationContext) {
        setResult(null);
        return;
      }

      try {
        setLoading(true);
        setError(null);
        const data = await fetchRecommendations(team, recommendationContext);
        setResult(data);
      } catch (err: any) {
        console.error("Recommendation error", err);
        setError(
          err?.message ||
            "Something went wrong while fetching recommendations."
        );
        setResult(null);
      } finally {
        setLoading(false);
      }
    }

    run();
  }, [team, recommendationContext]);

  // Extract unique positions from results
  const uniquePositions = useMemo(() => {
    if (!result?.players) return [];
    const positions = new Set<string>();
    result.players.forEach((p) => {
      if (p.position) {
        positions.add(p.position);
      }
    });
    return Array.from(positions).sort();
  }, [result]);

  // FRONTEND FILTER + SORT
  const filteredPlayers: RecommendationPlayer[] = useMemo(() => {
    if (!result || !result.players) return [];

    const base = result.players;

    // Apply all filters
    let filtered = base.filter((p) => {
      // Age filter
      if (p.age != null) {
        if (p.age < ageMin || p.age > ageMax) return false;
      }

      // Budget (market value) filter
      if (p.market_value != null) {
        if (p.market_value < budgetMin || p.market_value > budgetMax) {
          return false;
        }
      }

      // Minutes played filter
      if (p.minutes != null) {
        if (p.minutes < minMinutes) return false;
      }

      // Position filter
      if (selectedPosition !== "all" && p.position) {
        if (p.position !== selectedPosition) return false;
      }

      return true;
    });

    // If filters killed everything but backend had players, show message instead
    if (filtered.length === 0 && base.length > 0) {
      // Don't fallback - let user know filters are too strict
      return [];
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "score") {
        const sa = a.rec_score ?? -Infinity;
        const sb = b.rec_score ?? -Infinity;
        return sb - sa;
      }
      if (sortBy === "minutes") {
        const ma = a.minutes ?? -Infinity;
        const mb = b.minutes ?? -Infinity;
        return mb - ma;
      }
      if (sortBy === "age") {
        const aa = a.age ?? Infinity;
        const ab = b.age ?? Infinity;
        return aa - ab;
      }
      if (sortBy === "value") {
        const va = a.market_value ?? -Infinity;
        const vb = b.market_value ?? -Infinity;
        return vb - va;
      }
      return 0;
    });

    return sorted;
  }, [result, ageMin, ageMax, minMinutes, budgetMin, budgetMax, selectedPosition, sortBy]);

  const players = filteredPlayers;
  const areaLabel = result?.area ?? "attack";
  const allPlayersCount = result?.players.length ?? 0;

  return (
    <div className="max-w-7xl mx-auto space-y-6 p-4">
      {/* Header */}
      <div className="flex justify-between items-start gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[0.16em] text-slate-400 mb-1">
            Recommendation Engine
          </div>
          <div className="text-2xl font-semibold tracking-wide">
            Recommended Players for{" "}
            <span className="text-emerald-400">{team}</span>
          </div>
          {!recommendationContext && (
            <div className="mt-2 text-[11px] text-amber-400">
              Run an Error / Issue Analysis and click{" "}
              <span className="font-semibold">
                "Use this analysis for recommendations"
              </span>{" "}
              to populate this screen.
            </div>
          )}
          {result && (
            <div className="mt-1 text-[11px] text-slate-400">
              Focus area from error engine:{" "}
              <span className="capitalize text-emerald-300 font-semibold">
                {areaLabel}
              </span>
            </div>
          )}
        </div>

        {result && (
          <div className="bg-slate-900/80 border border-emerald-500/40 rounded-xl px-3 py-2 text-[11px] text-slate-200 shadow-lg">
            <div className="text-emerald-300 uppercase tracking-[0.14em] mb-1">
              Model Inputs
            </div>
            {result.feature_cols.length > 0 ? (
              <div className="flex flex-wrap gap-1 max-w-xs">
                {result.feature_cols.map((f) => (
                  <span
                    key={f}
                    className="inline-flex items-center px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/40 text-emerald-100 text-[10px]"
                  >
                    {f}
                  </span>
                ))}
              </div>
            ) : (
              <div className="text-slate-400">
                Fallback mode: ranking by minutes / usage.
              </div>
            )}
          </div>
        )}
      </div>

      {/* Loading / Error States */}
      {loading && (
        <div className="flex justify-center py-10">
          <div className="w-10 h-10 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
        </div>
      )}

      {!loading && error && (
        <div className="bg-red-900/40 border border-red-500/50 text-red-100 text-sm rounded-2xl p-4">
          {error}
        </div>
      )}

      {!loading && !error && recommendationContext && !result && (
        <div className="text-sm text-slate-400">
          No recommendations available for the current context.
        </div>
      )}

      {/* Filters Section */}
      {!loading && !error && result && result.players.length > 0 && (
        <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl space-y-4">
          <div className="flex justify-between items-center mb-2">
            <div className="text-sm font-medium text-slate-200">
              Filter Players
            </div>
            <button
              className="text-xs text-sky-300 hover:text-sky-200 transition-colors"
              onClick={() => {
                setAgeMin(16);
                setAgeMax(40);
                setBudgetMin(0);
                setBudgetMax(100000000);
                setMinMinutes(0);
                setSelectedPosition("all");
                setSortBy("score");
              }}
            >
              Reset all filters
            </button>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Age Range */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300">
                Age Range
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={16}
                  max={40}
                  step={1}
                  value={ageMin}
                  onChange={(e) => {
                    const val = Math.min(parseInt(e.target.value, 10), ageMax);
                    setAgeMin(val);
                  }}
                  className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
                />
                <span className="text-xs text-slate-200 font-mono w-8 text-right">
                  {ageMin}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={16}
                  max={40}
                  step={1}
                  value={ageMax}
                  onChange={(e) => {
                    const val = Math.max(parseInt(e.target.value, 10), ageMin);
                    setAgeMax(val);
                  }}
                  className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
                />
                <span className="text-xs text-slate-200 font-mono w-8 text-right">
                  {ageMax}
                </span>
              </div>
              <div className="text-[10px] text-slate-500">
                {ageMin}–{ageMax} years
              </div>
            </div>

            {/* Budget (Market Value) */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300">
                Budget (Market Value)
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={0}
                  max={100000000}
                  step={1000000}
                  value={budgetMin}
                  onChange={(e) => {
                    const val = Math.min(
                      parseInt(e.target.value, 10),
                      budgetMax
                    );
                    setBudgetMin(val);
                  }}
                  className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
                />
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={0}
                  max={100000000}
                  step={1000000}
                  value={budgetMax}
                  onChange={(e) => {
                    const val = Math.max(
                      parseInt(e.target.value, 10),
                      budgetMin
                    );
                    setBudgetMax(val);
                  }}
                  className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
                />
              </div>
              <div className="text-[10px] text-slate-500">
                ${(budgetMin / 1000000).toFixed(1)}M – ${(budgetMax / 1000000).toFixed(1)}M
              </div>
            </div>

            {/* Minutes Played */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300">
                Min. Minutes Played
              </label>
              <input
                type="range"
                min={0}
                max={3000}
                step={100}
                value={minMinutes}
                onChange={(e) =>
                  setMinMinutes(parseInt(e.target.value, 10))
                }
                className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
              />
              <div className="text-[10px] text-slate-500">
                {minMinutes} minutes
              </div>
            </div>

            {/* Position */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300">
                Position
              </label>
              <select
                value={selectedPosition}
                onChange={(e) =>
                  setSelectedPosition(e.target.value as string)
                }
                className="w-full bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-xs text-slate-200 outline-none focus:ring-1 focus:ring-emerald-500 cursor-pointer hover:border-slate-500 transition-colors"
              >
                <option value="all">All Positions</option>
                {uniquePositions.map((pos) => (
                  <option key={pos} value={pos}>
                    {pos}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Sort */}
          <div className="pt-2 border-t border-slate-700">
            <label className="text-xs font-medium text-slate-300 block mb-2">
              Sort By
            </label>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {[
                { value: "score", label: "Fit Score" },
                { value: "minutes", label: "Minutes Played" },
                { value: "age", label: "Age (Youngest)" },
                { value: "value", label: "Value (Highest)" },
              ].map((option) => (
                <button
                  key={option.value}
                  onClick={() => setSortBy(option.value as SortKey)}
                  className={`px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                    sortBy === option.value
                      ? "bg-emerald-600 text-white"
                      : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Player Cards */}
      {!loading && !error && result && (
        <>
          {players.length > 0 ? (
            <div className="space-y-3">
              <div className="text-xs font-medium text-slate-400">
                Showing {players.length} of {allPlayersCount} players
              </div>
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {players.map((p: RecommendationPlayer, idx: number) => (
                  <PlayerCard key={`${p.name}-${idx}`} player={p} />
                ))}
              </div>
            </div>
          ) : result.players.length === 0 ? (
            <div className="text-sm text-slate-400 text-center py-8">
              Backend did not find any candidates for this context. Try
              adjusting the tactical issue or team in the Error / Issue
              Analysis.
            </div>
          ) : (
            <div className="text-sm text-amber-400 text-center py-8">
              No players match your filter criteria. Try adjusting the filters
              to see more results.
            </div>
          )}
        </>
      )}
    </div>
  );
}

function PlayerCard({ player }: { player: RecommendationPlayer }) {
  const {
    name,
    squad,
    position,
    age,
    minutes,
    market_value,
    rec_score,
    key_metrics,
  } = player;

  const metricEntries = key_metrics ? Object.entries(key_metrics) : [];
  const topMetrics = metricEntries.slice(0, 3);

  return (
    <div className="bg-gradient-to-b from-slate-900 to-slate-950 border border-white/10 rounded-2xl p-4 shadow-lg flex flex-col justify-between hover:border-emerald-400/70 hover:shadow-[0_0_35px_rgba(16,185,129,0.3)] transition-all duration-200 hover:-translate-y-1">
      {/* Header */}
      <div>
        <div className="flex justify-between items-start gap-2 mb-3">
          <div>
            <div className="text-sm font-semibold text-slate-50">
              {name}
            </div>
            <div className="text-[11px] text-slate-400 mt-0.5">
              {position || "—"}
              {squad ? ` · ${squad}` : ""}
            </div>
          </div>

          {rec_score != null && (
            <div className="text-right">
              <div className="text-[10px] text-slate-500 uppercase">
                Fit
              </div>
              <div className="text-sm text-emerald-400 font-bold">
                {rec_score.toFixed(1)}
              </div>
              <div className="w-12 h-1 bg-slate-800 rounded-full overflow-hidden mt-1">
                <div
                  className="h-full bg-emerald-500"
                  style={{
                    width: `${Math.max(
                      10,
                      Math.min(100, 50 + rec_score * 10)
                    )}%`,
                  }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-3 gap-2 text-[11px] bg-slate-800/30 rounded-lg p-2">
          <div>
            <div className="text-slate-500 text-[10px]">Age</div>
            <div className="text-slate-100 font-medium">
              {age != null ? Math.round(age) : "—"}
            </div>
          </div>
          <div>
            <div className="text-slate-500 text-[10px]">Minutes</div>
            <div className="text-slate-100 font-medium">
              {minutes != null ? Math.round(minutes) : "—"}
            </div>
          </div>
          <div>
            <div className="text-slate-500 text-[10px]">Value</div>
            <div className="text-slate-100 font-medium text-xs">
              {market_value != null
                ? market_value > 1000000
                  ? `$${(market_value / 1000000).toFixed(1)}M`
                  : `$${(market_value / 1000).toFixed(0)}K`
                : "—"}
            </div>
          </div>
        </div>
      </div>

      {/* Metrics */}
      {topMetrics.length > 0 && (
        <div className="mt-3 border-t border-white/5 pt-3">
          <div className="text-[10px] uppercase text-slate-500 mb-2">
            Key Metrics
          </div>
          <div className="space-y-1">
            {topMetrics.map(([k, v]) => (
              <div
                key={k}
                className="flex justify-between text-[10px] text-slate-300"
              >
                <span className="truncate">{prettyMetricName(k)}</span>
                <span className="text-emerald-300 font-medium">
                  {Number.isFinite(v) ? (v as number).toFixed(2) : v}
                </span>
              </div>
            ))}
          </div>
          {metricEntries.length > 3 && (
            <div className="mt-2 text-[10px] text-slate-500">
              +{metricEntries.length - 3} more metrics
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function prettyMetricName(raw: string): string {
  return raw
    .replace(/_/g, " ")
    .replace("per90", "/90")
    .replace(/\bsca\b/i, "SCA")
    .replace(/\bgca\b/i, "GCA")
    .replace(/\bxg\b/i, "xG")
    .replace(/\bxag\b/i, "xAG");
}

