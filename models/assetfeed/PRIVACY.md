# Privacy

This plugin runs inside your Dify workspace and sends requests to the AssetFeed API at `https://api.assetfeed.com`. It calls no other service.

## What is sent

- The texts Dify asks it to embed (knowledge base chunks and search queries) or to rerank (the query and the candidate documents).
- Your AssetFeed API key, in the `Authorization` header.
- The model name and the embedding vector size you selected.

## What the plugin stores

Nothing. The plugin keeps no copy of your texts or results, writes no logs of their content, and adds no analytics or telemetry. The API key is stored by Dify as a secret credential.

## What AssetFeed does with the data

How AssetFeed handles the data sent to its models is described in the [inference data policy](https://assetfeed.com/inference-data-policy). Account data is covered by the [privacy policy](https://assetfeed.com/privacy-policy). Requests paid for with free-plan credits may be stored for up to 24 months and used to train AssetFeed models (inference data policy, section 3).

## Contact

support@assetfeed.com
