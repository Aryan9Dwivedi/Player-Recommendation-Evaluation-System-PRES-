from __future__ import annotations

import json
from typing import Optional

from app.llm.client import get_openai_client, get_default_model

TACTICAL_AREAS = {
    "attack": ["goal", "finish", "score", "striker", "forward", "offensive", "shooting", "clinical"],
    "defense": ["defend", "concede", "clean sheet", "defensive", "backline", "defender", "cb", "rb", "lb", "protect", "stop goals", "errors", "conceding"],
    "possession": ["possession", "control", "pass", "ball retention", "technical", "passing"],
    "creation": ["chance", "assist", "create", "creativity", "playmaking", "midfield"]
}


def interpret_user_needs(user_text: str) -> dict:
    """
    Parse user text to extract structured tactical needs.
    Supports: attack, defense, possession, creation
    """
    
    if not user_text or not user_text.strip():
        return {
            "user_needs": [],
            "tactical_areas": [],
        }
    
    print("[INTERPRET] Input: " + user_text)
    
    user_lower = user_text.lower()
    detected_areas = []
    
    # STEP 1: Keyword detection (IMPROVED FOR DEFENSE)
    for area in TACTICAL_AREAS:
        keywords = TACTICAL_AREAS[area]
        for keyword in keywords:
            if keyword in user_lower:
                detected_areas.append(area)
                print("[INTERPRET] Found '" + keyword + "' -> " + area)
                break
    
    detected_areas = list(set(detected_areas))
    
    # STEP 2: If no keywords, try LLM
    if not detected_areas:
        print("[INTERPRET] No keywords, trying LLM")
        llm_areas = _llm_detect_areas(user_text)
        detected_areas = llm_areas if llm_areas else ["attack"]
    
    print("[INTERPRET] Detected areas: " + str(detected_areas))
    
    # STEP 3: Parse into structured needs
    user_needs = _llm_parse_needs(user_text, detected_areas)
    
    return {
        "user_needs": user_needs,
        "tactical_areas": detected_areas,
    }


def _llm_detect_areas(user_text: str) -> list:
    """Use LLM to detect tactical areas if keywords don't match."""
    try:
        client = get_openai_client()
        model = get_default_model()
        
        prompt = "Analyze this football concern and identify the tactical area(s):\n\n"
        prompt += '"' + user_text + '"\n\n'
        prompt += "Respond with ONLY JSON: {\"areas\": [\"area1\", \"area2\"]}\n"
        prompt += "Choose from: attack, defense, possession, creation\n"
        prompt += "If about defending/stopping goals/conceding -> defense\n"
        prompt += "If about scoring/finishing -> attack\n"
        prompt += "Response:"
        
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=50,
            timeout=5
        )
        
        result_text = response.choices[0].message.content.strip()
        parsed = json.loads(result_text)
        areas = parsed.get("areas", [])
        print("[INTERPRET] LLM detected: " + str(areas))
        return areas
    
    except Exception as e:
        print("[INTERPRET] LLM detection failed: " + str(e))
        return []


def _llm_parse_needs(user_text: str, detected_areas: list) -> list:
    """
    Use LLM to parse user text into structured needs.
    IMPROVED: Better prompting for defensive scenarios.
    """
    try:
        client = get_openai_client()
        model = get_default_model()
        
        areas_str = ", ".join(detected_areas) if detected_areas else "attack"
        
        prompt = "Parse this coaching concern into tactical needs:\n\n"
        prompt += "Input: \"" + user_text + "\"\n"
        prompt += "Areas: " + areas_str + "\n\n"
        prompt += "Respond with ONLY a JSON array. Each item has:\n"
        prompt += "- type: \"tactical_issue\" or \"player_type\"\n"
        prompt += "- area: attack/defense/possession/creation\n"
        prompt += "- priority: high/medium/low\n"
        prompt += "- description: brief text\n"
        prompt += "- sub_area: specific detail\n\n"
        prompt += "IMPORTANT: If defending/conceding/defensive -> area must be 'defense'\n"
        prompt += "Example:\n"
        prompt += "[\n"
        prompt += "  {\n"
        prompt += '    "type": "tactical_issue",\n'
        prompt += '    "area": "defense",\n'
        prompt += '    "priority": "high",\n'
        prompt += '    "description": "Team concedes late goals",\n'
        prompt += '    "sub_area": "late-game defending"\n'
        prompt += "  }\n"
        prompt += "]\n\n"
        prompt += "Response:"
        
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
            timeout=5
        )
        
        result_text = response.choices[0].message.content.strip()
        
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
            result_text = result_text.strip()
        
        parsed = json.loads(result_text)
        
        if isinstance(parsed, list):
            valid_needs = []
            for need in parsed:
                if isinstance(need, dict) and "area" in need and "type" in need:
                    if need["area"] not in ["attack", "defense", "possession", "creation"]:
                        need["area"] = detected_areas[0] if detected_areas else "attack"
                    valid_needs.append(need)
            return valid_needs if valid_needs else _default_needs(detected_areas)
        else:
            return _default_needs(detected_areas)
    
    except Exception as e:
        print("[INTERPRET] LLM parse failed: " + str(e))
        return _default_needs(detected_areas)


def _default_needs(areas: list) -> list:
    """Fallback structured needs if LLM fails."""
    area = areas[0] if areas else "attack"
    
    defaults = {
        "attack": [
            {
                "type": "tactical_issue",
                "area": "attack",
                "priority": "high",
                "description": "Team needs to improve offensive output",
                "sub_area": "finishing"
            }
        ],
        "defense": [
            {
                "type": "tactical_issue",
                "area": "defense",
                "priority": "high",
                "description": "Team needs defensive reinforcement",
                "sub_area": "defensive stability"
            }
        ],
        "possession": [
            {
                "type": "tactical_issue",
                "area": "possession",
                "priority": "medium",
                "description": "Team needs better ball control",
                "sub_area": "possession percentage"
            }
        ],
        "creation": [
            {
                "type": "tactical_issue",
                "area": "creation",
                "priority": "medium",
                "description": "Team needs better chance creation",
                "sub_area": "midfield creativity"
            }
        ]
    }
    
    return defaults.get(area, defaults["attack"])