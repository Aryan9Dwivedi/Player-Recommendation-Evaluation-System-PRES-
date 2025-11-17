from __future__ import annotations

from typing import List, Dict, Any
import json

from app.llm.client import get_openai_client, get_default_model
from app.llm.semantic_cache import embed_text, get_user_needs_cache


def interpret_user_needs(user_text: str | None) -> List[Dict[str, Any]]:
    """
    Turn scout/coach free-text into a list of structured 'user_needs'.

    Now uses a semantic cache:
      1) Embed the user_text and look for a close match in memory.
      2) If similarity >= threshold -> reuse cached 'user_needs'.
      3) Else -> call LLM, parse, store in cache.
    """
    if not user_text or not user_text.strip():
        return []

    cleaned_text = user_text.strip()

    # ---------- 1) Try semantic cache ----------
    try:
        query_vec = embed_text(cleaned_text)
        cache = get_user_needs_cache()
        cached = cache.lookup(query_vec, min_sim=0.90)  # tweak threshold if needed
        if cached is not None:
            # Already structured, just return it
            return cached
    except Exception:
        # If embedding/cache fails, we silently fall back to normal LLM flow
        pass

    # ---------- 2) Fallback / fresh LLM call ----------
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
                        f"{cleaned_text}\n\n"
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

        # ---------- 3) Store in cache for future similar queries ----------
        try:
            # re-use query_vec if we computed it earlier, else recompute
            if "query_vec" not in locals() or query_vec is None:
                query_vec = embed_text(cleaned_text)
            cache = get_user_needs_cache()
            cache.add(query_vec, cleaned)
        except Exception:
            # cache failure should never break main functionality
            pass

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
