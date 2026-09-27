from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from routes.parse import router

FRONTEND_DIR = (Path(__file__).resolve().parent.parent / "frontend").absolute()


def create_app() -> FastAPI:
    app = FastAPI(
        title="小黑盒视频解析 API",
        description="传入小黑盒帖子链接，获取视频直链和帖子标题、简介。遇到验证码或冷却时返回 captcha_required 提示。",
        docs_url=None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app
