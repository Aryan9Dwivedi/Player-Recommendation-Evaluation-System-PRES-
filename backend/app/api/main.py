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
    load_mls_master,
)
from app.analysis_engine.diagnostics import compute_team_diagnostics
from app.analysis_engine.team_profiles import compute_team_style_profile
from app.analysis_engine.analysis_json import build_analysis_json
from app.llm.interpret_needs import interpret_user_needs
from app.llm.generate_report import generate_report
from app.player_eval import compute_player_evals
from app.recommender import recommend_players


app = FastAPI(
    title="MLS Team Analysis Engine",
    description="Issue analysis engine for Chicago Fire / MLS teams.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"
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


print("[STARTUP] Loading FBref data...")
fbref_data = load_fbref_team_data()
print("[STARTUP] FBref data loaded")

print("[STARTUP] Building team features...")
team_features = build_team_feature_matrix(fbref_data)
print("[STARTUP] Team features built")

print("[STARTUP] Loading MLS Master...")
mls_master_df = load_mls_master()
print("[STARTUP] MLS Master loaded")


def summarize_team_players(team_name: str) -> Dict[str, Any]:
    """Build a simple player-level summary for diagnostics."""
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

    if col_age:
        avg_age = float(df[col_age].mean())
    else:
        avg_age = None

    if col_min:
        total_minutes = float(df[col_min].sum())
    else:
        total_minutes = None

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
    print("\n" + "="*80)
    print(f"[ANALYZE] START - Team: {req.team}, User Text: {req.user_text}")
    print("="*80)
    
    try:
        # STEP 1: Core diagnostics
        print("\n[STEP 1] Computing team diagnostics...")
        try:
            diagnostics = compute_team_diagnostics(fbref_data, req.team)
            print(f"[STEP 1] ✓ Diagnostics complete. Keys: {list(diagnostics.keys())}")
        except Exception as e:
            print(f"[STEP 1] ✗ FAILED: {str(e)}")
            raise

        # STEP 1b: Player summary
        print("\n[STEP 1B] Computing player summary...")
        try:
            player_summary = summarize_team_players(req.team)
            print(f"[STEP 1B] ✓ Player summary complete")
        except Exception as e:
            print(f"[STEP 1B] ✗ FAILED (non-critical): {str(e)}")
            player_summary = {}

        diagnostics["player_summary"] = player_summary

        # STEP 2: Style profile
        print("\n[STEP 2] Computing style profile...")
        try:
            style_profile = compute_team_style_profile(team_features, req.team)
            print(f"[STEP 2] ✓ Style profile complete")
        except Exception as e:
            print(f"[STEP 2] ✗ FAILED: {str(e)}")
            raise

        # STEP 3: User needs
        print("\n[STEP 3] Interpreting user needs...")
        try:
            user_needs: List[Dict[str, Any]] = interpret_user_needs(req.user_text or "")
            print(f"[STEP 3] ✓ Detected {len(user_needs)} user needs")
        except Exception as e:
            print(f"[STEP 3] ✗ FAILED: {str(e)}")
            raise

        # STEP 4: Build analysis JSON
        print("\n[STEP 4] Building analysis JSON...")
        try:
            analysis_json = build_analysis_json(
                team_name=req.team,
                diagnostics=diagnostics,
                user_needs=user_needs,
                league="MLS",
                style_profile=style_profile,
            )
            print(f"[STEP 4] ✓ Analysis JSON built")
        except Exception as e:
            print(f"[STEP 4] ✗ FAILED: {str(e)}")
            raise

        # STEP 5: Generate report
        print("\n[STEP 5] Generating LLM report...")
        try:
            stats = diagnostics.get("stats", {})
            print(f"[STEP 5] Calling generate_report(team_name={req.team}, analysis_json=..., stats=...)")
            report = generate_report(req.team, analysis_json, stats)
            print(f"[STEP 5] ✓ Report generated ({len(report)} chars)")
        except Exception as e:
            print(f"[STEP 5] ✗ FAILED: {str(e)}")
            print(f"[STEP 5] Report generation failed, using fallback")
            report = f"Report generation failed: {str(e)}"

        # STEP 6: Return response
        print("\n[STEP 6] Returning response...")
        response = AnalyzeResponse(
            stats=diagnostics.get("stats", {}),
            analysis_json=analysis_json,
            report=report,
        )
        print("[STEP 6] ✓ Response complete!")
        print("="*80)
        return response
    
    except Exception as e:
        print(f"\n[ERROR] Unhandled exception: {str(e)}")
        import traceback
        traceback.print_exc()
        print("="*80)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@app.post("/recommend", response_model=RecommendResponse)
def recommend(req: RecommendRequest) -> RecommendResponse:
    """Given recommendation_input from /analyze, return candidate players."""
    print(f"\n[RECOMMEND] Starting...")
    
    try:
        rec_dict = recommend_players(
            mls_players=mls_master_df,
            recommendation_input=req.recommendation_input,
            top_n=10,
        )

        print(f"[RECOMMEND] ✓ Returning {len(rec_dict.get('players', []))} recommendations")
        return RecommendResponse(
            area=rec_dict.get("area", "attack"),
            feature_cols=rec_dict.get("feature_cols", []),
            players=rec_dict.get("players", []),
        )
    
    except Exception as e:
        print(f"[RECOMMEND] ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/roster/{team_name}")
def get_roster(team_name: str) -> Dict[str, Any]:
    """Get team roster."""
    print(f"\n[ROSTER] Loading {team_name}...")
    
    if team_name != "Chicago Fire":
        raise HTTPException(status_code=404, detail="Roster not available for this team yet.")

    try:
        df = load_chicago_roster()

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

        if col_min:
            df = df.sort_values(col_min, ascending=False)

        players: List[PlayerSummary] = []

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

        print(f"[ROSTER] ✓ Loaded {len(players)} players")
        return {
            "team": team_name,
            "players": [p.model_dump() for p in players],
        }
    
    except Exception as e:
        print(f"[ROSTER] ✗ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/players/eval")
def players_eval(
    team: str = DEFAULT_TEAM,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> Dict[str, Any]:
    """Returns player evaluation data."""
    print(f"\n[EVAL] Computing for {team}...")
    
    try:
        return compute_player_evals(team=team, min_value=min_value, max_value=max_value)
    except Exception as e:
        print(f"[EVAL] ✗ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("startup")
async def startup():
    """Initialize on startup."""
    print("\n" + "="*80)
    print("PRES API STARTUP COMPLETE")
    print("="*80 + "\n")