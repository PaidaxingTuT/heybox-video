import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import cli
from scraper import CaptchaRequiredError, CooldownError

SHARE_URL = "https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"
VIDEO_URL = "https://cdn.example.com/video/clip.mp4?token=abc"


class FakeResponse:
    def __init__(self, chunks, status=200):
        self.chunks = chunks
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        if self.status >= 400:
            raise cli.requests.HTTPError(f"HTTP {self.status}")

    def iter_content(self, chunk_size=None):
        yield from self.chunks


class CliTest(unittest.TestCase):
    def run_main(self, argv, scrape_result=None, scrape_error=None, response=None):
        stdout = io.StringIO()
        stderr = io.StringIO()
        scrape_kwargs = {"return_value": scrape_result}
        if scrape_error is not None:
            scrape_kwargs = {"side_effect": scrape_error}
        with (
            patch("cli.HeyboxScraper.scrape", **scrape_kwargs) as scrape,
            patch("cli.requests.get", return_value=response) as get,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = cli.main(argv)
        return code, stdout.getvalue(), stderr.getvalue(), scrape, get

    def test_validate_url(self):
        self.assertEqual(cli.validate_url(" " + SHARE_URL + " "), SHARE_URL)
        for url in (
            "",
            "https://xiaoheihe.cn.evil.test/bbs/link/123",
            "https://xiaoheihe.cn@evil.test/bbs/link/123",
            "ftp://api.xiaoheihe.cn/v3/bbs/link/tree?link_id=123456",
            "https://api.xiaoheihe.cn/v3/other/link/tree?link_id=123456",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                cli.validate_url(url)

    def test_build_output_path_sanitizes_title_and_avoids_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)
            target = cli.build_output_path(
                output_dir,
                VIDEO_URL,
                SHARE_URL,
                "测试/标题: 带*非法字符?",
            )
            self.assertEqual(target.name, "123456-测试 标题 带 非法字符.mp4")

            target.write_bytes(b"existing")
            next_target = cli.build_output_path(output_dir, VIDEO_URL, SHARE_URL, "测试/标题: 带*非法字符?")
            self.assertEqual(next_target.name, "123456-测试 标题 带 非法字符-1.mp4")

    def test_is_direct_video_url(self):
        for url in (
            "https://cdn.example.com/clip.mp4?token=abc",
            "http://cdn.example.com/clip.mov",
            "https://cdn.example.com/hls/clip.m3u8",
        ):
            self.assertTrue(cli.is_direct_video_url(url))
        for url in (
            "https://example.com/post/123",
            "ftp://cdn.example.com/clip.mp4",
            "https://cdn.example.com/clip.jpg",
        ):
            self.assertFalse(cli.is_direct_video_url(url))

    def test_main_downloads_video_and_prints_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "out"
            response = FakeResponse([b"abc", b"", b"def"])
            code, stdout, stderr, _, get = self.run_main(
                [SHARE_URL, "-o", str(output_dir)],
                scrape_result={
                    "video_url": VIDEO_URL,
                    "meta": {"title": "帖子/标题", "description": "帖子简介"},
                    "source": "fast",
                },
                response=response,
            )

            expected = output_dir / "123456-帖子 标题.mp4"
            self.assertEqual(code, 0)
            self.assertEqual(stderr, "")
            self.assertTrue(expected.exists())
            self.assertEqual(expected.read_bytes(), b"abcdef")
            self.assertIn(f"已保存: {expected.resolve()}", stdout)
            self.assertIn("标题: 帖子/标题", stdout)
            self.assertIn("简介: 帖子简介", stdout)
            get.assert_called_once()
            self.assertEqual(get.call_args.args[0], VIDEO_URL)
            self.assertTrue(get.call_args.kwargs["stream"])
            self.assertFalse((output_dir / "123456-帖子 标题.mp4.part").exists())

    def test_main_downloads_direct_video_link_without_scraping(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "out"
            response = FakeResponse([b"video-bytes"])
            code, stdout, stderr, scrape, get = self.run_main(
                [VIDEO_URL, "-o", str(output_dir)],
                scrape_result={"video_url": "https://unused", "meta": {}},
                response=response,
            )

            expected = output_dir / "clip.mp4"
            self.assertEqual(code, 0)
            self.assertEqual(stderr, "")
            self.assertEqual(expected.read_bytes(), b"video-bytes")
            self.assertIn(f"已保存: {expected.resolve()}", stdout)
            scrape.assert_not_called()
            get.assert_called_once()

    def test_main_returns_error_on_captcha(self):
        code, stdout, stderr, _, _ = self.run_main(
            [SHARE_URL],
            scrape_error=CaptchaRequiredError("captcha"),
        )
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("验证码", stderr)

    def test_main_returns_error_on_cooldown(self):
        code, stdout, stderr, _, _ = self.run_main(
            [SHARE_URL],
            scrape_error=CooldownError(42),
        )
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("42 秒", stderr)

    def test_main_rejects_invalid_url_before_scraping(self):
        code, stdout, stderr, scrape, _ = self.run_main(
            ["https://example.com/video"],
            scrape_result={"video_url": VIDEO_URL, "meta": {}},
        )
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("有效的小黑盒链接", stderr)
        scrape.assert_not_called()

    def test_main_returns_error_when_no_video_found(self):
        code, stdout, stderr, _, get = self.run_main(
            [SHARE_URL],
            scrape_result=None,
        )
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("未抓取到视频", stderr)
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
