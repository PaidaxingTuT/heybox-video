---
name: heybox-video
description: 通用视频下载技能：激活后先引导用户阅读使用条款，再解析小黑盒（Heybox / xiaoheihe.cn）帖子分享链接或下载视频直链并保存到本地。适用于用户发送小黑盒帖子链接、视频直链，或要求安装/使用 heybox-video 技能时。
---

# Heybox Video（小黑盒视频下载）

本技能是通用 SKILL，适用于 Codex、Claude Code、pi、豆包工作等支持 `SKILL.md` 的 Agent 工具。通过 `backend/cli.py` 直接解析或下载视频并保存到本地，**不需要启动 FastAPI / 前端网页服务**。

## 激活流程（必须遵守）

1. 本技能被激活或首次使用时，先读取并**完整展示**技能目录下的 `TERMS.md`（或下方“使用条款”一节）给用户阅读。
2. 等待用户明确回复“已阅读 / 同意 / 继续”等确认。**在用户确认之前，不要解析或下载**；即使用户第一条消息已经带了链接，也要先展示条款，确认后再处理该链接。
3. 用户确认后，提示用户发送小黑盒帖子分享链接或视频直链；如果确认前已经提供链接，直接在确认后处理它。
4. 同一会话内已经确认过条款，后续下载不需要重复展示；新的会话或重新激活时仍需重新展示。

## 使用条款

完整条款见 `TERMS.md`（两者内容一致）。激活时必须展示：

1. **用途限制**：本工具仅用于个人学习、研究与备份你有权保存的内容，不得用于商业用途、批量抓取、传播侵权内容或其他违法违规用途。
2. **版权归属**：通过本工具获取的视频、标题、简介等内容，其版权归小黑盒及原作者所有。未经授权，请勿转载、二次分发或用于商业用途。
3. **平台规则**：本工具依赖小黑盒的公开页面或接口进行解析，可能因平台规则调整、验证码或风控而失败或进入冷却。请遵守平台规则，不要绕过验证码、恶意高频请求或干扰平台正常服务。
4. **本地运行与隐私**：本工具在本机或你指定的 Agent 运行环境中执行，不会主动上传你的链接或下载内容；访问小黑盒及其 CDN 时仍受相关平台自身隐私政策约束。
5. **免责声明**：本工具按“现状”提供，不保证可用性、准确性或时效性。因使用本工具产生的任何直接或间接损失、版权纠纷或平台处罚，由使用者自行承担。
6. **合规责任**：使用者应确保自己的使用行为符合所在地法律法规及平台规则。如不同意上述条款，请停止使用本工具。

## 支持哪些链接

- **小黑盒帖子分享链接**：`xiaoheihe.cn` 域名且路径包含 `/bbs/`，例如 `https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=...`。CLI 会调用解析器提取视频直链（优先轻量 HTTP，失败时回退浏览器）。
- **视频直链**：以 `.mp4` / `.mov` / `.m3u8` / `.webm` / `.mkv` / `.flv` 结尾的 http/https 链接。CLI 直接下载，不需要经过小黑盒解析。
- 其他普通网页或未知格式链接不支持。如果遇到没有常见扩展名的视频直链，可先确认响应为视频内容（`Content-Type: video/...`），再用 `curl -L` 或 Python `requests` 流式下载到目标目录，并确认文件非空。

## 执行下载

以下命令中的 `<REPO>` 指本 `SKILL.md` 所在仓库的根目录（`backend/cli.py` 的上一级目录）。

1. **首次运行先准备依赖**（只需一次）：

   ```bash
   cd "<REPO>/backend"
   uv sync
   ```

   如果没有 `uv`，使用 Python 3.12+ 创建虚拟环境并安装 `backend/requirements.txt`：

   ```bash
   cd "<REPO>/backend"
   python -m venv .venv
   # Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
   # macOS/Linux: .venv/bin/python -m pip install -r requirements.txt
   ```

   给 agent 的指令：优先使用 `uv`，只有 `uv` 不存在时才回退到 venv / pip。**不要启动 `main.py`、uvicorn 或前端服务。**

