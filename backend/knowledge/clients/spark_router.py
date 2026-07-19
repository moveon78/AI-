from __future__ import annotations

import httpx

from ..config import XfyunSettings
from ..errors import KnowledgeConfigurationError
from .spark import XfyunSparkClient


class XfyunSparkRouter:
    """Resolve immutable Spark clients so concurrent documents cannot swap models."""

    def __init__(self, settings: XfyunSettings, http: httpx.AsyncClient):
        self.settings = settings
        self.clients = {
            "lite": XfyunSparkClient(
                settings,
                http,
                model_id="lite",
                queue_timeout=settings.spark_queue_timeout,
            ),
            "spark-x-flash": XfyunSparkClient(
                settings,
                http,
                model_id="spark-x-flash",
                queue_timeout=settings.spark_queue_timeout,
            ),
            "spark-x": XfyunSparkClient(
                settings,
                http,
                model_id="spark-x",
                queue_timeout=settings.spark_queue_timeout,
            ),
        }

    def for_model(self, model: str) -> XfyunSparkClient:
        client = self.clients.get(model)
        if not client or not self.settings.is_model_configured(model):
            raise KnowledgeConfigurationError(
                f"Xfyun Spark model {model or 'unknown'} is not configured."
            )
        return client
