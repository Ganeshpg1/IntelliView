
"""LLM adapter supporting local Ollama and OpenAI-compatible cloud APIs."""
import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def _client_and_model():
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "90"))

    if provider == "ollama":
        base_url = os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434/v1"
        ).strip()
        model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip()

        client = OpenAI(
            base_url=base_url,
            api_key="ollama",
            timeout=timeout,
            max_retries=0,
        )
        return client, model

    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key or key == "your_api_key_here":
            raise RuntimeError(
                "OPENAI_API_KEY is missing. Set LLM_PROVIDER=ollama "
                "to use your local Ollama model."
            )

        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
        return OpenAI(
            api_key=key,
            timeout=timeout,
            max_retries=0,
        ), model

    raise RuntimeError(
        f"Unsupported LLM_PROVIDER '{provider}'. "
        "Choose 'ollama' or 'openai' in .env."
    )


def ask_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 900,
):
    """Call the configured LLM and parse a JSON object."""
    client, model = _client_and_model()
    start = time.perf_counter()

    print(f"[IntelliView] Sending request to {model}...")

    try:
        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        elapsed = time.perf_counter() - start
        print(f"[IntelliView] LLM response received in {elapsed:.1f}s")

    except Exception as exc:
        elapsed = time.perf_counter() - start
        print(f"[IntelliView] LLM request failed after {elapsed:.1f}s: {exc}")
        raise RuntimeError(
            f"LLM request failed after {elapsed:.1f} seconds: {exc}"
        ) from exc

    content = response.choices[0].message.content or "{}"

    try:
        result = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "The LLM returned invalid JSON. Check the model response "
            "in the Streamlit terminal."
        ) from exc

    if not isinstance(result, dict):
        raise RuntimeError("The LLM response was not a JSON object.")

    return result
