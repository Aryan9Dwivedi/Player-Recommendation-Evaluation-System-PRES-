// src/api/recommend.ts

export interface RecommendationPlayer {
  name: string;
  squad?: string | null;
  position?: string | null;
  age?: number | null;
  minutes?: number | null;
  market_value?: number | null;
  rec_score?: number | null;
  key_metrics?: Record<string, number>;
}

export interface RecommendationResponse {
  area: string;
  feature_cols: string[];
  players: RecommendationPlayer[];
  note?: string;
}

/**
 * Fetch player recommendations from the backend.
 * Sends team name and recommendation context (from /analyze endpoint)
 */
export async function fetchRecommendations(
  team: string | undefined,
  recommendationInput: any
): Promise<RecommendationResponse> {
  const res = await fetch("http://127.0.0.1:8000/recommend", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      accept: "application/json",
    },
    body: JSON.stringify({
      team: team ?? "Chicago Fire",
      recommendation_input: recommendationInput,
    }),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(
      `Recommendation request failed: ${res.status} ${res.statusText} – ${text}`
    );
  }

  return (await res.json()) as RecommendationResponse;
}