from typing import List, Dict


def interpret_user_needs(user_text: str | None) -> List[Dict]:
    """
    Stub implementation: convert user text into rough structured needs.
    Later we will replace with a proper OpenAI call.
    """
    if not user_text or not user_text.strip():
        return []

    text = user_text.lower()
    needs: List[Dict] = []

    if "counter" in text or "transition" in text:
        needs.append(
            {
                "type": "tactical_issue",
                "area": "defense",
                "sub_area": "transition_defense",
                "priority": "high",
                "source": "user_text",
            }
        )
    if "striker" in text or "forward" in text or "finishing" in text:
        needs.append(
            {
                "type": "tactical_issue",
                "area": "attack",
                "sub_area": "finishing",
                "priority": "medium",
                "source": "user_text",
            }
        )

    return needs
