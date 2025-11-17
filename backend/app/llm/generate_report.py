from __future__ import annotations

from typing import Dict, Any
import json

from app.llm.client import get_openai_client, get_default_model


def generate_report(analysis_json: Dict[str, Any], stats: Dict[str, Any]) -> str:
    """
    Generate a human-readable team report, combining:
      - data-driven issues & strengths,
      - user_needs (coach / scout concerns),
      - style_profile,
      - player_context (age profile, core spine, top scorers),
      - key stats.
    """
    team_meta = analysis_json.get("team_metadata", {})
    team_name = team_meta.get("team_name", "Unknown Team")
    league = team_meta.get("league", "Unknown League")

    team_issues = analysis_json.get("team_issues", [])
    team_strengths = analysis_json.get("team_strengths", [])
    user_needs = analysis_json.get("user_needs", [])
    style_profile = analysis_json.get("style_profile", {})
    player_context = analysis_json.get("player_context", {})

    try:
        client = get_openai_client()
        model = get_default_model()

        system_prompt = (
            "You are a professional football performance analyst.\n"
            "You write short, sharp reports for coaches and scouts.\n\n"
            "Use the structured JSON objects provided (issues, strengths, user_needs, style_profile,\n"
            "player_context and stats). Your priorities are:\n"
            "1) Start from the coach's concerns in USER_NEEDS_JSON (especially priority='high').\n"
            "   Explain clearly where the data supports or contradicts these concerns.\n"
            "2) Summarise the main data-driven strengths and weaknesses.\n"
            "3) Describe the stylistic profile of the team in simple language.\n"
            "4) Use PLAYER_CONTEXT_JSON to comment on squad shape: reliance on top scorers,\n"
            "   age profile, and the core minutes 'spine'.\n\n"
            "Guidelines:\n"
            "- Be concrete but concise.\n"
            "- Use a few clear section headings and bullet points.\n"
            "- Do NOT invent new statistics; only refer to numbers or facts that appear in the JSON.\n"
            "- If coach concerns are NOT fully supported by data, say that explicitly.\n"
        )

        user_content = (
            f"Team: {team_name} ({league})\n\n"
            f"STYLE_PROFILE_JSON:\n{json.dumps(style_profile, indent=2)}\n\n"
            f"PLAYER_CONTEXT_JSON:\n{json.dumps(player_context, indent=2)}\n\n"
            f"TEAM_ISSUES_JSON:\n{json.dumps(team_issues, indent=2)}\n\n"
            f"TEAM_STRENGTHS_JSON:\n{json.dumps(team_strengths, indent=2)}\n\n"
            f"USER_NEEDS_JSON:\n{json.dumps(user_needs, indent=2)}\n\n"
            f"STATS_JSON:\n{json.dumps(stats, indent=2)}\n"
        )

        completion = client.chat.completions.create(
            model=model,
            temperature=0.35,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        )

        text = completion.choices[0].message.content
        return text.strip()

    except Exception:
        return (
            f"Team Analysis Report for {team_name}.\n"
            f"(LLM report generation failed, but structured data is present.)"
        )
