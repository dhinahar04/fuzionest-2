import json
import time
from typing import Any, Dict, Optional, Tuple

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
)

from app.core.config import settings


class LLMServiceError(RuntimeError):
    """Raised when the LLM provider fails or returns invalid structured output."""


class LLMService:
    """Wrapper around the official Groq Python SDK with real health checks and error classification."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 2,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.GROQ_API_KEY).strip()
        self.fallback_api_key = (settings.GROQ_API_KEY_FALLBACK or "").strip()
        self.model = (model or settings.GROQ_MODEL).strip()
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self._client: Optional[Groq] = None
        self._cached_health: Optional[Tuple[float, str, str]] = None
        self._health_ttl_seconds = 30.0

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _get_client(self) -> Groq:
        if not self.is_configured:
            raise LLMServiceError(
                "Groq API key is missing. Add GROQ_API_KEY to backend/.env."
            )
        if self._client is None:
            self._client = Groq(api_key=self.api_key, timeout=self.timeout_seconds)
        return self._client

    def invalidate_health_cache(self) -> None:
        self._cached_health = None

    def check_health(self, force: bool = False) -> Tuple[str, str]:
        """
        Perform a real minimal Groq API connectivity & authentication check.
        Returns (status_code, human_readable_message).
        """
        if not self.is_configured:
            return ("api_key_missing", "GROQ_API_KEY is not set in backend/.env.")

        now = time.monotonic()
        if (
            not force
            and self._cached_health is not None
            and (now - self._cached_health[0]) < self._health_ttl_seconds
        ):
            return (self._cached_health[1], self._cached_health[2])

        try:
            client = self._get_client()
            models_page = client.models.list()
            available_ids = {m.id for m in (models_page.data or [])}
            if available_ids and self.model not in available_ids:
                res = ("model_unavailable", f"Configured model '{self.model}' is not available.")
            else:
                res = ("connected", "Connected and ready.")
        except AuthenticationError:
            res = (
                "auth_failed",
                "Authentication failed (401). Update GROQ_API_KEY in backend/.env.",
            )
        except PermissionDeniedError:
            res = ("auth_failed", "Permission denied (403) for this Groq API key.")
        except RateLimitError:
            res = ("rate_limited", "Groq rate limit exceeded (429). Please retry shortly.")
        except (APITimeoutError, APIConnectionError):
            res = ("connection_unavailable", "Cannot reach Groq API. Check your internet connection.")
        except APIStatusError as exc:
            res = ("provider_error", f"Groq provider error (HTTP {exc.status_code}).")
        except Exception:
            res = ("provider_error", "Unexpected error checking Groq connectivity.")

        self._cached_health = (now, res[0], res[1])
        return res

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        client = self._get_client()
        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries + 1):
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content or ""
                self._cached_health = (time.monotonic(), "connected", "Connected and ready.")
                return self._parse_json_response(content)
            except AuthenticationError as exc:
                self._cached_health = (
                    time.monotonic(),
                    "auth_failed",
                    "Authentication failed (401). Update GROQ_API_KEY in backend/.env.",
                )
                raise LLMServiceError(
                    "Authentication failed (401): Your GROQ_API_KEY in backend/.env is invalid or revoked. Please generate a new key at console.groq.com/keys."
                ) from exc
            except PermissionDeniedError as exc:
                self._cached_health = (time.monotonic(), "auth_failed", "Permission denied (403).")
                raise LLMServiceError(
                    "Permission denied (403): Your Groq API key does not have access to this resource."
                ) from exc
            except NotFoundError as exc:
                self._cached_health = (
                    time.monotonic(),
                    "model_unavailable",
                    f"Model '{self.model}' unavailable.",
                )
                raise LLMServiceError(
                    f"Model unavailable (404): '{self.model}' was not found for your Groq account."
                ) from exc
            except RateLimitError as exc:
                last_error = exc
                if self.fallback_api_key and self.api_key != self.fallback_api_key:
                    self._client = Groq(api_key=self.fallback_api_key, timeout=self.timeout_seconds)
                    self.api_key = self.fallback_api_key
                    client = self._client
                    continue
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                self._cached_health = (time.monotonic(), "rate_limited", "Rate limit exceeded (429).")
                raise LLMServiceError(
                    "Rate limit exceeded (429): Groq API quota reached. Please wait and retry."
                ) from exc
            except (APITimeoutError, APIConnectionError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                self._cached_health = (
                    time.monotonic(),
                    "connection_unavailable",
                    "Connection unavailable.",
                )
                raise LLMServiceError(
                    f"Connection error: Unable to reach Groq API ({type(exc).__name__})."
                ) from exc
            except APIStatusError as exc:
                self._cached_health = (
                    time.monotonic(),
                    "provider_error",
                    f"Provider error ({exc.status_code}).",
                )
                raise LLMServiceError(
                    f"Groq provider error (HTTP {exc.status_code})."
                ) from exc
            except LLMServiceError:
                raise
            except Exception as exc:
                raise LLMServiceError(f"Unexpected LLM error: {type(exc).__name__}") from exc

        raise LLMServiceError(f"LLM request failed: {last_error}")

    @staticmethod
    def _parse_json_response(raw_content: str) -> Dict[str, Any]:
        text = raw_content.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMServiceError(f"Malformed JSON returned by LLM: {exc}") from exc

        if not isinstance(parsed, dict):
            raise LLMServiceError("LLM JSON response must be a JSON object.")
        return parsed