2. **用 CLI 解析或下载**：

   ```bash
   cd "<REPO>/backend"
   uv run cli.py "<小黑盒帖子分享链接或视频直链>" -o "<保存目录>"
   ```

   - CLI 会自动识别链接类型：小黑盒帖子链接走解析器，常见视频直链直接下载。
   - `-o` / `--output` 是保存目录；省略时默认保存到 `<REPO>/downloads/`。
   - 用户指定了保存位置时务必传入 `-o`（推荐绝对路径）。目录不存在会自动创建。
   - 如果使用回退的 venv，把 `uv run cli.py` 换成 `.venv\Scripts\python.exe cli.py`（Windows）或 `.venv/bin/python cli.py`（macOS/Linux）。

3. **读取输出并交付**：

   成功时 stdout 包含：

   ```text
   已保存: <视频文件的绝对路径>
   标题: <帖子标题，可能没有>
   简介: <帖子简介，可能没有>
   ```

   把保存路径告诉用户；必要时确认文件存在且大小大于 0。

## 重要注意事项

- **超时**：解析帖子链接可能走轻量 HTTP（很快），也可能回退到浏览器；触发验证码时浏览器会等待人工处理，最长约 60 秒，下载耗时取决于视频大小。执行 CLI 时请设置足够长的命令超时（至少 180 秒；大文件或慢网络需更久），不要用几秒的默认超时，也不要在等待期间终止进程。
- **验证码 / 风控**（仅帖子解析链路）：
  - 默认浏览器后端是 `nodriver`，先无头尝试；检测到验证码才升级为有头窗口，并打开可见浏览器等待用户操作。
  - 如果看到浏览器窗口弹出或 CLI 提示触发验证，请告诉用户在打开的浏览器窗口中完成验证，并保持命令运行等待结果。
  - 不要尝试绕过或自动识别验证码；不要为了重试反复启动新进程。
  - 若输出包含“冷却中，请 N 秒后重试”，等待 N 秒后再重试一次，不要连续重试。
  - 若提示“触发小黑盒验证码或风控”，告知用户稍后重试或使用网页端手动下载。
- **不要启动 Web 服务**：此流程不需要 `start.bat`、`uv run main.py` 或 `http://127.0.0.1:9003`。除非用户明确要求网页 UI / HTTP API，否则不要启动服务。
- **链接校验**：无效链接、空链接、不是小黑盒帖子也不是受支持视频直链的链接会直接报错，不要重试，向用户确认链接。
- **浏览器依赖**：
  - 默认 `HEYBOX_BROWSER_BACKEND=nodriver`，回退到浏览器时需要系统已安装 Chrome / Chromium。
  - 如改用 `HEYBOX_BROWSER_BACKEND=playwright`，需要先执行 `uv run playwright install chromium`。
  - 在无桌面环境的 Linux / 云端沙箱中，轻量 HTTP 路径仍可直接使用；需要浏览器回退时可执行 `uv run playwright install chromium`，并用 `HEYBOX_BROWSER_BACKEND=playwright HEYBOX_HEADLESS=1` 运行 CLI（无桌面环境无法人工处理验证码，遇到风控会失败）。
  - 环境变量可覆盖配置：`HEYBOX_BROWSER_BACKEND`、`HEYBOX_HEADLESS`、`HEYBOX_BROWSER_IDLE_TIMEOUT` 等（见 `backend/config.py`）。默认不要设置 `HEYBOX_HEADLESS=1`，否则触发验证码时无法弹出窗口供人工处理。
- **失败退出码**：CLI 失败时退出码非 0，错误信息输出到 stderr。

## 示例

用户首次激活后，先展示使用条款；用户确认后发送帖子链接：

```text
https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456
```

执行：

```bash
cd "<REPO>/backend"
uv run cli.py "https://api.xiaoheihe.cn/v3/bbs/app/link/tree?link_id=123456" -o "D:/Videos"
```

输出：

```text
已保存: D:\Videos\123456-帖子标题.mp4
标题: 帖子标题
```

用户发送视频直链时：

```bash
cd "<REPO>/backend"
uv run cli.py "https://cdn.example.com/video/clip.mp4" -o "D:/Videos"
```

输出：

```text
已保存: D:\Videos\clip.mp4
```

（实际文件名和元数据以命令输出为准。）
