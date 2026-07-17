import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch


class XFYunServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "XFYUN_SPARK_API_PASSWORD": "test-password",
            "XFYUN_SPARK_BASE_URL": "https://spark.example/x2",
            "XFYUN_SPARK_MODEL": "spark-x",
            "XFYUN_CHATDOC_APP_ID": "test-app",
            "XFYUN_CHATDOC_SECRET": "test-secret",
            "XFYUN_CHATDOC_BASE_URL": "https://chatdoc.example",
        }, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_status_never_exposes_secrets(self):
        from xfyun_service import XFYunService

        status = XFYunService().status()

        self.assertEqual(status, {
            "spark": {"configured": True, "model": "spark-x"},
            "chatdoc": {"configured": True},
        })
        self.assertNotIn("test-password", repr(status))
        self.assertNotIn("test-secret", repr(status))

    def test_chatdoc_signature_uses_md5_then_hmac_sha1(self):
        from xfyun_service import XFYunService

        signature = XFYunService().chatdoc_signature(1700000000)

        self.assertEqual(signature, "8wjxrxZbXf4XSSSzU0OTCfNHnFw=")

    async def test_spark_chat_uses_required_endpoint_and_bearer_password(self):
        from xfyun_service import XFYunService

        response = MagicMock()
        response.json.return_value = {"choices": [{"message": {"content": "讯飞回复"}}]}
        client = AsyncMock()
        client.post.return_value = response
        context = MagicMock()
        context.__aenter__ = AsyncMock(return_value=client)
        context.__aexit__ = AsyncMock(return_value=None)

        with patch("xfyun_service.httpx.AsyncClient", return_value=context):
            answer = await XFYunService().chat("系统提示", "用户问题", temperature=0.2, user_id="u-1")

        self.assertEqual(answer, "讯飞回复")
        url, = client.post.call_args.args
        kwargs = client.post.call_args.kwargs
        self.assertEqual(url, "https://spark.example/x2/chat/completions")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-password")
        self.assertEqual(kwargs["json"]["model"], "spark-x")
        self.assertEqual(kwargs["json"]["user"], "u-1")
        self.assertFalse(kwargs["json"]["stream"])


if __name__ == "__main__":
    unittest.main()
