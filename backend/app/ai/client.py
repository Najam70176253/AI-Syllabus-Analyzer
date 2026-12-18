"""OpenRouter OpenAI-compatible API client wrapper with structured output and model fallback."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import json
import logging
import re
import threading
import time
from typing import Any, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.utils.errors import AIServiceError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```$", re.DOTALL | re.IGNORECASE)
_QUICK_RETRY_STATUS_CODES = {429, 502, 503}
_DEFAULT_REQUEST_TIMEOUT = httpx.Timeout(connect=8.0, read=30.0, write=10.0, pool=5.0)
_DEFAULT_LIMITS = httpx.Limits(max_connections=20, max_keepalive_connections=10)
_WALL_CLOCK_TIMEOUT_S = 30.0
_TOTAL_FALLBACK_BUDGET_S = 58.0

_http_client_lock = threading.Lock()
_shared_http_client: httpx.Client | None = None


def get_shared_http_client() -> httpx.Client:
    """Return a shared, connection-pooled httpx.Client for OpenRouter requests."""
    global _shared_http_client
    with _http_client_lock:
        if _shared_http_client is None or _shared_http_client.is_closed:
            _shared_http_client = httpx.Client(
                timeout=_DEFAULT_REQUEST_TIMEOUT,
                limits=_DEFAULT_LIMITS,
            )
        return _shared_http_client


def close_http_client() -> None:
    """Close the shared httpx.Client on application shutdown."""
    global _shared_http_client
    with _http_client_lock:
        if _shared_http_client is not None and not _shared_http_client.is_closed:
            _shared_http_client.close()
        _shared_http_client = None


def _schema_to_template(schema_dict: dict[str, Any], defs: dict[str, Any] | None = None) -> Any:
    """Build a compact JSON example template from a Pydantic JSON schema without schema-wrapper boilerplate."""
    if defs is None:
        defs = schema_dict.get("$defs", {})
    if "$ref" in schema_dict:
        ref_name = schema_dict["$ref"].split("/")[-1]
        return _schema_to_template(defs.get(ref_name, {}), defs)
    if "anyOf" in schema_dict:
        non_null = [s for s in schema_dict["anyOf"] if s.get("type") != "null"]
        if non_null:
            val = _schema_to_template(non_null[0], defs)
            return f"{val} | null" if isinstance(val, str) else val
    t = schema_dict.get("type")
    if t == "object" or "properties" in schema_dict:
        props = schema_dict.get("properties", {})
        return {k: _schema_to_template(v, defs) for k, v in props.items()}
    if t == "array":
        return [_schema_to_template(schema_dict.get("items", {}), defs)]
    if "enum" in schema_dict:
        return " | ".join(str(x) for x in schema_dict["enum"])
    if t in ("number", "integer"):
        lo = schema_dict.get("minimum")
        hi = schema_dict.get("maximum")
        if lo is not None and hi is not None:
            return f"number ({lo} to {hi})"
        return "number"
    if t == "boolean":
        return "boolean"
    desc = schema_dict.get("description")
    return f"string ({desc})" if desc else "string"


def _extract_message_content(data: dict[str, Any]) -> str:
    """Extract text content from an OpenAI-compatible chat completion response."""
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
                parts.append(part["text"])
        return "\n".join(parts)
    return ""


def _extract_json_text(raw: str) -> str:
    """Strip reasoning tags/markdown fences and isolate the JSON payload."""
    cleaned = _THINK_BLOCK_RE.sub("", raw).strip()
    fence_match = _CODE_FENCE_RE.match(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    if cleaned.startswith("{") or cleaned.startswith("["):
        return cleaned

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


def _extract_http_error_detail(response: httpx.Response) -> str:
    """Extract a readable error message from an OpenRouter error response."""
    try:
        payload = response.json()
        err = payload.get("error")
        if isinstance(err, dict):
            msg = err.get("message") or ""
            meta = err.get("metadata")
            if isinstance(meta, dict) and meta.get("raw"):
                return f"{msg} ({meta['raw']})".strip()
            if msg:
                return str(msg)
        if isinstance(err, str) and err:
            return err
    except Exception:
        pass
    return response.text[:300].strip() or f"HTTP {response.status_code}"


class OpenRouterClient:
    """Resilient OpenRouter API client supporting primary/fallback models and Pydantic schemas."""

    def __init__(self, api_key: str | None = None):
        settings = get_settings()
        self.api_key = (api_key if api_key is not None else settings.openrouter_api_key).strip()
        self.base_url = settings.openrouter_base_url.rstrip("/")
        self.primary_model = settings.openrouter_primary_model
        self.fallback_model = settings.openrouter_fallback_model
        self._client: httpx.Client | None = get_shared_http_client() if self.api_key else None

    def is_configured(self) -> bool:
        """Return True if an API key is available."""
        return bool(self.api_key and self._client is not None)

    def _require_client(self) -> httpx.Client:
        if not self.is_configured():
            raise AIServiceError(
                "OpenRouter API key is not configured. Please set OPENROUTER_API_KEY in your .env file or Settings.",
                status_code=503,
            )
        assert self._client is not None
        return self._client

    def _build_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "AI Syllabus Analyzer",
        }

    def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> tuple[T, str]:
        """Generate a validated Pydantic object using primary model with fast fallback."""
        client = self._require_client()
        models_to_try = [self.primary_model]
        if self.fallback_model and self.fallback_model != self.primary_model:
            models_to_try.append(self.fallback_model)

        started_at = time.monotonic()
        last_exc: Exception | None = None
        for idx, model_name in enumerate(models_to_try):
            elapsed = time.monotonic() - started_at
            remaining_budget = _TOTAL_FALLBACK_BUDGET_S - elapsed
            if idx > 0 and remaining_budget <= 2.0:
                break
            request_timeout = _WALL_CLOCK_TIMEOUT_S if idx == 0 else min(_WALL_CLOCK_TIMEOUT_S, remaining_budget)
            allow_quick_retry = elapsed < (_TOTAL_FALLBACK_BUDGET_S - 32.0)
            try:
                result = self._call_structured_with_retry(
                    client=client,
                    model_name=model_name,
                    prompt=prompt,
                    schema=schema,
                    system_instruction=system_instruction,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    allow_quick_retry=allow_quick_retry,
                    wall_clock_timeout=request_timeout,
                )
                return result, model_name
            except Exception as exc:
                logger.warning("Model '%s' failed after %.2fs: %s", model_name, time.monotonic() - started_at, exc)
                last_exc = exc

        raise AIServiceError(
            f"AI analysis failed across configured models ({', '.join(models_to_try)}). "
            f"Please check your API key/quota and try again. Details: {last_exc}",
            status_code=502,
        )

    def _post_with_param_fallback(
        self,
        client: httpx.Client,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
    ) -> httpx.Response:
        """Send POST request and strip rejected optional parameters on HTTP 400."""
        current_payload = dict(payload)
        for _ in range(3):
            response = client.post(url, headers=headers, json=current_payload)
            if response.status_code != 400:
                return response

            err_lower = response.text.lower()
            stripped = False
            if "reasoning" in current_payload and "reasoning" in err_lower:
                current_payload = {k: v for k, v in current_payload.items() if k != "reasoning"}
                stripped = True
            if "response_format" in current_payload and "response_format" in err_lower:
                current_payload = {k: v for k, v in current_payload.items() if k != "response_format"}
                stripped = True
            if not stripped:
                return response
        return response

    def _call_structured_with_retry(
        self,
        client: httpx.Client,
        model_name: str,
        prompt: str,
        schema: Type[T],
        system_instruction: str,
        temperature: float,
        max_tokens: int = 4096,
        allow_quick_retry: bool = True,
        wall_clock_timeout: float = _WALL_CLOCK_TIMEOUT_S,
    ) -> T:
        template_obj = _schema_to_template(schema.model_json_schema())
        template_json = json.dumps(template_obj, ensure_ascii=False, separators=(",", ":"))
        full_system_instruction = (
            f"{system_instruction}\n\n"
            "OUTPUT FORMAT: Return ONLY a single valid JSON object (no markdown fences, no commentary) "
            f"matching this exact JSON structure:\n{template_json}"
        )

        payload: dict[str, Any] = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": full_system_instruction},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "reasoning": {"enabled": False},
            "response_format": {"type": "json_object"},
        }

        url = f"{self.base_url}/chat/completions"
        headers = self._build_headers()

        max_attempts = 2 if allow_quick_retry else 1
        response: httpx.Response | None = None
        for attempt in range(max_attempts):
            try:
                if isinstance(client, httpx.Client):
                    executor = ThreadPoolExecutor(max_workers=1)
                    future = executor.submit(
                        self._post_with_param_fallback, client, url, headers, payload
                    )
                    try:
                        response = future.result(timeout=wall_clock_timeout)
                    except FuturesTimeoutError as exc:
                        executor.shutdown(wait=False, cancel_futures=True)
                        raise httpx.ReadTimeout(
                            f"Exceeded {wall_clock_timeout:.0f}s wall-clock timeout"
                        ) from exc
                    else:
                        executor.shutdown(wait=False)
                else:
                    response = self._post_with_param_fallback(client, url, headers, payload)
            except (httpx.ReadTimeout, httpx.PoolTimeout, httpx.WriteTimeout) as exc:
                # Never retry a read/write timeout on the same model; switch to fallback immediately.
                raise RuntimeError(f"OpenRouter request timed out on '{model_name}': {exc}") from exc
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.RemoteProtocolError) as exc:
                if attempt + 1 < max_attempts:
                    time.sleep(0.5)
                    continue
                raise RuntimeError(f"OpenRouter connection error on '{model_name}': {exc}") from exc

            if response.status_code in _QUICK_RETRY_STATUS_CODES and attempt + 1 < max_attempts:
                time.sleep(0.5)
                continue
            break

        assert response is not None
        if response.status_code >= 400:
            detail = _extract_http_error_detail(response)
            raise RuntimeError(f"OpenRouter API error ({response.status_code}): {detail}")

        data = response.json()
        raw_content = _extract_message_content(data)
        if not raw_content or not raw_content.strip():
            raise ValueError("Empty structured response returned by OpenRouter.")

        json_text = _extract_json_text(raw_content)
        return schema.model_validate_json(json_text)
