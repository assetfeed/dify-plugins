# AssetFeed plugins for Dify

Source for two [Dify](https://dify.ai) plugins published by AssetFeed.

| Plugin | Directory | Contents |
|---|---|---|
| `assetfeed` (model provider) | [models/assetfeed](models/assetfeed) | Embedding model `assetfeed-embed-v1` and rerank model `assetfeed-rerank-v1`. |
| `assetfeed_analysis` (tools) | [tools/assetfeed_analysis](tools/assetfeed_analysis) | AI Detector, OCR and Finance Post Classifier. |

Both need an AssetFeed API key from [https://assetfeed.com/api-keys](https://assetfeed.com/api-keys?utm_source=dify-plugins&utm_medium=readme) and call only `https://api.assetfeed.com`.

## Development

```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python "dify_plugin==0.10.2" httpx==0.29.0 pytest
(cd models/assetfeed && ../../.venv/bin/python -m pytest tests)
(cd tools/assetfeed_analysis && ../../.venv/bin/python -m pytest tests)
dify plugin package models/assetfeed
dify plugin package tools/assetfeed_analysis
```

Tests mock HTTP; they make no network calls.
