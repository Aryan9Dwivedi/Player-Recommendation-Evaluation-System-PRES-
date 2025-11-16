from typing import Optional, Dict, Any, List

from fastapi import FastAPI
from pydantic import BaseModel

from app.config import DEFAULT_TEAM
from app.analysis_engine.loader import load_fbref_team_data
from app.analysis_engine.diagnostics import compute_team_diagnostics
from app.analysis_engine.analysis_json import build_analysis_json
from app.llm.interpret_needs import interpret_user_needs
from app.llm.generate_report import generate_report

app = FastAPI(
    title="MLS Team Analysis Engine",
    description="Issue analysis engine for Chicago Fire / MLS teams.",
    version="0.1.0",
)


class AnalyzeRequest(BaseModel):
    team: str = DEFAULT_TEAM
    user_text: Optional[str] = None


class AnalyzeResponse(BaseModel):
    stats: Dict[str, Any]
    analysis_json: Dict[str, Any]
    report: str


# Load FBref data once when the app starts
fbref_data = load_fbref_team_data()


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    user_needs: List[Dict[str, Any]] = interpret_user_needs(req.user_text)
    diagnostics = compute_team_diagnostics(fbref_data, req.team)
    analysis_json = build_analysis_json(req.team, diagnostics, user_needs)
    report = generate_report(analysis_json, diagnostics["stats"])

    return AnalyzeResponse(
        stats=diagnostics["stats"],
        analysis_json=analysis_json,
        report=report,
    )
