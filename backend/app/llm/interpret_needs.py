from __future__ import annotations

from typing import List, Dict, Any
import json

from app.llm.client import get_openai_client, get_default_model


def interpret_user_needs(user_text: str | None) -> List[Dict[str, Any]]:
    """
    Turn scout/coach free-text into a list of structured 'user_needs'.

    If user_text is empty, returns [].
    If the LLM call fails, falls back to a simple generic need.
    """
    if not user_text or not user_text.strip():
        return []

    try:
        client = get_openai_client()
        model = get_default_model()

        system_prompt = (
            "You are an assistant for a football analytics & recruitment tool.\n"
            "Your job is to read the scout's free-text description of problems and\n"
            "convert it into a JSON array of 'user_needs' objects.\n\n"
            "Each need must follow:\n"
            "{\n"
            '  \"type\": \"tactical_issue\" | \"squad_composition\" | \"contract_constraint\",\n'
            '  \"area\": \"attack\" | \"defense\" | \"possession\" | \"transition\" | \"goalkeeping\",\n'
            '  \"sub_area\": string,\n'
            '  \"priority\": \"low\" | \"medium\" | \"high\"\n'
            "}\n\n"
            "Rules:\n"
            "- Only output valid JSON (no comments, no extra text).\n"
            "- Wrap the array in an object with key 'user_needs'.\n"
            "- Use 'tactical_issue' when in doubt.\n"
            "- If not sure about priority, use 'medium'.\n"
        )

        completion = client.chat.completions.create(
            model=model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        "User text:\n"
                        f"{user_text}\n\n"
                        "Return a JSON object with a single key 'user_needs'."
                    ),
                },
            ],
        )

        raw_content = completion.choices[0].message.content
        data = json.loads(raw_content)
        needs = data.get("user_needs", [])
        if not isinstance(needs, list):
            return []

        cleaned: List[Dict[str, Any]] = []
        for n in needs:
            if not isinstance(n, dict):
                continue
            t = n.get("type", "tactical_issue")
            area = n.get("area", "attack")
            sub_area = n.get("sub_area", "general")
            priority = n.get("priority", "medium")
            cleaned.append(
                {
                    "type": str(t),
                    "area": str(area),
                    "sub_area": str(sub_area),
                    "priority": str(priority),
                    "source": "user_text",
                }
            )
        return cleaned

    except Exception:
        # Fallback: at least we record a generic concern
        return [
            {
                "type": "tactical_issue",
                "area": "attack",
                "sub_area": "general",
                "priority": "medium",
                "source": "user_text_fallback",
            }
        ]
