import { useEffect, useState } from "react";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  Legend,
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

      // initialise budget range from meta on first load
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

  return (
    <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Filters */}
      <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl space-y-4">
        <h2 className="text-sm font-semibold mb-1">Player Evaluation</h2>
        <p className="text-[11px] text-slate-400 mb-2">
          Compare MLS players by how much performance they deliver for their
          cost. Points above the trend line are{" "}
          <span className="text-emerald-400 font-semibold">undervalued</span>.
        </p>

        {/* Position group */}
        <div className="space-y-1">
          <div className="text-[11px] text-slate-400">Position Group</div>
          <div className="flex flex-wrap gap-2">
            {["ALL", "ATT", "MID", "DEF", "GK"].map((g) => (
              <button
                key={g}
                onClick={() => setPosFilter(g as any)}
                className={`px-2.5 py-1 rounded-full text-[11px] border ${
                  posFilter === g
                    ? "bg-sky-500 border-sky-400 text-white"
                    : "border-white/10 text-slate-300 hover:bg-white/5"
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        </div>

        {/* Budget */}
        <div className="space-y-2">
          <div className="text-[11px] text-slate-400">Budget Range</div>
          {meta ? (
            <>
              <div className="flex items-center gap-2 text-[11px]">
                <span className="text-slate-500">Min</span>
                <input
                  type="number"
                  className="flex-1 bg-black/40 border border-white/10 rounded-lg px-2 py-1 text-[11px] outline-none"
                  value={budgetMin ?? meta.value_min}
                  onChange={(e) => setBudgetMin(Number(e.target.value))}
                />
              </div>
              <div className="flex items-center gap-2 text-[11px]">
                <span className="text-slate-500">Max</span>
                <input
                  type="number"
                  className="flex-1 bg-black/40 border border-white/10 rounded-lg px-2 py-1 text-[11px] outline-none"
                  value={budgetMax ?? meta.value_max}
                  onChange={(e) => setBudgetMax(Number(e.target.value))}
                />
              </div>
              <button
                onClick={loadPlayers}
                className="mt-1 w-full px-3 py-1.5 rounded-lg bg-sky-500 hover:bg-sky-400 text-[11px] font-medium"
              >
                Apply Budget Filter
              </button>
            </>
          ) : (
            <div className="text-[11px] text-slate-500">
              Loading budget range…
            </div>
          )}
        </div>

        <div className="pt-2 border-t border-white/10 text-[11px] text-slate-400">
          <div>• Green dots = undervalued</div>
          <div>• Red dots = overvalued</div>
          <div>• Blue dots = fair value</div>
        </div>
      </div>

      {/* Chart + table */}
      <div className="lg:col-span-2 space-y-4">
        <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5 shadow-xl h-80">
          <div className="text-xs uppercase text-slate-400 mb-2">
            Value vs Performance
          </div>
          {loading ? (
            <div className="flex items-center justify-center h-full">
              <div className="w-8 h-8 border-2 border-sky-500 border-t-transparent rounded-full animate-spin" />
            </div>
          ) : error ? (
            <div className="text-sm text-red-400">{error}</div>
          ) : filteredPlayers.length === 0 ? (
            <div className="text-sm text-slate-400">
              No players in this filter.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis
                  type="number"
                  dataKey="value"
                  name="Value"
                  tick={{ fontSize: 10, fill: "#94a3b8" }}
                />
                <YAxis
                  type="number"
                  dataKey="performance_score"
                  name="Performance"
                  tick={{ fontSize: 10, fill: "#94a3b8" }}
                />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  contentStyle={{
                    backgroundColor: "#020617",
                    border: "1px solid rgba(148, 163, 184, 0.4)",
                    fontSize: 11,
                  }}
                  formatter={(value, name) => {
                    if (name === "value") return [`${value}`, "Value"];
                    if (name === "performance_score")
                      return [`${(value as number).toFixed(1)}`, "Performance"];
                    return [value, name];
                  }}
                  labelFormatter={(_, payload) => {
                    const p = payload && payload[0]?.payload as PlayerEval;
                    return p
                      ? `${p.name} (${p.position}, ${p.age ?? "?"} yrs)`
                      : "";
                  }}
                />
                <Legend verticalAlign="top" height={20} />
                <Scatter name="Undervalued" data={undervalued} fill="#22c55e" />
                <Scatter name="Fair" data={fair} fill="#38bdf8" />
                <Scatter name="Overvalued" data={overvalued} fill="#ef4444" />
              </ScatterChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4 shadow-xl max-h-64 overflow-auto">
          <div className="text-xs uppercase text-slate-400 mb-2">
            Players (sorted by value efficiency)
          </div>
          <table className="w-full text-[11px] text-slate-200">
            <thead className="text-slate-400">
              <tr>
                <th className="py-1 text-left">Player</th>
                <th className="py-1 text-left">Pos</th>
                <th className="py-1 text-right">Age</th>
                <th className="py-1 text-right">Min</th>
                <th className="py-1 text-right">G</th>
                <th className="py-1 text-right">xG</th>
                <th className="py-1 text-right">Value</th>
                <th className="py-1 text-right">Perf</th>
                <th className="py-1 text-right">Eff</th>
                <th className="py-1 text-right">Tag</th>
              </tr>
            </thead>
            <tbody>
              {filteredPlayers
                .slice()
                .sort((a, b) => b.value_efficiency - a.value_efficiency)
                .map((p) => (
                  <tr key={p.name}>
                    <td className="py-1">{p.name}</td>
                    <td className="py-1">{p.position}</td>
                    <td className="py-1 text-right">{p.age ?? ""}</td>
                    <td className="py-1 text-right">{p.minutes ?? ""}</td>
                    <td className="py-1 text-right">{p.goals ?? ""}</td>
                    <td className="py-1 text-right">{p.xg ?? ""}</td>
                    <td className="py-1 text-right">{p.value.toFixed(1)}</td>
                    <td className="py-1 text-right">
                      {p.performance_score.toFixed(1)}
                    </td>
                    <td className="py-1 text-right">
                      {p.value_efficiency.toFixed(3)}
                    </td>
                    <td className="py-1 text-right">
                      {p.valuation_flag === "undervalued" && (
                        <span className="text-emerald-400">Under</span>
                      )}
                      {p.valuation_flag === "overvalued" && (
                        <span className="text-red-400">Over</span>
                      )}
                      {p.valuation_flag === "fair" && (
                        <span className="text-slate-400">Fair</span>
                      )}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
