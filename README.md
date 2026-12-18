# Heybox Video

小黑盒帖子视频直链解析工具。粘贴分享链接，一键获取视频直链，支持在线预览和下载。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | 原生 HTML / CSS / JS |
| 后端 | Python 3.12 + FastAPI |
| 轻量解析 | requests |
| 浏览器回退 | nodriver / Playwright |
| 包管理 | uv / pip |

## 快速开始

最省事的方式是在项目根目录直接运行：

```bat
start.bat
```

`start.bat` 的行为是：

- 优先使用 `uv`
- 自动执行 `uv sync`
- 自动启动后端服务
- 如果系统没有 `uv`，会自动回退到 `python` / `pip`
- 回退时会自动创建 `backend\.venv`、安装依赖并启动服务

如果你想手动启动，也可以用下面的命令行方式：

```bash
cd backend
uv sync
uv run main.py
```

服务默认运行在 `http://127.0.0.1:9003`。

浏览器里打开后，粘贴小黑盒 App 的帖子分享链接即可解析。

## 配合 AI Agent 使用（通用 SKILL + CLI）

仓库根目录提供了通用技能说明 [SKILL.md](SKILL.md) 和使用条款 [TERMS.md](TERMS.md)，适用于 Codex、Claude Code、pi、豆包工作等支持 `SKILL.md` 的 Agent 工具。AI 安装并激活技能后，会先展示使用条款，用户确认后再接收小黑盒帖子分享链接或视频直链，通过 `backend/cli.py` 下载到本地。

Web 页面和 `/api/parse` 接口保持原有功能不变；AI 下载链路不需要启动 `start.bat`、`main.py` 或 `http://127.0.0.1:9003`。

### 推荐使用流程

1. 发送安装指令（见下方），让 Agent 自己把仓库装进 skills 目录。
2. 安装后 Agent 会先展示使用条款，回复“已阅读并同意”。
3. 发送小黑盒帖子分享链接或视频直链，Agent 会调用 CLI 保存到本地并返回路径。

支持自动加载 SKILL.md 的工具可以把仓库放到自己的 skills 目录（例如 `~/.claude/skills/heybox-video` 或 `~/.agents/skills/heybox-video`）；不能执行 git 的工具可以直接上传/解压本仓库，保证 `SKILL.md` 在目录根层即可。只要运行环境能执行 Python，安装后就能通过 CLI 下载。

### 给 AI 怎么说

让 Agent 直接安装并激活技能：

```text
帮我安装这个通用 skill：https://github.com/PaidaxingTuT/heybox-video.git
把它克隆到你的 skills 目录（目录名 heybox-video），阅读 SKILL.md 并准备好依赖。
安装完成后按 SKILL.md 的激活流程执行。
```

如果 Agent 不能执行 git（例如手机上支持上传技能包的豆包工作等工具）：

```text
帮我安装并激活这个技能包（见附件），按里面的 SKILL.md 执行，先把使用条款给我看。
```

已安装好之后，日常使用只需要：

```text
使用 heybox-video 技能，下载这个视频到本地：
<粘贴小黑盒帖子分享链接或视频直链>
```

想指定保存目录，在末尾加一句：

```text
保存到 D:\Videos
```

### 手动使用 CLI

手动使用前请先阅读 [TERMS.md](TERMS.md)。

```bash
cd backend
uv sync
uv run cli.py "<小黑盒帖子分享链接或视频直链>" -o "<保存目录>"
```

CLI 会自动识别小黑盒帖子链接（解析后下载）和常见视频直链（直接下载）。省略 `-o` 时视频默认保存到仓库根目录的 `downloads/`；成功后会输出保存文件的绝对路径（帖子链接还会输出标题和简介）。解析时如果触发验证码，AI 会提示你在弹出的浏览器窗口里完成验证（保持它的命令运行即可）。

## 解析接口

网站 footer 的「接口文档」链接可打开站内悬浮窗，查看 GET / POST 调用方式与返回格式。

