import base64
import mimetypes
from collections.abc import Generator
from typing import Any
from urllib.parse import urlsplit

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._client import AssetFeedError, post

OCR_MODEL = "assetfeed/assetfeed-ocr-v1"
MAX_IMAGES = 8
MAX_IMAGE_BYTES = 15 * 1024 * 1024
IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}


def split_urls(value: Any) -> list[str]:
    items = str(value or "").replace("\n", ",").split(",")
    urls = [item.strip() for item in items if item.strip()]
    for url in urls:
        try:
            parts = urlsplit(url)
            valid = parts.scheme in {"http", "https"} and bool(parts.hostname)
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(f"Enter an absolute http(s) image URL; got {url!r}.")
    return urls


def file_data_url(file: Any) -> str:
    """Return an uploaded Dify image file as a base64 data URL."""
    name = getattr(file, "filename", None) or "image"
    mime = getattr(file, "mime_type", None) or mimetypes.guess_type(name)[0] or ""
    if mime not in IMAGE_MIME_TYPES:
        raise ValueError(f"File {name} is not a PNG, JPEG, WebP or GIF image.")
    blob = file.blob
    if len(blob) > MAX_IMAGE_BYTES:
        raise ValueError(f"Image {name} is larger than 15 MB.")
    return f"data:{mime};base64,{base64.b64encode(blob).decode('ascii')}"


def message_text(body: dict[str, Any]) -> str:
    """Return ``choices[0].message.content`` of a chat completions response."""
    choices = body.get("choices")
    first = choices[0] if isinstance(choices, list) and choices else None
    message = first.get("message") if isinstance(first, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, list):
        content = "".join(str(part.get("text") or "") for part in content if isinstance(part, dict))
    if not isinstance(content, str):
        raise ValueError("AssetFeed API returned an OCR response without text.")
    return content


class OCRTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        urls = split_urls(tool_parameters.get("image_urls"))
        files = tool_parameters.get("images") or []
        if not isinstance(files, list):
            files = [files]
        files = [item for item in files if item]
        if not urls and not files:
            raise ValueError("Add at least one image file or image URL.")
        if len(urls) + len(files) > MAX_IMAGES:
            raise ValueError(f"AssetFeed OCR reads up to {MAX_IMAGES} images per request; got {len(urls) + len(files)}.")

        images = urls + [file_data_url(item) for item in files]
        payload = {
            "model": OCR_MODEL,
            "messages": [
                {"role": "user", "content": [{"type": "image_url", "image_url": {"url": image}} for image in images]}
            ],
        }
        try:
            body = post("models/chat/completions", self.runtime.credentials.get("api_key", ""), json=payload)
        except AssetFeedError as exc:
            raise ValueError(str(exc)) from exc

        text = message_text(body)
        yield self.create_text_message(text)
        yield self.create_variable_message("text", text)
