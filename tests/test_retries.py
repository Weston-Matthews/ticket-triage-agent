# tests/test_retries.py
# Retry behavior with a mocked model. No live API calls.

from __future__ import annotations

import json

import httpx
import pytest
from google.genai.errors import ClientError, ServerError
from pydantic import ValidationError

import classifier
from schemas import Classification


def _classification(**overrides) -> Classification:
    data = {
        "category": "billing",
        "category_confidence": 0.9,
        "urgency": "low",
        "urgency_confidence": 0.8,
        "is_bug": False,
        "is_bug_confidence": 0.95,
        "rationale": "The customer is asking about a charge.",
    }
    data.update(overrides)
    return Classification(**data)


def _valid_json(**overrides) -> str:
    return _classification(**overrides).model_dump_json()


def _client_error(code: int, status: str, message: str) -> ClientError:
    return ClientError(code, {"status": status, "message": message})


def _server_error(code: int, status: str, message: str) -> ServerError:
    return ServerError(code, {"status": status, "message": message})


@pytest.mark.parametrize(
    "exc",
    [
        _client_error(429, "RESOURCE_EXHAUSTED", "rate limit"),
        _server_error(500, "INTERNAL", "oops"),
        _server_error(503, "UNAVAILABLE", "busy"),
        TimeoutError("timed out"),
        ConnectionError("connection reset"),
        httpx.ConnectError("failed to connect"),
        httpx.ReadTimeout("read timed out"),
    ],
)
def test_is_transient_error_true(exc):
    assert classifier.is_transient_error(exc) is True


@pytest.mark.parametrize(
    "exc",
    [
        _client_error(400, "INVALID_ARGUMENT", "bad request"),
        _client_error(401, "UNAUTHENTICATED", "invalid api key"),
        _client_error(403, "PERMISSION_DENIED", "forbidden"),
        _client_error(404, "NOT_FOUND", "missing"),
        ValueError("not an api error"),
    ],
)
def test_is_transient_error_false(exc):
    assert classifier.is_transient_error(exc) is False


def test_call_model_retries_429_then_succeeds(monkeypatch):
    calls = {"n": 0}
    sleeps = []

    def fake_generate(prompt: str) -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise _client_error(429, "RESOURCE_EXHAUSTED", "rate limit")
        return _valid_json()

    monkeypatch.setattr(classifier, "_generate_content", fake_generate)
    monkeypatch.setattr(classifier, "_backoff_seconds", lambda attempt: 0.01 * attempt)
    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: sleeps.append(seconds))

    result = classifier.call_model("prompt")
    assert json.loads(result)["category"] == "billing"
    assert calls["n"] == 3
    assert sleeps == [0.01, 0.02]


def test_call_model_retries_timeouts_and_500s(monkeypatch):
    calls = {"n": 0}

    def fake_generate(prompt: str) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("timed out")
        if calls["n"] == 2:
            raise _server_error(500, "INTERNAL", "oops")
        if calls["n"] == 3:
            raise ConnectionError("reset")
        return _valid_json()

    monkeypatch.setattr(classifier, "_generate_content", fake_generate)
    monkeypatch.setattr(classifier, "_backoff_seconds", lambda attempt: 0)
    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: None)

    assert classifier.call_model("prompt")
    assert calls["n"] == 4


def test_call_model_does_not_retry_400(monkeypatch):
    calls = {"n": 0}

    def fake_generate(prompt: str) -> str:
        calls["n"] += 1
        raise _client_error(400, "INVALID_ARGUMENT", "bad request")

    monkeypatch.setattr(classifier, "_generate_content", fake_generate)
    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: pytest.fail("should not sleep"))

    with pytest.raises(ClientError) as exc_info:
        classifier.call_model("prompt")
    assert exc_info.value.code == 400
    assert calls["n"] == 1


def test_call_model_does_not_retry_auth_errors(monkeypatch):
    calls = {"n": 0}

    def fake_generate(prompt: str) -> str:
        calls["n"] += 1
        raise _client_error(401, "UNAUTHENTICATED", "invalid api key")

    monkeypatch.setattr(classifier, "_generate_content", fake_generate)
    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: pytest.fail("should not sleep"))

    with pytest.raises(ClientError) as exc_info:
        classifier.call_model("prompt")
    assert exc_info.value.code == 401
    assert calls["n"] == 1


def test_call_model_stops_after_max_attempts(monkeypatch):
    calls = {"n": 0}

    def fake_generate(prompt: str) -> str:
        calls["n"] += 1
        raise _client_error(429, "RESOURCE_EXHAUSTED", "rate limit")

    monkeypatch.setattr(classifier, "MAX_ATTEMPTS", 3)
    monkeypatch.setattr(classifier, "_generate_content", fake_generate)
    monkeypatch.setattr(classifier, "_backoff_seconds", lambda attempt: 0)
    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: None)

    with pytest.raises(ClientError) as exc_info:
        classifier.call_model("prompt")
    assert exc_info.value.code == 429
    assert calls["n"] == 3


def test_backoff_is_exponential_with_jitter(monkeypatch):
    monkeypatch.setattr(classifier, "RETRY_BASE_DELAY", 1.0)
    monkeypatch.setattr(classifier, "RETRY_MAX_DELAY", 60.0)
    monkeypatch.setattr(classifier.random, "random", lambda: 0.5)

    # equal jitter with random()=0.5: delay = cap * 0.5 + 0.5 * cap * 0.5 = 0.75 * cap
    assert classifier._backoff_seconds(1) == pytest.approx(0.75)
    assert classifier._backoff_seconds(2) == pytest.approx(1.5)
    assert classifier._backoff_seconds(3) == pytest.approx(3.0)
    assert classifier._backoff_seconds(8) == pytest.approx(45.0)  # cap 60, then 0.75*60


def test_classify_retries_invalid_json_once(monkeypatch):
    calls = []

    def fake_call(prompt: str) -> str:
        calls.append(prompt)
        if len(calls) == 1:
            return "not json"
        return _valid_json(category="account_access")

    monkeypatch.setattr(classifier, "call_model", fake_call)
    monkeypatch.setattr(classifier, "build_prompt", lambda *args, **kwargs: "prompt")

    result = classifier.classify(object(), [], [])
    assert result.category == "account_access"
    assert calls == ["prompt", "prompt"]


def test_classify_retries_schema_mismatch_once(monkeypatch):
    calls = []

    def fake_call(prompt: str) -> str:
        calls.append(prompt)
        if len(calls) == 1:
            return json.dumps({"category": "billing"})  # missing required fields
        return _valid_json()

    monkeypatch.setattr(classifier, "call_model", fake_call)
    monkeypatch.setattr(classifier, "build_prompt", lambda *args, **kwargs: "prompt")

    result = classifier.classify(object(), [], [])
    assert result.category == "billing"
    assert len(calls) == 2


def test_classify_does_not_retry_validation_more_than_once(monkeypatch):
    calls = []

    def fake_call(prompt: str) -> str:
        calls.append(prompt)
        return "not json"

    monkeypatch.setattr(classifier, "call_model", fake_call)
    monkeypatch.setattr(classifier, "build_prompt", lambda *args, **kwargs: "prompt")

    with pytest.raises(ValidationError):
        classifier.classify(object(), [], [])
    assert len(calls) == 2


def test_get_client_does_not_run_on_import(monkeypatch):
    # Importing classifier must work without an API key. The client is lazy.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    classifier._client = None
    with pytest.raises(RuntimeError, match="Missing API key"):
        classifier._get_client()
