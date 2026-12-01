"""A small Groq chat client for structured JSON output on the free plan.

The free plan (checked 2026-12-01 against this project's key: 8,000 tokens per minute,
1,000 requests per day; the documented daily token limit is 200,000) rejects any request
whose prompt plus reserved output exceeds the per-minute limit (HTTP 413). This wrapper:

- refuses a request that cannot fit before sending it;
- paces requests using the x-ratelimit-* response headers;
- waits and retries on a short 429, and stops with a clear message when the wait is long
  (the daily allowance is used up);
- requests JSON that follows a JSON Schema (`response_format` json_schema, best effort).
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from evf.generate.prompt import estimate_tokens

DEFAULT_MODEL = "openai/gpt-oss-120b"
FREE_TPM = 8_000
MAX_RATE_RETRIES = 6
MAX_WAIT_S = 120.0  # a longer wait means the daily allowance is exhausted


class LLMError(Exception):
    pass


class DailyLimitError(LLMError):
    pass


class OutputError(LLMError):
    """The model answered, but the output is unusable (cut off, empty, not schema JSON).

    The caller can ask again with the problem described: this is repairable.
    """


@dataclass
class Usage:
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0

    def add(self, usage: Any) -> None:
        self.requests += 1
        if usage is None:
            return
        self.input_tokens += int(getattr(usage, "prompt_tokens", 0) or 0)
        self.output_tokens += int(getattr(usage, "completion_tokens", 0) or 0)
        details = getattr(usage, "completion_tokens_details", None)
        self.reasoning_tokens += int(getattr(details, "reasoning_tokens", 0) or 0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


_DURATION = re.compile(r"(?:(\d+(?:\.\d+)?)h)?(?:(\d+(?:\.\d+)?)m(?!s))?(?:(\d+(?:\.\d+)?)s)?")


def parse_reset(value: str | None) -> float:
    """Groq reset headers look like '27.56s', '1m26.4s' or '2h3m'; returns seconds."""
    if not value:
        return 0.0
    value = value.strip()
    try:
        return float(value)
    except ValueError:
        pass
    if value.endswith("ms"):
        try:
            return float(value[:-2]) / 1000
        except ValueError:
            return 0.0
    m = _DURATION.fullmatch(value)
    if not m:
        return 0.0
    h, mi, s = (float(g) if g else 0.0 for g in m.groups())
    return h * 3600 + mi * 60 + s


class GroqJSON:
    """Sends one prompt, returns the model's JSON text. Keeps usage across calls."""

    def __init__(
        self,
        client: Any,  # groq.Groq (constructed with max_retries=0), or a test double
        *,
        model: str = DEFAULT_MODEL,
        reasoning_effort: str = "medium",
        tpm_limit: int = FREE_TPM,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        log: Callable[[str], None] = lambda _msg: None,
    ) -> None:
        self.client = client
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.tpm_limit = tpm_limit
        self.sleep = sleep
        self.clock = clock
        self.log = log
        self.usage = Usage()
        self._remaining: int | None = None
        self._full_at = 0.0  # clock time when the minute budget is fully replenished

    def _pace(self, need: int) -> None:
        if self._remaining is None or need <= self._remaining:
            return
        wait = self._full_at - self.clock()
        if wait > 0:
            self.log(f"pacing: waiting {wait:.0f}s for the per-minute token budget")
            self.sleep(wait + 0.5)
        self._remaining = None

    def _record(self, headers: Any) -> None:
        try:
            remaining = headers.get("x-ratelimit-remaining-tokens")
            self._remaining = int(remaining) if remaining is not None else None
        except (TypeError, ValueError):
            self._remaining = None
        self._full_at = self.clock() + parse_reset(headers.get("x-ratelimit-reset-tokens"))

    def complete(
        self,
        prompt: str,
        *,
        schema: dict[str, Any],
        name: str,
        max_completion_tokens: int,
        reasoning_effort: str | None = None,
    ) -> str:
        need = estimate_tokens(prompt) + max_completion_tokens
        if need > self.tpm_limit:
            raise LLMError(
                f"request needs about {need} tokens but the plan allows {self.tpm_limit} per "
                "minute; shorten the prompt or the output budget"
            )
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": name, "schema": schema, "strict": False},
            },
            "max_completion_tokens": max_completion_tokens,
        }
        if self.model.startswith("openai/gpt-oss"):
            kwargs["reasoning_effort"] = reasoning_effort or self.reasoning_effort
        for _ in range(MAX_RATE_RETRIES):
            self._pace(need)
            try:
                raw = self.client.chat.completions.with_raw_response.create(**kwargs)
            except Exception as exc:  # the SDK's typed errors; inspected below
                status = getattr(exc, "status_code", None)
                if status == 429:
                    wait = _retry_after(exc)
                    if wait > MAX_WAIT_S:
                        raise DailyLimitError(
                            f"Groq free-plan limit reached; it resets in about {wait / 60:.0f} "
                            "minutes. Run the workflow again later."
                        ) from exc
                    self.log(f"rate limited: waiting {wait:.0f}s")
                    self.sleep(wait + 1)
                    self._remaining = None
                    continue
                if status == 413:
                    raise LLMError(f"request too large for the free plan: {exc}") from exc
                if status == 400 and _is_json_failure(exc):
                    # Groq checked the output against the schema and rejected it.
                    self.usage.add(None)
                    failed = _error_body(exc).get("failed_generation")
                    if isinstance(failed, str) and failed.strip():
                        return failed  # the caller's own checks describe what is wrong
                    message = str(_error_body(exc).get("message", exc))[:300]
                    raise OutputError(
                        f"the output did not follow the JSON schema ({message})"
                    ) from exc
                raise
            self._record(raw.headers)
            completion = raw.parse()
            self.usage.add(getattr(completion, "usage", None))
            choice = completion.choices[0]
            if choice.finish_reason == "length":
                raise OutputError(
                    f"the output was cut off at {max_completion_tokens} tokens; think less and "
                    "keep the JSON compact"
                )
            text = choice.message.content or ""
            if not text.strip():
                raise OutputError("the response contained no JSON")
            return text
        raise LLMError("still rate limited after several waits")


def _retry_after(exc: Any) -> float:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or {}
    value = headers.get("retry-after")
    if value is not None:
        try:
            return float(value)
        except ValueError:
            return parse_reset(value)
    return parse_reset(headers.get("x-ratelimit-reset-tokens")) or 30.0


def _error_body(exc: Any) -> dict[str, Any]:
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        inner = body.get("error", body)
        return inner if isinstance(inner, dict) else {}
    return {}


def _is_json_failure(exc: Any) -> bool:
    body = _error_body(exc)
    return body.get("code") == "json_validate_failed" or "failed_generation" in body
