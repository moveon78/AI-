"""Compatibility import for the existing agent modules.

All AI network traffic is implemented only in :mod:`xfyun_service`.
"""

from xfyun_service import XFYunService, XFYunServiceError, ai_client

__all__ = ["XFYunService", "XFYunServiceError", "ai_client"]
