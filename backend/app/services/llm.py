from openai import AsyncOpenAI
from app.config import get_settings


def get_llm_client() -> AsyncOpenAI:
    settings = get_settings()
    # OpenRouter requires HTTP-Referer and X-Title headers.
    # These are ignored by standard OpenAI / other providers, so safe to always send.
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        default_headers={
            "HTTP-Referer": settings.openrouter_referer,
            "X-Title": settings.openrouter_title,
        },
    )


async def chat_completion(messages: list[dict], temperature: float = 0.2) -> str:
    settings = get_settings()
    client = get_llm_client()
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=messages,
        temperature=temperature,
        timeout=120,
    )
    return response.choices[0].message.content or ""
