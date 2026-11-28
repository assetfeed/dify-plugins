import httpx
import pytest
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from provider.assetfeed_analysis import AssetFeedAnalysisProvider
from tools.ai_detector import AIDetectorTool
from tools.classifier import ClassifierTool
from tools.ocr import OCRTool


class Recorder:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def __call__(self, url, json=None, files=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "files": files, "headers": headers})
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def reply(monkeypatch, response):
    recorder = Recorder(response)
    monkeypatch.setattr(httpx, "post", recorder)
    return recorder


def make(tool_class):
    tool = tool_class.__new__(tool_class)
    tool.runtime = type("Runtime", (), {"credentials": {"api_key": "secret-key"}})()
    tool.create_text_message = lambda text: ("text", text)
    tool.create_json_message = lambda data: ("json", data)
    tool.create_variable_message = lambda name, value: ("variable", name, value)
    return tool


DETECTOR_OK = {
    "data": {
        "status": "ok",
        "ai_fraction": 0.75,
        "unsure_fraction": 0.1,
        "verdict": "mostly_ai",
        "words": 120,
        "windows": [{"paragraphs": [0], "words": 60, "score": 0.9, "verdict": "ai", "extra": "dropped"}],
        "detector_version": "v1",
    }
}


def test_detector_result(monkeypatch):
    recorder = reply(monkeypatch, httpx.Response(200, json=DETECTOR_OK))
    out = list(make(AIDetectorTool)._invoke({"text": "some words"}))

    assert recorder.calls[0]["url"] == "https://api.assetfeed.com/api/v1/ai-detector/checks"
    assert recorder.calls[0]["json"] == {"text": "some words"}
    assert recorder.calls[0]["headers"]["Authorization"] == "Bearer secret-key"
    assert out[0] == ("text", "AI-written share: 75%. Verdict: mostly_ai.")
    assert out[1][1]["segments"] == [{"paragraphs": [0], "words": 60, "score": 0.9, "verdict": "ai"}]
    assert ("variable", "ai_fraction", 0.75) in out


@pytest.mark.parametrize(("status", "message"), [("too_short", "50 words"), ("unsupported_language", "English")])
def test_detector_statuses(monkeypatch, status, message):
    reply(monkeypatch, httpx.Response(200, json={"data": {"status": status, "words": 3}}))
    with pytest.raises(ValueError, match=message):
        list(make(AIDetectorTool)._invoke({"text": "x"}))


def test_detector_empty_text():
    with pytest.raises(ValueError):
        list(make(AIDetectorTool)._invoke({"text": "  "}))


def test_detector_http_error_hides_key(monkeypatch):
    reply(monkeypatch, httpx.Response(401, json={"error": {"message": "bad secret-key"}}))
    with pytest.raises(ValueError) as info:
        list(make(AIDetectorTool)._invoke({"text": "x"}))
    assert "401" in str(info.value)
    assert "secret-key" not in str(info.value)


def test_ocr_urls_and_files(monkeypatch):
    recorder = reply(monkeypatch, httpx.Response(200, json={"choices": [{"message": {"content": "HELLO"}}]}))
    image = type("F", (), {"filename": "a.png", "mime_type": "image/png", "blob": b"\x89PNG"})()
    out = list(make(OCRTool)._invoke({"image_urls": "https://x.test/a.png,\nhttps://x.test/b.jpg", "images": [image]}))

    call = recorder.calls[0]
    assert call["url"] == "https://api.assetfeed.com/api/v1/models/chat/completions"
    parts = call["json"]["messages"][0]["content"]
    assert [part["image_url"]["url"] for part in parts][:2] == ["https://x.test/a.png", "https://x.test/b.jpg"]
    assert parts[2]["image_url"]["url"].startswith("data:image/png;base64,")
    assert call["json"]["model"] == "assetfeed/assetfeed-ocr-v1"
    assert out[0] == ("text", "HELLO")


@pytest.mark.parametrize(
    "params",
    [{}, {"image_urls": "ftp://x/a.png"}, {"image_urls": ",".join(f"https://x.test/{i}.png" for i in range(9))}],
)
def test_ocr_rejects_bad_input(params):
    with pytest.raises(ValueError):
        list(make(OCRTool)._invoke(params))


def test_ocr_rejects_non_image_file():
    pdf = type("F", (), {"filename": "a.pdf", "mime_type": "application/pdf", "blob": b"x"})()
    with pytest.raises(ValueError, match="not a PNG"):
        list(make(OCRTool)._invoke({"images": [pdf]}))


def test_classifier(monkeypatch):
    data = {"summary": "Promo, BTC", "labels": {"content_type": "news"}, "entities": []}
    recorder = reply(monkeypatch, httpx.Response(200, json={"success": True, "data": data}))
    out = list(make(ClassifierTool)._invoke({"text": "BTC to the moon"}))

    call = recorder.calls[0]
    assert call["url"] == "https://api.assetfeed.com/api/v1/classifier/classify"
    assert call["files"] == {"text": (None, "BTC to the moon")}
    assert out[0] == ("text", "Promo, BTC")
    assert out[1] == ("json", data)
    assert ("variable", "labels", {"content_type": "news"}) in out


def test_classifier_limits():
    with pytest.raises(ValueError):
        list(make(ClassifierTool)._invoke({"text": "x" * 6001}))
    with pytest.raises(ValueError):
        list(make(ClassifierTool)._invoke({"text": ""}))


def test_classifier_rate_limit(monkeypatch):
    reply(monkeypatch, httpx.Response(429, json={"message": "slow down"}))
    with pytest.raises(ValueError, match="429"):
        list(make(ClassifierTool)._invoke({"text": "hello"}))


def test_credentials_validation(monkeypatch):
    provider = AssetFeedAnalysisProvider.__new__(AssetFeedAnalysisProvider)
    reply(monkeypatch, httpx.Response(401, json={}))
    with pytest.raises(ToolProviderCredentialValidationError):
        provider._validate_credentials({"api_key": "bad"})
    reply(monkeypatch, httpx.Response(200, json={"data": {"status": "too_short"}}))
    provider._validate_credentials({"api_key": "good"})
    with pytest.raises(ToolProviderCredentialValidationError):
        provider._validate_credentials({})
