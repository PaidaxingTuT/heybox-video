import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app import create_app
from routes.parse import ParseRequest, parse_api, parse_api_post


class ParseApiTest(unittest.IsolatedAsyncioTestCase):
    async def test_get_and_post_share_parser(self):
        url = "https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"
        payload = {"video_url": "https://example.com/video.mp4", "meta": {"title": "测试"}}
        with patch("routes.parse.HeyboxScraper.scrape", return_value=payload) as scrape:
            self.assertEqual(await parse_api(url), payload)
            self.assertEqual(await parse_api_post(ParseRequest(url=url)), payload)
        self.assertEqual(scrape.call_count, 2)

    async def test_invalid_hosts_never_reach_scraper(self):
        with patch("routes.parse.HeyboxScraper.scrape") as scrape:
            for url in (
                "https://xiaoheihe.cn.evil.test/post",
                "https://xiaoheihe.cn@evil.test/post",
                "ftp://api.xiaoheihe.cn/post",
                "https://[invalid/post",
                "https://api.xiaoheihe.cn/v3/other/link/tree?link_id=123456",
            ):
                with self.subTest(url=url), self.assertRaises(HTTPException) as caught:
                    await parse_api(url)
                self.assertEqual(caught.exception.status_code, 400)
        scrape.assert_not_called()

    def test_openapi_documents_both_methods(self):
        methods = create_app().openapi()["paths"]["/api/parse"]
        self.assertIn("get", methods)
        self.assertIn("post", methods)
        self.assertIn("requestBody", methods["post"])


if __name__ == "__main__":
    unittest.main()
