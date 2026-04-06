from __future__ import annotations

from config import get_settings
from logging_config import get_logger

log = get_logger("llm")

MOCK_RESPONSES: dict[str, str] = {
    "default": '{"result": "mock response"}',
}


async def llm_call(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.3,
    response_format: dict | None = None,
) -> str:
    settings = get_settings()

    if settings.mock_llm:
        log.info("mock_llm_call", system_prompt_len=len(system_prompt), user_prompt_len=len(user_prompt))
        return MOCK_RESPONSES.get("default", "{}")

    import litellm

    resolved_model = model or settings.llm_model
    # litellm uses provider/model format for non-OpenAI providers
    if settings.llm_provider == "anthropic" and not resolved_model.startswith("anthropic/"):
        resolved_model = f"anthropic/{resolved_model}"
    elif settings.llm_provider == "ollama" and not resolved_model.startswith("ollama/"):
        resolved_model = f"ollama/{resolved_model}"

    log.info("llm_call", model=resolved_model, temperature=temperature)

    kwargs: dict = {
        "model": resolved_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
    }
    if response_format:
        kwargs["response_format"] = response_format

    response = await litellm.acompletion(**kwargs)
    content = response.choices[0].message.content
    log.info("llm_response", length=len(content) if content else 0)
    return content or ""
