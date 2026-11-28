# AssetFeed model provider for Dify

Adds two AssetFeed models to Dify:

| Model | Type | Limits |
|---|---|---|
| `assetfeed-embed-v1` | Text embedding | Up to 64 inputs per request. Queries are cut at 512 tokens, documents at 1024. Vector size 1024, 512 or 256. |
| `assetfeed-rerank-v1` | Rerank | Up to 100 documents per request, each cut at 4096 tokens. |

Model pages: [embeddings](https://assetfeed.com/models/embeddings) (API: [embeddings API](https://assetfeed.com/models/embeddings/api)) and [reranker](https://assetfeed.com/models/reranker) (API: [reranker API](https://assetfeed.com/models/reranker/api)).

AssetFeed also has an OCR model. Dify model providers have no OCR model type, so OCR is in the companion tool plugin `assetfeed_analysis` (see the same source repository).

## Setup

1. Create an API key on the [AssetFeed API keys page](https://assetfeed.com/api-keys). You need an AssetFeed account. Pricing is on the [pricing page](https://assetfeed.com/pricing).
2. In Dify, open **Settings, Model Provider**, install **AssetFeed** and select **Setup**.
3. Paste the API key. Optionally choose the embedding vector size (1024 by default).
4. Saving the key sends one short embedding request to check it.

## Usage

- Set `assetfeed-embed-v1` as the system embedding model, or choose it in a knowledge base. Dify sends `input_type: query` for search queries and `input_type: document` for indexed chunks.
- Choose `assetfeed-rerank-v1` as the rerank model in a knowledge base retrieval setting or in a Knowledge Retrieval node.
- The vector size is set per provider key. Changing it makes new vectors incompatible with an index built at another size, so re-index the knowledge base after changing it.

## Requirements

- Dify 1.0.0 or later.
- Network access from the plugin to `api.assetfeed.com` over HTTPS. No other host is called.
- Each request uses AssetFeed credits. A request with no credits left returns an error (402) and a rate limit returns an error (429).

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Source

https://github.com/assetfeed/dify-plugins (directory `models/assetfeed`). Contact: support@assetfeed.com.
