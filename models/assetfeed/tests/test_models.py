import httpx
import pytest
from dify_plugin.entities.model import EmbeddingInputType
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeRateLimitError,
)

from models._common import api_model_name
from models.rerank.rerank import AssetFeedRerankModel
from models.text_embedding.text_embedding import AssetFeedTextEmbeddingModel

CREDENTIALS = {"api_key": "secret-key", "dimensions": "512"}


class Recorder:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def __call__(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def reply(monkeypatch, response):
    recorder = Recorder(response)
    monkeypatch.setattr(httpx, "post", recorder)
    return recorder


def embedder():
    return AssetFeedTextEmbeddingModel(model_schemas=[])


def reranker():
    return AssetFeedRerankModel(model_schemas=[])


def test_model_name_gets_prefix_once():
    assert api_model_name("assetfeed-embed-v1") == "assetfeed/assetfeed-embed-v1"
    assert api_model_name("assetfeed/assetfeed-embed-v1") == "assetfeed/assetfeed-embed-v1"


def test_embeddings_request_and_order(monkeypatch):
    body = {
        "data": [
            {"index": 1, "embedding": [0.0, 1.0]},
            {"index": 0, "embedding": [1.0, 0.0]},
        ],
        "usage": {"total_tokens": 7},
    }
    recorder = reply(monkeypatch, httpx.Response(200, json=body))
    result = embedder()._invoke("assetfeed-embed-v1", CREDENTIALS, ["a", "b"], input_type=EmbeddingInputType.QUERY)

    call = recorder.calls[0]
    assert call["url"] == "https://api.assetfeed.com/api/v1/models/embeddings"
    assert call["headers"]["Authorization"] == "Bearer secret-key"
    assert call["json"] == {
        "model": "assetfeed/assetfeed-embed-v1",
        "input": ["a", "b"],
        "dimensions": 512,
        "input_type": "query",
    }
    assert result.embeddings == [[1.0, 0.0], [0.0, 1.0]]
    assert result.usage.total_tokens == 7


def test_embeddings_default_document_and_dimensions(monkeypatch):
    recorder = reply(monkeypatch, httpx.Response(200, json={"data": [{"index": 0, "embedding": [1]}], "usage": {"total_tokens": 1}}))
    embedder()._invoke("assetfeed-embed-v1", {"api_key": "k"}, ["a"])
    assert recorder.calls[0]["json"]["input_type"] == "document"
    assert recorder.calls[0]["json"]["dimensions"] == 1024


def test_embeddings_count_mismatch(monkeypatch):
    reply(monkeypatch, httpx.Response(200, json={"data": []}))
    with pytest.raises(InvokeBadRequestError):
        embedder()._invoke("assetfeed-embed-v1", CREDENTIALS, ["a"])


def test_embeddings_bad_dimensions():
    with pytest.raises(InvokeBadRequestError):
        embedder()._invoke("assetfeed-embed-v1", {"api_key": "k", "dimensions": "7"}, ["a"])


def test_rerank_request_and_ranking(monkeypatch):
    body = {"results": [{"index": 1, "relevance_score": 0.2}, {"index": 0, "relevance_score": 0.9}]}
    recorder = reply(monkeypatch, httpx.Response(200, json=body))
    result = reranker()._invoke("assetfeed-rerank-v1", CREDENTIALS, "q", ["first", "second"], top_n=5)

    assert recorder.calls[0]["url"] == "https://api.assetfeed.com/api/v1/models/rerank"
    assert recorder.calls[0]["json"] == {
        "model": "assetfeed/assetfeed-rerank-v1",
        "query": "q",
        "documents": ["first", "second"],
        "top_n": 2,
    }
    assert [(doc.index, doc.text, doc.score) for doc in result.docs] == [(0, "first", 0.9), (1, "second", 0.2)]


def test_rerank_score_threshold(monkeypatch):
    body = {"results": [{"index": 0, "relevance_score": 0.9}, {"index": 1, "relevance_score": 0.2}]}
    reply(monkeypatch, httpx.Response(200, json=body))
    result = reranker()._invoke("assetfeed-rerank-v1", CREDENTIALS, "q", ["a", "b"], score_threshold=0.5)
    assert [doc.index for doc in result.docs] == [0]


def test_rerank_empty_docs_makes_no_request(monkeypatch):
    recorder = reply(monkeypatch, httpx.Response(200, json={}))
    assert reranker()._invoke("assetfeed-rerank-v1", CREDENTIALS, "q", []).docs == []
    assert recorder.calls == []


def test_rerank_too_many_documents():
    with pytest.raises(InvokeBadRequestError):
        reranker()._invoke("assetfeed-rerank-v1", CREDENTIALS, "q", ["x"] * 101)


@pytest.mark.parametrize(
    ("status", "error"),
    [(401, InvokeAuthorizationError), (402, InvokeAuthorizationError), (429, InvokeRateLimitError), (422, InvokeBadRequestError)],
)
def test_error_statuses(monkeypatch, status, error):
    reply(monkeypatch, httpx.Response(status, json={"error": {"message": "nope secret-key"}}))
    with pytest.raises(error) as info:
        reranker()._invoke("assetfeed-rerank-v1", CREDENTIALS, "q", ["a"])
    assert "secret-key" not in str(info.value)


def test_transport_error(monkeypatch):
    reply(monkeypatch, httpx.ConnectError("down"))
    with pytest.raises(InvokeConnectionError):
        embedder()._invoke("assetfeed-embed-v1", CREDENTIALS, ["a"])


def test_missing_key():
    with pytest.raises(InvokeAuthorizationError):
        embedder()._invoke("assetfeed-embed-v1", {}, ["a"])


def test_validate_credentials(monkeypatch):
    reply(monkeypatch, httpx.Response(401, json={"message": "bad key"}))
    with pytest.raises(CredentialsValidateFailedError):
        embedder().validate_credentials("assetfeed-embed-v1", CREDENTIALS)
    reply(monkeypatch, httpx.Response(200, json={"results": [{"index": 0, "relevance_score": 1.0}]}))
    reranker().validate_credentials("assetfeed-rerank-v1", CREDENTIALS)
