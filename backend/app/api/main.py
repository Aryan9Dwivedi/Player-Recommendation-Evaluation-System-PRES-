from typing import Optional, Dict, Any, List

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import DEFAULT_TEAM
from app.analysis_engine.loader import (
    load_fbref_team_data,
    build_team_feature_matrix,
    load_chicago_roster,
    load_mls_master,  # NEW
)
from app.analysis_engine.diagnostics import compute_team_diagnostics
from app.analysis_engine.team_profiles import compute_team_style_profile
from app.analysis_engine.analysis_json import build_analysis_json
from app.llm.interpret_needs import interpret_user_needs
from app.llm.generate_report import generate_report
from app.player_eval import compute_player_evals
from app.recommender import recommend_players  # NEW


# 1) Create the app
app = FastAPI(
    title="MLS Team Analysis Engine",
    description="Issue analysis engine for Chicago Fire / MLS teams.",
    version="0.1.0",
)

# 2) Add CORS so frontend (localhost:5173) can call it
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    team: str = DEFAULT_TEAM
    user_text: Optional[str] = None


class AnalyzeResponse(BaseModel):
    stats: Dict[str, Any]
    analysis_json: Dict[str, Any]
    report: str


class PlayerSummary(BaseModel):
    name: str
    position: Optional[str] = None
    minutes: Optional[float] = None
    age: Optional[float] = None
    goals: Optional[float] = None
    xg: Optional[float] = None


class RecommendRequest(BaseModel):
    team: str = DEFAULT_TEAM
    recommendation_input: Dict[str, Any]


class RecommendResponse(BaseModel):
    area: str
    feature_cols: List[str]
    players: List[Dict[str, Any]]


# 3) Load data once at startup
fbref_data = load_fbref_team_data()
team_features = build_team_feature_matrix(fbref_data)
mls_master_df = load_mls_master()  # NEW


def summarize_team_players(team_name: str) -> Dict[str, Any]:
    """
    Build a simple player-level summary for diagnostics.

    For now we only support Chicago Fire via the roster file.
    """
    summary: Dict[str, Any] = {}
    if team_name != "Chicago Fire":
        return summary

    df = load_chicago_roster()

    def pick_col(candidates: List[str]) -> Optional[str]:
        for c in candidates:
            if c in df.columns:
                return c
        return None

    col_name = pick_col(["Player", "Name"])
    col_pos = pick_col(["Pos", "Position"])
    col_age = pick_col(["Age"])
    col_min = pick_col(["Min", "Minutes"])
    col_gls = pick_col(["Gls", "Goals"])
    col_xg = pick_col(["xG", "xG_total", "xG.1"])

    if col_min:
        df = df.sort_values(col_min, ascending=False)

    # Overview numbers
    if col_age:
        avg_age = float(df[col_age].mean())
    else:
        avg_age = None

    if col_min:
        total_minutes = float(df[col_min].sum())
    else:
        total_minutes = None

    # Top scorer and top xG
    top_scorer = None
    top_scorer_goals = None
    if col_gls and col_name:
        top_row = df.sort_values(col_gls, ascending=False).iloc[0]
        top_scorer = str(top_row[col_name])
        top_scorer_goals = float(top_row[col_gls] or 0)

    top_xg_player = None
    top_xg = None
    if col_xg and col_name:
        top_row_xg = df.sort_values(col_xg, ascending=False).iloc[0]
        top_xg_player = str(top_row_xg[col_name])
        top_xg = float(top_row_xg[col_xg] or 0)

    key_players = []
    # top 8 by minutes (or all if fewer)
    for _, row in df.head(8).iterrows():
        key_players.append(
            {
                "name": str(row[col_name]) if col_name else "",
                "position": str(row[col_pos]) if col_pos and not pd.isna(row[col_pos]) else None,
                "age": float(row[col_age]) if col_age and not pd.isna(row[col_age]) else None,
                "minutes": float(row[col_min]) if col_min and not pd.isna(row[col_min]) else None,
                "goals": float(row[col_gls]) if col_gls and not pd.isna(row[col_gls]) else None,
                "xg": float(row[col_xg]) if col_xg and not pd.isna(row[col_xg]) else None,
            }
        )

    summary["overview"] = {
        "avg_age": avg_age,
        "total_minutes": total_minutes,
        "top_scorer": top_scorer,
        "top_scorer_goals": top_scorer_goals,
        "top_xg_player": top_xg_player,
        "top_xg": top_xg,
    }
    summary["key_players"] = key_players

    return summary


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    # 1) Core diagnostics: what does data say about strengths/weaknesses?
    diagnostics = compute_team_diagnostics(fbref_data, req.team)

    # 1b) Player-level summary from Chicago Fire roster (for now)
    try:
        player_summary = summarize_team_players(req.team)
    except Exception as e:
        print("player_summary error:", e)
        player_summary = {}

    diagnostics["player_summary"] = player_summary

    # 2) Style profile (cluster + PCA) using the precomputed feature matrix
    style_profile = compute_team_style_profile(team_features, req.team)

    # 3) User needs: ...
    user_needs: List[Dict[str, Any]] = interpret_user_needs(req.user_text or "")

    # 4) Build ANALYSIS JSON (includes recommendation_input)
    analysis_json = build_analysis_json(
        team_name=req.team,
        diagnostics=diagnostics,
        user_needs=user_needs,
        league="MLS",
        style_profile=style_profile,
    )

    # 5) LLM-generated report
    report = generate_report(analysis_json, diagnostics["stats"])

    # 6) Return everything for frontend + recommender
    return AnalyzeResponse(
        stats=diagnostics["stats"],
        analysis_json=analysis_json,
        report=report,
    )


