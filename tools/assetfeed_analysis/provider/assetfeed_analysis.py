from typing import Any

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools._client import API_ROOT


class AssetFeedAnalysisProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Send a one-word text to the detector: a bad key is answered with 401 before the text is checked."""
        api_key = str(credentials.get("api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("Enter an AssetFeed API key.")
        try:
            response = httpx.post(
                f"{API_ROOT}/ai-detector/checks",
                json={"text": "ping"},
                headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
                timeout=30.0,
            )
        except httpx.HTTPError as exc:
            raise ToolProviderCredentialValidationError(
                f"Could not reach the AssetFeed API: {type(exc).__name__}"
            ) from exc
        if response.status_code in (401, 403):
            raise ToolProviderCredentialValidationError(f"AssetFeed rejected the API key ({response.status_code}).")
        if response.status_code >= 500:
            raise ToolProviderCredentialValidationError(f"AssetFeed API error ({response.status_code}).")
