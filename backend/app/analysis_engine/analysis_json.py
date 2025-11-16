from typing import Dict, Any, List
from datetime import datetime


def build_analysis_json(
    team_name: str,
    diagnostics: Dict[str, Any],
    user_needs: List[Dict[str, Any]] | None = None,
    league: str = "MLS",
) -> Dict[str, Any]:
    user_needs = user_needs or []

    return {
        "team_metadata": {
            "team_name": team_name,
            "league": league,
            "time_window_matches": None,
            "last_updated": datetime.utcnow().isoformat() + "Z",
        },
        "team_issues": diagnostics.get("team_issues", []),
        "team_strengths": diagnostics.get("team_strengths", []),
        "user_needs": user_needs,
        "constraints": {
            "budget": None,
            "roster": None,
        },
    }
