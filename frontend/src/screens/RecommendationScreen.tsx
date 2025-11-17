import { useEffect, useState } from "react";
import { fetchRecommendations } from "../api/recommend";
import type {
  RecommendationResponse,
  RecommendationPlayer,
} from "../api/recommend";


interface RecommendationScreenProps {
  team: string;
  recommendationContext: any | null;
}

export function RecommendationScreen({
  team,
  recommendationContext,
}: RecommendationScreenProps) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<RecommendationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Automatically run when we arrive here with a valid context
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

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <div className="text-[11px] uppercase tracking-[0.16em] text-slate-400 mb-1">
            Recommendation Engine
          </div>
          <div className="text-2xl font-semibold tracking-wide">
            Recommended Players for {team}
          </div>
          {!recommendationContext && (
            <div className="mt-2 text-[11px] text-amber-400">
              Run an Error / Issue Analysis and click{" "}
              <span className="font-semibold">
                “Use this analysis for recommendations”
              </span>{" "}
              to populate this screen.
            </div>
          )}
        </div>
      </div>

      {/* Loading / error states */}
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
          No recommendations available for the current filters.
        </div>
      )}

      {!loading && !error && result && (
        <div className="space-y-4">
          {/* Summary banner */}
          <div className="bg-slate-900/80 border border-emerald-500/40 rounded-2xl p-4 flex items-center justify-between shadow-xl">
            <div>
              <div className="text-[11px] uppercase text-emerald-400 mb-1">
                Targeted Area of Improvement
              </div>
              <div className="text-sm text-slate-100">
                Focus:{" "}
                <span className="font-semibold capitalize">
                  {result.area}
                </span>{" "}
                (driven by error engine + coach input)
              </div>
              {result.feature_cols.length > 0 && (
                <div className="mt-2 text-[11px] text-slate-400">
                  Key metrics used in ranking:
                  <span className="ml-1 space-x-1">
                    {result.feature_cols.map((f) => (
                      <span
                        key={f}
                        className="inline-block px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/40 text-emerald-200 text-[10px]"
                      >
                        {f}
                      </span>
                    ))}
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Player cards */}
          <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
            {result.players.map((p: RecommendationPlayer, idx: number) => (
              <PlayerCard key={`${p.name}-${idx}`} player={p} />
            ))}
          </div>
        </div>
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

  return (
    <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4 shadow-lg flex flex-col justify-between">
      <div className="space-y-1">
        <div className="text-sm font-semibold text-slate-50">{name}</div>
        <div className="text-[11px] text-slate-400">
          {position || "—"}
          {squad ? ` · ${squad}` : ""}
        </div>
        <div className="flex gap-3 text-[11px] text-slate-400 mt-1">
          {age != null && <span>{Math.round(age)} yrs</span>}
          {minutes != null && <span>{Math.round(minutes)} min</span>}
          {market_value != null && (
            <span>Value: {market_value.toLocaleString()}</span>
          )}
        </div>
      </div>

      {rec_score != null && (
        <div className="mt-3 mb-2">
          <div className="text-[11px] text-slate-400 mb-1">Fit Score</div>
          <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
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
          <div className="text-[10px] text-slate-500 mt-1">
            Model score: {rec_score.toFixed(2)}
          </div>
        </div>
      )}

      {key_metrics && Object.keys(key_metrics).length > 0 && (
        <div className="mt-2 border-t border-white/5 pt-2">
          <div className="text-[11px] text-slate-400 mb-1">
            Relevant metrics
          </div>
          <div className="flex flex-wrap gap-1">
            {Object.entries(key_metrics).map(([k, v]) => (
              <span
                key={k}
                className="inline-flex items-center px-2 py-0.5 rounded-full bg-slate-800 text-[10px] text-slate-200"
              >
                {k}: {v.toFixed(2)}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
