import asyncio
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from config import ALLOWED_DOMAIN
from scraper import CaptchaRequiredError, CooldownError, HeyboxScraper

router = APIRouter()


class ParseRequest(BaseModel):
    url: str = Field(examples=["https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"])


class VideoMeta(BaseModel):
    title: str | None = None
    description: str | None = None


class ParseResult(BaseModel):
    video_url: str
    meta: VideoMeta
    source: str | None = None


class ParseChallenge(BaseModel):
    captcha_required: bool
    message: str
    url: str
    cooldown: int | None = None


@router.get(
    "/api/parse",
    summary="解析视频（URL 参数）",
    response_model=ParseResult | ParseChallenge,
    response_model_exclude_none=True,
)
async def parse_api(url: str):
    return await parse_url(url)


@router.post(
    "/api/parse",
    summary="解析视频（JSON 请求）",
    response_model=ParseResult | ParseChallenge,
    response_model_exclude_none=True,
)
async def parse_api_post(request: ParseRequest):
    return await parse_url(request.url)


async def parse_url(url: str):
    url = url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="链接不能为空")

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except ValueError:
        raise HTTPException(status_code=400, detail="请粘贴有效的小黑盒链接") from None
    if (
        parsed.scheme not in ("http", "https")
        or parsed.username
        or parsed.password
        or not hostname
        or not (hostname == ALLOWED_DOMAIN or hostname.endswith("." + ALLOWED_DOMAIN))
        or "bbs" not in parsed.path.split("/")
    ):
        raise HTTPException(status_code=400, detail="请粘贴有效的小黑盒链接")

    try:
        result = await asyncio.to_thread(HeyboxScraper.scrape, url)
    except CooldownError as e:
        return {
            "captcha_required": True,
            "cooldown": e.remaining,
            "message": f"操作过于频繁，已进入冷却，请 {e.remaining} 秒后重试或手动下载",
            "url": url,
        }
    except CaptchaRequiredError:
        return {
            "captcha_required": True,
            "message": "返回验证码或操作过于频繁，无法自动解析该帖子，请稍后重试或手动下载",
            "url": url,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"解析出错: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="未抓取到视频，请检查该帖子是否包含视频")

    meta = result.get("meta") or {}
    result["meta"] = {
        key: meta[key]
        for key in ("title", "description")
        if meta.get(key)
    }

    return result
