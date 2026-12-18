# Heybox Video

小黑盒帖子视频解析工具，支持在线预览、下载视频和复制直链。提供网页版、命令行、AI Skill 和 HTTP API。

## 快速开始

### AI Skill

把下面这句话发给 Codex、Claude Code、豆包工作等AI助手。

```text
帮我安装这个 Skill https://github.com/PaidaxingTuT/heybox-video
```

阅读并确认[使用条款](TERMS.md)后，直接发小黑盒帖子分享链接或视频直链即可。也可以指定保存位置，比如「把这个视频存到 `D:\Videos`」。

### 网页版

Windows 用户可以直接双击项目根目录的 `start.bat`。脚本会自动安装依赖并启动服务，优先使用 [uv](https://docs.astral.sh/uv/getting-started/installation/)，也支持 Python 3.12+ 和 pip。

如果已经安装了 uv，也可以从项目根目录手动启动。

```bash
cd backend
uv sync
uv run main.py
```

打开 [http://127.0.0.1:9003](http://127.0.0.1:9003)，粘贴从小黑盒 App 复制的帖子分享链接，点击「解析」。视频会出现在页面下方，可以直接播放，也可以选择「下载视频」或「复制直链」。

### 命令行

在项目根目录运行 CLI 即可保存视频，无需启动网页服务。

```bash
cd backend
uv run cli.py "<帖子分享链接或视频直链>"
```

文件默认保存在项目根目录的 `downloads/` 下。用 `-o` 指定其他目录，例如 `uv run cli.py "<链接>" -o "D:\Videos"`。同名文件会自动加上序号，已有文件会保留。

CLI 支持 `.mp4`、`.mov`、`.webm`、`.mkv` 和 `.flv` 直链。对于 `.m3u8` 链接，CLI 只保存播放列表，不会下载并合并视频分片。

## 解析原理

网页版、API 和命令行共用同一个帖子解析器。服务启动时只检查依赖，收到帖子链接后才开始解析。

1. **提取视频直链。** 解析器用 `requests` 读取分享页。如果页面中没有直链，就根据帖子 ID 查询详情接口，再尝试从页面脚本中查找视频地址。任何一步找到直链都可以直接返回。
2. **用浏览器加载页面。** 如果直接请求没有找到视频，解析器会启动浏览器，尝试从页面中的视频元素或网络响应里提取地址。默认使用 `nodriver`，也支持 Playwright。
3. **复用会话。** 浏览器会将部分 Cookie 和页面存储数据保存在 `backend/.heybox_browser/fast-session.json` 中，供后续请求使用。该文件包含会话信息，请勿公开分享。

### 标题与简介

解析器优先读取帖子正文中的标题和简介，补充缺失信息时会跳过评论、回复和用户资料。网页只展示有内容的字段。如果帖子没有标题但有简介，页面会直接显示简介。

### 验证码与冷却

默认的 `nodriver` 会先在后台加载页面。遇到需要人工验证的情况时，浏览器窗口会弹出，请在窗口中完成验证，并保持程序运行。默认等待时间为 60 秒。

如果平台仍要求验证，服务会暂停新的浏览器解析请求，默认冷却 90 秒。期间仍会先尝试直接请求帖子。网页显示倒计时时，等倒计时结束后再试，也可以点击「打开原链接」查看帖子。

## 解析接口

启动网页版后，可以通过 `GET /api/parse` 或 `POST /api/parse` 获取视频直链。两种方式都接收小黑盒帖子链接，域名须为 `xiaoheihe.cn` 或其子域名，路径中须包含 `bbs` 这一段。页面底部的「接口文档」也提供了调用示例。

### 请求示例

将示例中的 `123456` 换成实际帖子 ID。GET 请求使用 `--data-urlencode` 编码分享链接，避免链接里的 `&` 被当成接口参数的分隔符。

```bash
curl -G "http://127.0.0.1:9003/api/parse" \
  --data-urlencode "url=https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"
```

POST 请求在 JSON 请求体中传入完整链接。

```bash
curl "http://127.0.0.1:9003/api/parse" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"}'
```

### 返回示例

```json
{
  "video_url": "https://example.com/video.mp4",
  "meta": {
    "title": "帖子标题",
    "description": "帖子简介"
  },
  "source": "fast"
}
```

`source` 表示直链的来源。`fast` 表示通过 HTTP 请求获取，`browser` 表示借助浏览器获取。`meta` 中缺失的字段会省略，标题和简介都没有时返回 `{}`。

**遇到验证码或冷却时，接口也会返回 HTTP 200。** 调用方应先检查 `captcha_required`，再读取 `video_url`。

| 状态码 | 含义 | 处理方式 |
| --- | --- | --- |
| `200` | 解析成功 | 读取 `video_url` |
| `200` 且 `captcha_required` 为 `true` | 需要验证或正在冷却 | 查看 `message` 和原帖 `url`，如有 `cooldown`，等待对应秒数后重试 |
| `400` | 链接为空或格式不符 | 检查是否粘贴了完整的小黑盒帖子链接 |
| `404` | 未找到视频 | 确认原帖包含可播放的视频 |
| `422` | 请求参数不符合接口定义 | 检查是否传入了字符串类型的 `url` |
| `500` | 解析异常 | 查看返回的 `detail` 和服务日志 |

## 技术栈与依赖

| 模块 | 技术 |
| --- | --- |
| 网页 | 原生 HTML、CSS、JavaScript |
| 后端 | Python 3.12+、FastAPI、Uvicorn |
| HTTP 解析与下载 | requests |
| 浏览器解析 | nodriver（默认）或 Playwright |
| 依赖管理 | uv 或 pip |

依赖列表见 [pyproject.toml](backend/pyproject.toml) 和 [requirements.txt](backend/requirements.txt)。在 `backend/` 目录执行 `uv sync` 可安装项目依赖，使用 `uv add <包名>` 可添加依赖。

默认的 `nodriver` 需要本机装有 Chrome 或 Chromium。改用 Playwright 时，可在 `backend/` 目录执行 `uv run playwright install chromium` 安装浏览器。

## 配置

启动程序前可以通过环境变量调整以下设置。

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `HEYBOX_HOST` | `127.0.0.1` | Web 服务监听地址 |
| `HEYBOX_PORT` | `9003` | Web 服务端口 |
| `HEYBOX_BROWSER_BACKEND` | `nodriver` | 浏览器后端，可选 `nodriver` 或 `playwright` |
| `HEYBOX_HEADLESS` | `false` | 设为 `true` 时不显示浏览器窗口，无法在窗口中手动验证 |
| `HEYBOX_BROWSER_IDLE_TIMEOUT` | `60` | 浏览器空闲多少秒后自动关闭 |

页面加载后的等待时间、人工验证时限和冷却时间分别由 [backend/config.py](backend/config.py) 中的 `PLAYWRIGHT_TIMEOUT`、`CAPTCHA_MANUAL_TIMEOUT` 和 `CAPTCHA_COOLDOWN` 控制。

## 项目结构

```text
heybox-video/
├── backend/
│   ├── main.py                        # Web 服务启动入口
│   ├── app.py                         # FastAPI 应用与前端静态文件
│   ├── cli.py                         # 命令行下载入口
│   ├── config.py                      # 服务和浏览器配置
│   ├── routes/parse.py                # GET / POST 解析接口
│   ├── scraper.py                     # 解析流程与冷却控制
│   ├── heybox_fast.py                 # HTTP 解析、会话与帖子信息提取
│   ├── heybox_browser_nodriver.py     # nodriver 浏览器解析
│   ├── heybox_browser_playwright.py   # Playwright 浏览器解析
│   ├── test_cli.py                    # 命令行测试
│   ├── test_parse_api.py              # 接口测试
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── uv.lock
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── start.bat                          # Windows 启动脚本
├── SKILL.md                           # AI 助手的安装与使用说明
├── TERMS.md                           # 使用条款
├── LICENSE
└── README.md
```

## 使用条款与许可证

视频及帖子内容的版权归相关权利人所有。请仅保存有权下载的内容，勿用于商业用途。详见[使用条款](TERMS.md)。

项目代码采用 [MIT 许可证](LICENSE)。
