"""HTTP helpers shared by the AssetFeed tools."""

from __future__ import annotations

from typing import Any

import httpx

API_ROOT = "https://api.assetfeed.com/api/v1"
TIMEOUT_SECONDS = 90.0
_ERROR_DETAIL_LIMIT = 300
_STATUS_LABELS = {
    401: "AssetFeed rejected the API key (401)",
    402: "Not enough AssetFeed credits (402)",
    429: "AssetFeed rate limit exceeded (429)",
}


class AssetFeedError(Exception):
    """A request failed; the message is safe to show to the user (it never contains the key)."""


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
    return text.replace(api_key, "***")[:_ERROR_DETAIL_LIMIT] if api_key else text[:_ERROR_DETAIL_LIMIT]


def post(
    path: str,
    api_key: str,
    *,
    json: dict[str, Any] | None = None,
    form: dict[str, str] | None = None,
) -> dict[str, Any]:
    """POST to the AssetFeed API (JSON body, or multipart fields) and return the JSON object it answers with."""
    key = str(api_key or "").strip()
    if not key:
        raise AssetFeedError("Enter an AssetFeed API key.")
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    files = {name: (None, value) for name, value in form.items()} if form is not None else None
    try:
        response = httpx.post(f"{API_ROOT}/{path}", json=json, files=files, headers=headers, timeout=TIMEOUT_SECONDS)
    except httpx.TimeoutException as exc:
        raise AssetFeedError(f"AssetFeed request timed out after {TIMEOUT_SECONDS:g} seconds.") from exc
    except httpx.RequestError as exc:
        raise AssetFeedError(f"Could not reach the AssetFeed API: {type(exc).__name__}") from exc
    if response.status_code >= 400:
        detail = _detail(response, key)
        label = _STATUS_LABELS.get(response.status_code, f"AssetFeed API error ({response.status_code})")
        raise AssetFeedError(f"{label}: {detail}" if detail else label)
    try:
        body = response.json()
    except ValueError as exc:
        raise AssetFeedError("AssetFeed API returned a response that is not JSON.") from exc
    if not isinstance(body, dict):
        raise AssetFeedError("AssetFeed API returned an unexpected response shape.")
    return body
