from typing import Dict, Any, List
from datetime import datetime


def build_analysis_json(
    team_name: str,
    diagnostics: Dict[str, Any],
    user_needs: List[Dict[str, Any]] | None = None,
    league: str = "MLS",
    style_profile: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    user_needs = user_needs or []
    style_profile = style_profile or {}

    team_issues = diagnostics.get("team_issues", [])
    team_strengths = diagnostics.get("team_strengths", [])
    player_context = diagnostics.get("player_context", {})

    # Stable input for recommender
    recommendation_input = {
        "team_name": team_name,
        "league": league,
        "team_issues": team_issues,
        "team_strengths": team_strengths,
        "user_needs": user_needs,
        "style_profile": style_profile,
        "player_context": player_context,
    }

    return {
        "team_metadata": {
            "team_name": team_name,
            "league": league,
            "time_window_matches": None,
            "last_updated": datetime.utcnow().isoformat() + "Z",
        },
        "team_issues": team_issues,
        "team_strengths": team_strengths,
        "user_needs": user_needs,
        "constraints": {
            "budget": None,
            # we treat the “core spine” as a soft roster constraint
            "roster": player_context.get("core_players"),
        },
        "style_profile": style_profile,
        "player_context": player_context,
        "recommendation_input": recommendation_input,
    }
