import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

if sys.platform == "win32":
    import asyncio

    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError, ValueError):
            pass

from config import ALLOWED_DOMAIN
from scraper import CaptchaRequiredError, CooldownError, HeyboxScraper

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = REPO_ROOT / "downloads"
DOWNLOAD_CHUNK_SIZE = 1024 * 256
INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
VIDEO_SUFFIXES = {".mp4", ".mov", ".m3u8", ".webm", ".mkv", ".flv"}
DOWNLOAD_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.xiaoheihe.cn/",
}


def validate_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        raise ValueError("链接不能为空")

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except ValueError:
        raise ValueError("请粘贴有效的小黑盒链接") from None

    if (
        parsed.scheme not in ("http", "https")
        or parsed.username
        or parsed.password
        or not hostname
        or not (hostname == ALLOWED_DOMAIN or hostname.endswith("." + ALLOWED_DOMAIN))
        or "bbs" not in parsed.path.split("/")
    ):
        raise ValueError("请粘贴有效的小黑盒链接")

    return url


def is_direct_video_url(raw_url: str) -> bool:
    try:
        parsed = urlparse(raw_url.strip())
        hostname = parsed.hostname
    except ValueError:
        return False
    return (
        parsed.scheme in ("http", "https")
        and bool(hostname)
        and Path(unquote(parsed.path)).suffix.lower() in VIDEO_SUFFIXES
    )


def build_output_path(
    output_dir: Path,
    video_url: str,
    share_url: str,
    title: str | None = None,
) -> Path:
    suffix = Path(unquote(urlparse(video_url).path)).suffix.lower()
    if suffix not in VIDEO_SUFFIXES:
        suffix = ".mp4"

    link_id = INVALID_FILENAME_CHARS.sub("", HeyboxScraper._extract_link_id(share_url) or "")[:40]

    clean_title = INVALID_FILENAME_CHARS.sub(" ", title or "")
    clean_title = re.sub(r"\s+", " ", clean_title).strip(" .")[:60].strip(" .")

    if link_id and clean_title:
        stem = f"{link_id}-{clean_title}"
    else:
        stem = link_id or clean_title or "video"
    output_dir.mkdir(parents=True, exist_ok=True)

    target = output_dir / f"{stem}{suffix}"
    index = 1
    while target.exists():
        target = output_dir / f"{stem}-{index}{suffix}"
        index += 1
    return target


def download_video(video_url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    try:
        with requests.get(
            video_url,
            stream=True,
            timeout=(10, 60),
            headers=DOWNLOAD_HEADERS,
        ) as response:
            response.raise_for_status()
            with partial.open("wb") as file:
                for chunk in response.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                    if chunk:
                        file.write(chunk)
        if partial.stat().st_size == 0:
            raise ValueError("下载到的视频文件为空")
        partial.replace(target)
    except Exception:
        partial.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="解析小黑盒帖子视频或下载视频直链并保存到本地（无需启动服务）"
    )
    parser.add_argument("url", help="小黑盒帖子分享链接或视频直链")
    parser.add_argument(
        "-o",
        "--output",
        default=str(DEFAULT_OUTPUT_DIR),
        help="保存目录（默认: 仓库根目录 downloads/）",
    )
    args = parser.parse_args(argv)

    output_dir = Path(args.output).expanduser()
    raw_url = args.url.strip()
    direct_video = None
    try:
        url = validate_url(raw_url)
    except ValueError as exc:
        if not is_direct_video_url(raw_url):
            print(f"错误: {exc}", file=sys.stderr)
            return 1
        direct_video = raw_url

    if direct_video:
        title = Path(unquote(urlparse(direct_video).path)).stem or None
        target = build_output_path(output_dir, direct_video, "", title)
        try:
            download_video(direct_video, target)
        except Exception as exc:
            print(f"下载失败: {exc}", file=sys.stderr)
            return 1
        print(f"已保存: {target.resolve()}")
        return 0

    try:
        result = HeyboxScraper.scrape(url)
    except CooldownError as exc:
        print(f"冷却中，请 {exc.remaining} 秒后重试。", file=sys.stderr)
        return 1
    except CaptchaRequiredError:
        print(
            "解析失败: 触发小黑盒验证码或风控，请稍后重试或手动下载。",
            file=sys.stderr,
        )
        return 1
    except Exception as exc:
        print(f"解析出错: {exc}", file=sys.stderr)
        return 1

    if not result or not result.get("video_url"):
        print("未抓取到视频，请检查该帖子是否包含视频。", file=sys.stderr)
        return 1

    meta = result.get("meta") or {}
    target = build_output_path(
        output_dir,
        result["video_url"],
        url,
        meta.get("title"),
    )
    try:
        download_video(result["video_url"], target)
    except Exception as exc:
        print(f"下载失败: {exc}", file=sys.stderr)
        return 1

    print(f"已保存: {target.resolve()}")
    if meta.get("title"):
        print(f"标题: {meta['title']}")
    if meta.get("description"):
        print(f"简介: {meta['description']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