@app.post("/recommend", response_model=RecommendResponse)
def recommend(req: RecommendRequest) -> RecommendResponse:
    """
    Given the recommendation_input blob from /analyze, return candidate players.

    Uses:
      - user_needs (area + priority),
      - team_issues / strengths,
      - MLS_Master player-level data (features),
      - and an ML scoring layer (standardization + linear weights).
    """
    rec_dict = recommend_players(
        mls_players=mls_master_df,
        recommendation_input=req.recommendation_input,
        top_n=10,
    )

    return RecommendResponse(
        area=rec_dict.get("area", "attack"),
        feature_cols=rec_dict.get("feature_cols", []),
        players=rec_dict.get("players", []),
    )


@app.get("/roster/{team_name}")
def get_roster(team_name: str) -> Dict[str, Any]:
    """
    Simple roster endpoint. For now we only support Chicago Fire.
    Returns all players for that team, sorted by minutes desc.
    """
    if team_name != "Chicago Fire":
        raise HTTPException(status_code=404, detail="Roster not available for this team yet.")

    df = load_chicago_roster()

    # Helper to choose a column name from candidates
    def pick_col(candidates: List[str]) -> Optional[str]:
        for c in candidates:
            if c in df.columns:
                return c
        return None

    col_name = pick_col(["Player", "Name"])
    if col_name is None:
        raise HTTPException(status_code=500, detail="Could not find player name column in roster file.")

    col_pos = pick_col(["Pos", "Position"])
    col_age = pick_col(["Age"])
    col_min = pick_col(["Min", "Minutes"])
    col_gls = pick_col(["Gls", "Goals"])
    col_xg = pick_col(["xG", "xG_total", "xG.1"])

    # Sort by minutes desc if available
    if col_min:
        df = df.sort_values(col_min, ascending=False)

    players: List[PlayerSummary] = []

    # NO head(12) → send everyone (frontend will scroll)
    for _, row in df.iterrows():
        players.append(
            PlayerSummary(
                name=str(row[col_name]),
                position=str(row[col_pos]) if col_pos and not pd.isna(row[col_pos]) else None,
                minutes=float(row[col_min]) if col_min and not pd.isna(row[col_min]) else None,
                age=float(row[col_age]) if col_age and not pd.isna(row[col_age]) else None,
                goals=float(row[col_gls]) if col_gls and not pd.isna(row[col_gls]) else None,
                xg=float(row[col_xg]) if col_xg and not pd.isna(row[col_xg]) else None,
            )
        )

    return {
        "team": team_name,
        "players": [p.model_dump() for p in players],
    }


@app.get("/players/eval")
def players_eval(
    team: str = DEFAULT_TEAM,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Returns:
      {
        'players': [...],
        'meta': { value_min, value_max, perf_min, perf_max, team }
      }
    """
    return compute_player_evals(team=team, min_value=min_value, max_value=max_value)
