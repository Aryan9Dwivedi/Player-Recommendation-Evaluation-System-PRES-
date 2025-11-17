from __future__ import annotations

from typing import Dict, Any
import json
import hashlib
from functools import lru_cache

from app.llm.client import get_openai_client, get_default_model


def _hash_payload(analysis_json: Dict[str, Any], stats: Dict[str, Any]) -> str:
    """
    Stable hash of the structured input so identical analyses
    re-use the same LLM output via the cache.
    """
    blob = json.dumps(
        {"analysis": analysis_json, "stats": stats},
        sort_keys=True,
        default=str,  # just in case there are non-JSON-native types
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


@lru_cache(maxsize=64)
def _cached_llm_report(payload_hash: str, system_prompt: str, user_content: str) -> str:
    """
    LRU-cached wrapper around the actual LLM call.
    Cache key is the payload_hash + prompts.
    """
    client = get_openai_client()
    model = get_default_model()

    completion = client.chat.completions.create(
        model=model,
        temperature=0.35,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    )

    text = completion.choices[0].message.content or ""
    return text


def generate_report(analysis_json: Dict[str, Any], stats: Dict[str, Any]) -> str:
    """
    Generate a human-readable team report, combining:
      - data-driven issues & strengths,
      - user_needs (coach / scout concerns),
      - style_profile,
      - player_context (age profile, core spine, top scorers),
      - key stats.

    Now uses a small LRU cache so repeated calls with the same
    analysis_json + stats avoid paying for a fresh LLM call.
    """
    team_meta = analysis_json.get("team_metadata", {})
    team_name = team_meta.get("team_name", "Unknown Team")
    league = team_meta.get("league", "Unknown League")

    team_issues = analysis_json.get("team_issues", [])
    team_strengths = analysis_json.get("team_strengths", [])
    user_needs = analysis_json.get("user_needs", [])
    style_profile = analysis_json.get("style_profile", {})
    player_context = analysis_json.get("player_context", {})

    fallback_text = (
        f"Team Analysis Report for {team_name}.\n"
        f"(LLM report generation failed, but structured data is present.)"
    )

    try:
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

        # Hash of input so identical analyses map to same cache entry
        payload_hash = _hash_payload(analysis_json, stats)

        text = _cached_llm_report(payload_hash, system_prompt, user_content)
        text = (text or "").strip()
        return text or fallback_text

    except Exception:
        return fallback_text
