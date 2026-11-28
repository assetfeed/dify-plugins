# Privacy

This plugin runs inside your Dify workspace and sends requests to the AssetFeed API at `https://api.assetfeed.com`. It calls no other service.

## What is sent

- AI Detector: the text you pass to the tool.
- OCR: the images you upload (as base64 data) or the image URLs you pass. A URL is passed to AssetFeed as given; the plugin does not download it; AssetFeed downloads it for that request only.
- Finance Post Classifier: the post text you pass to the tool.
- Your AssetFeed API key, in the `Authorization` header.
- When you save the key, a one-word test text is sent to the AI detector to check it.

## What the plugin stores

Nothing. The plugin keeps no copy of your inputs or results, writes no logs of their content, and adds no analytics or telemetry. The API key is stored by Dify as a secret credential.

## What AssetFeed does with the data

AssetFeed does not save AI detector checks made with an API key or keep their text; they appear only in the request log (endpoint, time, status, duration). How AssetFeed handles OCR requests is described in the [inference data policy](https://assetfeed.com/inference-data-policy). Classifier requests and your account are covered by the [privacy policy](https://assetfeed.com/privacy-policy). OCR requests paid for with free-plan credits may be stored for up to 24 months and used to train AssetFeed models (inference data policy, section 3).

## Contact

support@assetfeed.com
