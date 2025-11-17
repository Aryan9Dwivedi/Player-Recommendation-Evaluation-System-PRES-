from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI

# Load variables from .env in backend root
load_dotenv()

_client: Optional[OpenAI] = None


def get_openai_client() -> OpenAI:
    """
    Returns a singleton OpenAI client.
    If the API key is missing, this will raise at first use.
    """
    global _client
    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. "
                "Set it in backend/.env before using LLM features."
            )
        _client = OpenAI(api_key=api_key)
    return _client


def get_default_model() -> str:
    """
    Default model for all LLM calls.
    Can be overridden with OPENAI_MODEL in .env.
    """
    return os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
