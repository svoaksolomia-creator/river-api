"""Мовна модель через OpenRouter (OpenAI-сумісний API)."""

import os

from langchain_openai import ChatOpenAI

OPENROUTER_URL = "https://openrouter.ai/api/v1"


class MissingApiKeyError(RuntimeError):
    pass


def make_llm() -> ChatOpenAI:
    # Ключ — лише зі змінної оточення (файл .env не потрапляє в git)
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise MissingApiKeyError(
            "Не задано OPENROUTER_API_KEY. Створіть у корені проєкту файл .env з рядком\n"
            "OPENROUTER_API_KEY=sk-or-v1-...  (ключ з https://openrouter.ai/settings/keys)"
        )
    return ChatOpenAI(
        model=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
        base_url=OPENROUTER_URL,
        api_key=api_key,  # type: ignore[arg-type]
        temperature=0.2,
        timeout=90,
        max_retries=2,
    )