```bash
curl "http://127.0.0.1:9003/api/parse?url=https%3A%2F%2Fapi.xiaoheihe.cn%2Fv3%2Fbbs%2Fapp%2Flink%2Ftree%3Flink_id%3D123456"
curl -X POST "http://127.0.0.1:9003/api/parse" -H "Content-Type: application/json" -d '{"url":"https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456"}'
```

两种调用方式共用解析逻辑。成功时返回 `video_url`、`meta`（可能包含 `title`、`description`）和 `source`；触发验证码或冷却时返回 `captcha_required: true`、`message`、`url`，冷却时还包含 `cooldown` 秒数。无效链接返回 HTTP 400，未找到视频返回 404，解析异常返回 500。示例链接中的 `link_id` 需替换为真实帖子 ID。

## 当前解析流程

后端采用“两段式”解析：

1. 先走轻量 HTTP fast path，不启动浏览器。
2. 如果 fast path 已经拿到视频直链，直接返回结果。
3. 如果 fast path 没抓到视频，才回退到浏览器 worker。
4. 默认浏览器后端是 `nodriver`，并且会先尝试无头模式。
5. 只有遇到验证码、人工验证或类似风控场景时，才会升级为有头浏览器窗口。

这意味着：

- 正常可解析的链接，不会一上来就弹浏览器。
- 同一个链接是否触发风控是实时变化的，不能永久假设某条链接一定安全。
- 浏览器阶段拿到的 cookie / storage 会回写到本地会话文件，后续 fast path 会优先复用。

## 安装说明

项目当前依赖：

- `fastapi`
- `uvicorn`
- `requests`
- `nodriver`
- `playwright`

如果你是新增依赖，推荐使用：

```bash
uv add <package>
```

## 配置

可通过环境变量覆盖以下配置：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `HEYBOX_HOST` | `127.0.0.1` | 监听地址 |
| `HEYBOX_PORT` | `9003` | 监听端口 |
| `HEYBOX_BROWSER_BACKEND` | `nodriver` | 浏览器回退后端，可选 `nodriver` / `playwright` |

其余参数位于 [backend/config.py](backend/config.py)，例如：

- `PLAYWRIGHT_HEADLESS`
- `PLAYWRIGHT_TIMEOUT`
- `CAPTCHA_MANUAL_TIMEOUT`
- `CAPTCHA_COOLDOWN`

## 验证码与风控

小黑盒的风控不是固定的，同一个帖子可能现在能解析，稍后又触发验证。

当前策略是：

- fast path 先尝试，不命中就回退浏览器。
- 浏览器优先无头运行，尽量不打扰使用。
- 检测到验证码时，才打开可见窗口等待人工处理。
- 验证失败或超时后，会进入冷却期，避免持续撞风控。

## 元数据策略

返回结构保持兼容，接口仍然返回：

- `video_url`
- `meta.title`
- `meta.description`
- `captcha_required`
- `cooldown`

元数据提取规则做过收敛：

- 有标题时优先用标题。
- 没有标题时回退到简介。
- 不再把评论区内容当作帖子简介。

## 项目结构

```text
heybox-video/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── main.py
│   ├── scraper.py
│   ├── heybox_fast.py
│   ├── heybox_browser_nodriver.py
│   ├── heybox_browser_playwright.py
│   ├── cli.py
│   ├── routes/
│   │   └── parse.py
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── start.bat
├── SKILL.md
├── TERMS.md
└── README.md
```

## 说明

- 帖子解析仅支持 `xiaoheihe.cn` 相关帖子分享链接；AI 技能和 CLI 额外支持常见视频直链下载。
- 服务启动时只检查依赖可用性，不会主动拉起浏览器。
- 浏览器仅作为回退链路使用，不是所有请求都会经过浏览器。
- 视频资源版权归小黑盒及原作者所有，请勿用于商业用途。

## License

MIT
