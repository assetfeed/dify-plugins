"""HTTP helpers shared by the AssetFeed embedding and rerank models."""

from __future__ import annotations

from typing import Any

import httpx
from dify_plugin.errors.model import (
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

API_BASE_URL = "https://api.assetfeed.com/api/v1/models"
MODEL_PREFIX = "assetfeed/"
TIMEOUT_SECONDS = 60.0
_ERROR_DETAIL_LIMIT = 300


def api_model_name(model: str) -> str:
    """Return the model id the API expects, e.g. ``assetfeed/assetfeed-embed-v1``."""
    return model if model.startswith(MODEL_PREFIX) else f"{MODEL_PREFIX}{model}"


def _detail(response: httpx.Response, api_key: str) -> str:
    try:
        body = response.json()
    except ValueError:
        text = response.text.strip()
    else:
        error = body.get("error") if isinstance(body, dict) else None
        if isinstance(error, dict):
            text = str(error.get("message") or error.get("code") or "")
        elif isinstance(body, dict):
            text = str(body.get("message") or body.get("detail") or error or "")
        else:
            text = ""
    if api_key:
        text = text.replace(api_key, "***")
    return text[:_ERROR_DETAIL_LIMIT]


def post_json(path: str, credentials: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """POST a JSON body to the AssetFeed models API and return the JSON object it answers with."""
    api_key = str(credentials.get("api_key") or "").strip()
    if not api_key:
        raise InvokeAuthorizationError("Enter an AssetFeed API key.")
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    try:
        response = httpx.post(f"{API_BASE_URL}/{path}", json=payload, headers=headers, timeout=TIMEOUT_SECONDS)
    except httpx.TimeoutException as exc:
        raise InvokeConnectionError("AssetFeed request timed out.") from exc
    except httpx.RequestError as exc:
        raise InvokeConnectionError(f"Could not reach the AssetFeed API: {type(exc).__name__}") from exc

    status = response.status_code
    if status >= 400:
        detail = _detail(response, api_key)
        suffix = f": {detail}" if detail else ""
        if status in (401, 403):
            raise InvokeAuthorizationError(f"AssetFeed rejected the API key ({status}){suffix}")
        if status == 402:
            raise InvokeAuthorizationError(f"Not enough AssetFeed credits (402){suffix}")
        if status == 429:
            raise InvokeRateLimitError(f"AssetFeed rate limit exceeded (429){suffix}")
        if status >= 500:
            raise InvokeServerUnavailableError(f"AssetFeed API error ({status}){suffix}")
        raise InvokeBadRequestError(f"AssetFeed API error ({status}){suffix}")
    try:
        body = response.json()
    except ValueError as exc:
        raise InvokeServerUnavailableError("AssetFeed API returned a response that is not JSON.") from exc
    if not isinstance(body, dict):
        raise InvokeServerUnavailableError("AssetFeed API returned an unexpected response shape.")
    return body


ERROR_MAPPING: dict[type[InvokeError], list[type[Exception]]] = {
    InvokeConnectionError: [InvokeConnectionError],
    InvokeServerUnavailableError: [InvokeServerUnavailableError],
    InvokeRateLimitError: [InvokeRateLimitError],
    InvokeAuthorizationError: [InvokeAuthorizationError],
    InvokeBadRequestError: [InvokeBadRequestError, KeyError, ValueError],
}
