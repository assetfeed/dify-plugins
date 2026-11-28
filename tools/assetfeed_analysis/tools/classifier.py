from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._client import AssetFeedError, post

MAX_CHARS = 6000


class ClassifierTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        text = str(tool_parameters.get("text") or "").strip()
        if len(text) < 3:
            raise ValueError("Enter the post text to classify.")
        if len(text) > MAX_CHARS:
            raise ValueError(f"The classifier accepts up to {MAX_CHARS} characters; got {len(text)}.")
        try:
            body = post("classifier/classify", self.runtime.credentials.get("api_key", ""), form={"text": text})
        except AssetFeedError as exc:
            raise ValueError(str(exc)) from exc

        data = body.get("data")
        if not isinstance(data, dict):
            raise ValueError("AssetFeed API returned a classifier response without a result.")
        yield self.create_text_message(str(data.get("summary") or _labels_line(data)))
        yield self.create_json_message(data)
        labels = data.get("labels")
        if isinstance(labels, dict):
            yield self.create_variable_message("labels", labels)


def _labels_line(data: dict[str, Any]) -> str:
    labels = data.get("labels")
    if not isinstance(labels, dict):
        return "Classified."
    parts = [f"{key}: {value}" for key, value in labels.items() if isinstance(value, (str, int, float))]
    return "; ".join(parts) or "Classified."
