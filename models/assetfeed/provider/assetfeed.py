import logging

from dify_plugin import ModelProvider
from dify_plugin.entities.model import ModelType
from dify_plugin.errors.model import CredentialsValidateFailedError

logger = logging.getLogger(__name__)


class AssetFeedProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: dict) -> None:
        """Check the key with one short embedding request."""
        try:
            self.get_model_instance(ModelType.TEXT_EMBEDDING).validate_credentials(
                model="assetfeed-embed-v1", credentials=credentials
            )
        except CredentialsValidateFailedError:
            raise
        except Exception:
            logger.exception("AssetFeed credentials validation failed")
            raise
