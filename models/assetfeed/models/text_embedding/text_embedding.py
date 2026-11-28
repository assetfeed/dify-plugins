import time

from dify_plugin import TextEmbeddingModel
from dify_plugin.entities.model import EmbeddingInputType, PriceType
from dify_plugin.entities.model.text_embedding import EmbeddingUsage, TextEmbeddingResult
from dify_plugin.errors.model import CredentialsValidateFailedError, InvokeBadRequestError

from models._common import ERROR_MAPPING, api_model_name, post_json

# The API accepts 1 to 64 inputs per request; Dify batches by `max_chunks` in the model file.
DIMENSIONS = ("1024", "512", "256")


class AssetFeedTextEmbeddingModel(TextEmbeddingModel):
    """Text embeddings over ``POST /api/v1/models/embeddings`` (OpenAI format plus ``input_type``)."""

    def _invoke(
        self,
        model: str,
        credentials: dict,
        texts: list[str],
        user: str | None = None,
        input_type: EmbeddingInputType = EmbeddingInputType.DOCUMENT,
    ) -> TextEmbeddingResult:
        started = time.perf_counter()
        dimensions = str(credentials.get("dimensions") or DIMENSIONS[0])
        if dimensions not in DIMENSIONS:
            raise InvokeBadRequestError(f"Dimensions must be one of {', '.join(DIMENSIONS)}; got {dimensions}.")

        body = post_json(
            "embeddings",
            credentials,
            {
                "model": api_model_name(model),
                "input": texts,
                "dimensions": int(dimensions),
                "input_type": "query" if input_type == EmbeddingInputType.QUERY else "document",
            },
        )
        data = body.get("data")
        if not isinstance(data, list) or len(data) != len(texts):
            got = len(data) if isinstance(data, list) else "no"
            raise InvokeBadRequestError(f"AssetFeed API returned {got} embeddings for {len(texts)} inputs.")
        items = sorted(data, key=lambda item: item.get("index", 0) if isinstance(item, dict) else 0)
        vectors = [item.get("embedding") if isinstance(item, dict) else None for item in items]
        if not all(isinstance(vector, list) for vector in vectors):
            raise InvokeBadRequestError("AssetFeed API returned an embeddings response without vectors.")

        usage = body.get("usage")
        tokens = usage.get("total_tokens") or usage.get("prompt_tokens") if isinstance(usage, dict) else None
        if not isinstance(tokens, int):
            tokens = sum(self.get_num_tokens(model, credentials, texts))

        return TextEmbeddingResult(
            model=model,
            embeddings=[[float(value) for value in vector] for vector in vectors],
            usage=self._calc_usage(model, credentials, tokens, started),
        )

    def get_num_tokens(self, model: str, credentials: dict, texts: list[str]) -> list[int]:
        return [self._get_num_tokens_by_gpt2(text) for text in texts]

    def validate_credentials(self, model: str, credentials: dict) -> None:
        try:
            self._invoke(model=model, credentials=credentials, texts=["ping"])
        except Exception as exc:
            raise CredentialsValidateFailedError(f"Credentials validation failed: {exc}") from exc

    @property
    def _invoke_error_mapping(self):
        return ERROR_MAPPING

    def _calc_usage(self, model: str, credentials: dict, tokens: int, started: float) -> EmbeddingUsage:
        price = self.get_price(model=model, credentials=credentials, price_type=PriceType.INPUT, tokens=tokens)
        return EmbeddingUsage(
            tokens=tokens,
            total_tokens=tokens,
            unit_price=price.unit_price,
            price_unit=price.unit,
            total_price=price.total_amount,
            currency=price.currency,
            latency=time.perf_counter() - started,
        )
