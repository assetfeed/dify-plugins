from dify_plugin import RerankModel
from dify_plugin.entities.model.rerank import RerankDocument, RerankResult
from dify_plugin.errors.model import CredentialsValidateFailedError, InvokeBadRequestError

from models._common import ERROR_MAPPING, api_model_name, post_json

MAX_DOCUMENTS = 100


class AssetFeedRerankModel(RerankModel):
    """Rerank over the Cohere-style ``POST /api/v1/models/rerank``."""

    def _invoke(
        self,
        model: str,
        credentials: dict,
        query: str,
        docs: list[str],
        score_threshold: float | None = None,
        top_n: int | None = None,
        user: str | None = None,
    ) -> RerankResult:
        if not docs:
            return RerankResult(model=model, docs=[])
        if len(docs) > MAX_DOCUMENTS:
            raise InvokeBadRequestError(
                f"AssetFeed rerank accepts up to {MAX_DOCUMENTS} documents per request; got {len(docs)}."
            )

        payload = {"model": api_model_name(model), "query": query, "documents": docs}
        if top_n:
            payload["top_n"] = min(int(top_n), len(docs))
        body = post_json("rerank", credentials, payload)

        results = body.get("results")
        if not isinstance(results, list):
            raise InvokeBadRequestError("AssetFeed API returned a rerank response without a results list.")
        ranked: list[RerankDocument] = []
        for result in results:
            if not isinstance(result, dict):
                continue
            index = result.get("index")
            score = result.get("relevance_score")
            if not isinstance(index, int) or not 0 <= index < len(docs) or not isinstance(score, (int, float)):
                continue
            if score_threshold is not None and score < score_threshold:
                continue
            ranked.append(RerankDocument(index=index, text=docs[index], score=float(score)))
        ranked.sort(key=lambda doc: doc.score, reverse=True)
        return RerankResult(model=model, docs=ranked)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        try:
            self._invoke(
                model=model,
                credentials=credentials,
                query="What is the capital of France?",
                docs=["Paris is the capital of France.", "Berlin is the capital of Germany."],
                top_n=1,
            )
        except Exception as exc:
            raise CredentialsValidateFailedError(f"Credentials validation failed: {exc}") from exc

    @property
    def _invoke_error_mapping(self):
        return ERROR_MAPPING
