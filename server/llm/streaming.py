"""Streaming LLM adapter with safe pre-first-token fallback to non-streaming call_llm."""

from __future__ import annotations

from typing import Iterator

from server.llm.client import call_llm, normalize_model_for_openrouter


def _normalize_gemini_model(model_name: str) -> str:
    clean_model = (model_name or "").strip().lower()
    if "/" in clean_model:
        clean_model = clean_model.split("/")[-1]
    if any(old in clean_model for old in ("gemini-2.5", "gemini-2.0", "gemini-1.5", "gemini-1.0")) or not clean_model:
        return "gemini-3.7-flash"
    if not clean_model.startswith("gemini-3."):
        return "gemini-3.7-flash"
    return clean_model


def _stream_gemini(
    client,
    model_name: str,
    prompt: str,
    *,
    system_prompt: str = "",
    max_tokens: int = 2048,
    temperature: float = 0.2,
) -> Iterator[str]:
    clean_model = _normalize_gemini_model(model_name)
    cfg = None
    try:
        from google.genai import types

        cfg_kwargs = {"max_output_tokens": max_tokens, "temperature": temperature}
        if system_prompt:
            cfg_kwargs["system_instruction"] = system_prompt
        cfg = types.GenerateContentConfig(**cfg_kwargs)
    except Exception:
        cfg = None

    if cfg is not None:
        stream = client.models.generate_content_stream(model=clean_model, contents=prompt, config=cfg)
    else:
        contents = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt
        stream = client.models.generate_content_stream(model=clean_model, contents=contents)

    for chunk in stream:
        text = getattr(chunk, "text", None)
        if text:
            yield str(text)


def _stream_openai_compatible(
    client,
    model_name: str,
    prompt: str,
    *,
    system_prompt: str = "",
    max_tokens: int = 2048,
    temperature: float = 0.2,
    is_ollama: bool = False,
) -> Iterator[str]:
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    kwargs = {
        "model": model_name,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }
    if is_ollama:
        kwargs["extra_body"] = {"options": {"num_ctx": 8192, "temperature": temperature}}

    try:
        stream = client.chat.completions.create(**kwargs)
    except TypeError:
        kwargs.pop("extra_body", None)
        stream = client.chat.completions.create(**kwargs)

    for chunk in stream:
        choices = getattr(chunk, "choices", None) or []
        if not choices:
            continue
        delta = getattr(choices[0], "delta", None)
        content = getattr(delta, "content", None) if delta is not None else None
        if content:
            yield str(content)


def call_llm_stream(
    client,
    provider: str,
    model_name: str,
    prompt: str,
    *,
    system_prompt: str = "",
    max_tokens: int = 2048,
    temperature: float = 0.2,
) -> Iterator[str]:
    """Yield text deltas from Gemini or OpenAI-compatible providers with safe fallback.

    If streaming fails before any token is emitted, transparently falls back to call_llm().
    """
    if not client:
        return

    base_url_low = str(getattr(client, "base_url", "") or "").lower()
    is_openrouter = (provider == "OpenRouter") or ("openrouter.ai" in base_url_low)
    is_ollama = ("ollama" in (provider or "").lower()) or ("11434" in base_url_low)
    eff_model = normalize_model_for_openrouter(model_name) if is_openrouter else model_name
    is_gemini = (provider == "Gemini (Google)") and (not is_openrouter)

    yielded_any = False
    try:
        if is_gemini and hasattr(client, "models") and hasattr(client.models, "generate_content_stream"):
            gen = _stream_gemini(
                client,
                eff_model,
                prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        elif hasattr(client, "chat") and hasattr(client.chat, "completions"):
            gen = _stream_openai_compatible(
                client,
                eff_model,
                prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                is_ollama=is_ollama,
            )
        else:
            raise RuntimeError("Provider client does not support streaming")

        for delta in gen:
            if delta:
                yielded_any = True
                yield delta
    except Exception:
        if not yielded_any:
            merged_prompt = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt
            text, _err = call_llm(
                client,
                provider,
                eff_model,
                merged_prompt,
                max_tokens=max_tokens,
            )
            if text:
                yield text
        return
