export interface PlayerEval {
  name: string;
  team: string;
  position: string;
  pos_group: string;
  age: number | null;
  minutes: number | null;
  goals: number | null;
  assists: number | null;
  xg: number | null;
  xag: number | null;
  value: number;
  performance_score: number;
  value_efficiency: number;
  valuation_flag: "undervalued" | "overvalued" | "fair" | string;
}

export interface PlayerEvalResponse {
  players: PlayerEval[];
  meta: {
    team: string;
    value_min: number;
    value_max: number;
    perf_min: number;
    perf_max: number;
  } | null;
}

const BASE_URL = "http://127.0.0.1:8000";

export async function fetchPlayerEvals(
  team: string,
  minValue?: number,
  maxValue?: number
): Promise<PlayerEvalResponse> {
  const params = new URLSearchParams();
  params.set("team", team);
  if (minValue != null) params.set("min_value", String(minValue));
  if (maxValue != null) params.set("max_value", String(maxValue));

  const res = await fetch(`${BASE_URL}/players/eval?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch players: ${res.status}`);
  }
  return res.json();
}
