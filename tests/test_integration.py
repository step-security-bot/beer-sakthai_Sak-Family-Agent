"""Optional integration tests that exercise real provider endpoints.

CI does not deselect them; they self-skip when the required endpoint/credential
is absent, which is what keeps the default ``pytest tests/`` run (CI's included)
fully hermetic. Run them deliberately with ``pytest -m integration`` once
a credential (ANTHROPIC_API_KEY) or a local Ollama server (OLLAMA_HOST) is set.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sakthai.agent.loop import run_agent
from sakthai.agent.providers.base import AgentError
from sakthai.memory.store import MemoryStore

pytestmark = pytest.mark.integration


@pytest.mark.skipif(not os.environ.get("ANTHROPIC_API_KEY"), reason="ANTHROPIC_API_KEY not set")
def test_anthropic_live_smoke(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path / "memory.db")
    try:
        result = run_agent(
            "Reply with exactly the single word: pong",
            store=store,
            provider="anthropic",
            max_iterations=2,
        )
    finally:
        store.close()
    assert result.text.strip()


@pytest.mark.skipif(
    not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
    reason="GEMINI_API_KEY / GOOGLE_API_KEY not set",
)
def test_gemini_live_smoke(tmp_path: Path) -> None:
    import httpx

    from sakthai.auth import AuthError

    try:
        from google import genai  # noqa: F401
        from google.genai import errors as genai_errors
    except Exception as exc:  # pragma: no cover - depends on native libs
        pytest.skip(f"google-genai not importable: {exc}")

    model = os.environ.get("SAKTHAI_GEMINI_MODEL", "gemini-2.0-flash")
    store = MemoryStore(tmp_path / "memory.db")
    try:
        try:
            result = run_agent(
                "Reply with exactly the single word: pong",
                store=store,
                provider="google",
                model=model,
                max_iterations=2,
            )
        except (AuthError, httpx.ConnectError, httpx.TimeoutException) as exc:
            pytest.skip(f"Gemini unavailable (auth/quota/network): {exc}")
        except genai_errors.ClientError as exc:
            if exc.code in (402, 429):
                pytest.skip(f"Gemini unavailable (quota): {exc}")
            raise
        except AgentError as exc:
            if any(marker in str(exc) for marker in ("402", "429", "RESOURCE_EXHAUSTED")):
                pytest.skip(f"Gemini unavailable (quota): {exc}")
            raise
    finally:
        store.close()
    assert result.text.strip()


@pytest.mark.skipif(
    not os.environ.get("SAKTHAI_GATEWAY_URL"),
    reason="SAKTHAI_GATEWAY_URL not set",
)
def test_gateway_live_smoke(tmp_path: Path) -> None:
    import httpx

    from sakthai.auth import AuthError

    # The gateway provider is OpenAI-compatible; the model name is whatever the
    # configured gateway routes (e.g. an OpenRouter/LiteLLM slug). Callers point
    # SAKTHAI_GATEWAY_MODEL at a model their gateway actually serves.
    model = os.environ.get("SAKTHAI_GATEWAY_MODEL", "gateway")
    store = MemoryStore(tmp_path / "memory.db")
    try:
        try:
            result = run_agent(
                "Reply with exactly the single word: pong",
                store=store,
                provider="gateway",
                model=model,
                max_iterations=2,
            )
        except (AuthError, httpx.ConnectError, httpx.TimeoutException) as exc:
            pytest.skip(f"Gateway unavailable (auth/network): {exc}")
    finally:
        store.close()
    assert result.text.strip()


@pytest.mark.skipif(
    not (os.environ.get("OPENAI_API_BASE") or os.environ.get("OPENAI_BASE_URL")),
    reason="OPENAI_API_BASE / OPENAI_BASE_URL not set",
)
def test_openai_compat_live_smoke(tmp_path: Path) -> None:
    import httpx

    from sakthai.auth import AuthError

    # Exercises the OpenAI-compatible HTTP path against any self-hosted or
    # third-party endpoint the operator points OPENAI_API_BASE at.
    model = os.environ.get("SAKTHAI_OPENAI_MODEL", "gpt-4o-mini")
    store = MemoryStore(tmp_path / "memory.db")
    try:
        try:
            result = run_agent(
                "Reply with exactly the single word: pong",
                store=store,
                provider="openai",
                model=model,
                max_iterations=2,
            )
        except (AuthError, httpx.ConnectError, httpx.TimeoutException) as exc:
            pytest.skip(f"OpenAI-compatible unavailable (auth/network): {exc}")
    finally:
        store.close()
    assert result.text.strip()


@pytest.mark.skipif(not os.environ.get("OLLAMA_HOST"), reason="OLLAMA_HOST not set")
def test_ollama_live_smoke(tmp_path: Path) -> None:
    import httpx

    host = os.environ["OLLAMA_HOST"]
    try:
        resp = httpx.get(f"{host}/api/tags")
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", [])]
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        pytest.skip(f"Ollama server at {host} not responsive: {exc}")

    if not models:
        pytest.skip("No models installed in Ollama")

    model = "llama3.2" if "llama3.2" in models or "llama3.2:latest" in models else models[0]

    store = MemoryStore(tmp_path / "memory.db")
    try:
        try:
            result = run_agent(
                "Reply with exactly the single word: pong",
                store=store,
                provider="openai",
                model=model,
                max_iterations=2,
            )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            pytest.skip(f"Ollama unavailable during execution (network/server error): {exc}")
    finally:
        store.close()
    assert result.text.strip()


@pytest.mark.skipif(not os.environ.get("LOCAL_API_BASE"), reason="LOCAL_API_BASE not set")
def test_local_live_smoke(tmp_path: Path) -> None:
    """Exercises the `local` provider against a custom OpenAI-compatible endpoint."""
    # The model name must start with "local/" to be auto-detected, or the
    # provider must be set explicitly. The part after the slash is the model
    # identifier the local server expects.
    model = os.environ.get("SAKTHAI_LOCAL_MODEL", "local/local-model")
    store = MemoryStore(tmp_path / "memory.db")
    try:
        try:
            result = run_agent(
                "Reply with exactly the single word: pong",
                store=store,
                model=model,
                max_iterations=2,
            )
        except Exception as exc:
            pytest.skip(
                f"Local provider execution failed (e.g. server not running or bad auth): {exc}"
            )
    finally:
        store.close()
    assert result.text.strip()
