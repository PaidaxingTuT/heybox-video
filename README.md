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

### 用 AI 下载（推荐）

把下面这句话直接发给 Agent（Codex、Claude Code、pi、豆包工作等都可以）：

```text
帮我安装这个 skill：
https://github.com/PaidaxingTuT/heybox-video/blob/master/SKILL.md
```

Agent 会先读取 `SKILL.md`，按里面的安装说明用 git 克隆整个仓库（`backend/`、`TERMS.md` 等都要有，不能只保存 `SKILL.md`）、安装依赖并激活。

接下来实际流程是这样：

1. **先看条款**：Agent 安装好后，会先把 [TERMS.md](TERMS.md) 里的使用条款发给你。回复“已阅读并同意”。
2. **再发链接**：把小黑盒帖子分享链接或视频直链发给它，同时可以告诉它保存到哪里，例如：

   ```text
   保存到 D:\Videos
   <粘贴小黑盒帖子分享链接或视频直链>
   ```

   不指定目录也可以，默认保存到仓库根目录的 `downloads` 文件夹。

3. **拿本地文件**：Agent 会调用 `backend/cli.py` 下载，完成后把保存路径发给你，例如：

   ```text
   已保存: D:\Videos\123456-帖子标题.mp4
   ```

也可以把安装、保存目录和链接一次发给 Agent（它仍会先让你确认条款，确认后再下载）：

```text
帮我安装这个 skill：
https://github.com/PaidaxingTuT/heybox-video/blob/master/SKILL.md
然后把这个视频保存到 D:\Videos：
<粘贴小黑盒帖子分享链接或视频直链>
```

装好之后，以后只需要说：

```text
使用 heybox-video 技能，把这个视频保存到 D:\Videos：
<粘贴小黑盒帖子分享链接或视频直链>
```

用 AI 下载不需要启动网页服务，也不用打开 `http://127.0.0.1:9003`。

### 直接用 CLI

先阅读 [TERMS.md](TERMS.md)，然后在项目根目录执行：

```bash
cd backend
uv sync
uv run cli.py "<小黑盒帖子分享链接或视频直链>" -o "D:\Videos"
```

- CLI 会自动识别链接：小黑盒帖子链接会先解析出视频直链再下载，常见视频直链（mp4 / mov / m3u8 / webm / mkv / flv）直接下载。
- 不传 `-o` 时保存到仓库根目录的 `downloads/`。
- 成功后会打印 `已保存: <绝对路径>`，帖子链接还会带标题和简介。
- 解析帖子时如果弹出浏览器验证码，在弹出的窗口里完成验证即可，不要关闭命令。

### 启动网页版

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
