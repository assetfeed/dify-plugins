# AssetFeed tools for Dify

Three tools that call the AssetFeed API.

| Tool | Input | Output |
|---|---|---|
| AI Detector | English text of 50 words or more | AI-written share, verdict and a score for each segment. A probabilistic estimate, not proof. See the [AI detector API](https://assetfeed.com/ai-content-detector/api). |
| OCR | Up to 8 images (files or http(s) URLs); PNG, JPEG, WebP or GIF, up to 15 MB each | The text in the images. See the [OCR API](https://assetfeed.com/models/ocr/api). |
| Finance Post Classifier | Post text, up to 6000 characters | Content type, promo type, asset classes, event type, direction and entities. Limit: 20 requests per minute. See the [classifier API](https://assetfeed.com/models/classifier/api). |

The embedding and rerank models are in the companion model provider plugin `assetfeed` (see the same source repository).

## Setup

1. Create an API key on the [AssetFeed API keys page](https://assetfeed.com/api-keys). You need an AssetFeed account. Pricing is on the [pricing page](https://assetfeed.com/pricing).
2. In Dify, open **Tools**, find **AssetFeed AI Detector and OCR** and select **Authorize**.
3. Paste the API key. Saving the key sends a one-word test text to the AI detector and rejects the key if AssetFeed answers 401 or 403.

## Usage

Add a tool to a workflow, or give it to an agent.

- **AI Detector**: pass `text`. The tool returns a text summary, a JSON object (`ai_fraction`, `unsure_fraction`, `verdict`, `words`, `segments`) and the variables `ai_fraction` and `verdict`. The detector supports English only and needs at least 50 words. Checks made with an API key are not stored.
- **OCR**: pass image files in `images`, image URLs in `image_urls` (comma- or newline-separated), or both, up to 8 images in all. The tool returns the text it read. A URL is passed to AssetFeed as given.
- **Finance Post Classifier**: pass the post text in `text`. The tool returns a one-line summary and the JSON result (`labels`, `entities`, `unlinked_mentions`) and the variable `labels`.

## Requirements

- Dify 1.0.0 or later.
- Network access from the plugin to `api.assetfeed.com` over HTTPS. No other host is called.
- Each call uses AssetFeed credits. Errors for a bad key (401), no credits (402) and a rate limit (429) are shown in the tool output.

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Source

https://github.com/assetfeed/dify-plugins (directory `tools/assetfeed_analysis`). Contact: support@assetfeed.com.
