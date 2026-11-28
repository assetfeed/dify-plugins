from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._client import AssetFeedError, post

_STATUS_MESSAGES = {
    "too_short": "The text is too short. The detector needs at least 50 words.",
    "unsupported_language": "The detector supports English text only.",
}
_SEGMENT_KEYS = ("paragraphs", "words", "score", "verdict")


def segments(windows: Any) -> list[dict[str, Any]]:
    """Keep the public fields of each scored segment."""
    if not isinstance(windows, list):
        return []
    return [{key: window.get(key) for key in _SEGMENT_KEYS} for window in windows if isinstance(window, dict)]


def summary(data: dict[str, Any]) -> str:
    fraction = data.get("ai_fraction")
    share = f"{float(fraction):.0%}" if isinstance(fraction, (int, float)) else "unknown"
    return f"AI-written share: {share}. Verdict: {data.get('verdict')}."


class AIDetectorTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        text = str(tool_parameters.get("text") or "").strip()
        if not text:
            raise ValueError("Enter the text to check.")
        try:
            body = post("ai-detector/checks", self.runtime.credentials.get("api_key", ""), json={"text": text})
        except AssetFeedError as exc:
            raise ValueError(str(exc)) from exc

        result = body.get("data")
        if not isinstance(result, dict) or "status" not in result:
            raise ValueError("AssetFeed API returned a detector response without a result.")
        status = str(result.get("status"))
        if status != "ok":
            raise ValueError(_STATUS_MESSAGES.get(status, f"The detector could not score this text ({status})."))

        data = {
            "ai_fraction": result.get("ai_fraction"),
            "unsure_fraction": result.get("unsure_fraction"),
            "verdict": result.get("verdict"),
            "words": result.get("words"),
            "segments": segments(result.get("windows")),
            "detector_version": result.get("detector_version"),
        }
        yield self.create_text_message(summary(data))
        yield self.create_json_message(data)
        yield self.create_variable_message("ai_fraction", data["ai_fraction"])
        yield self.create_variable_message("verdict", data["verdict"])
