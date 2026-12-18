# Heybox Video

把小黑盒帖子分享链接发给 AI 下载视频，或在网页里先预览再下载。

## 快速开始

### 用 AI 下载（推荐）

复制这句话发给 AI 即可安装。

```text
帮我安装这个 Skill https://github.com/PaidaxingTuT/heybox-video/blob/master/SKILL.md
```

阅读 AI 发来的[使用条款](TERMS.md)，同意后回复「已阅读并同意」。接着发小黑盒帖子链接或视频直链，下载完成后 AI 会告诉你文件保存在哪里。

想指定保存位置，可以在发链接时加一句「保存到 `D:\Videos`」。

### 在网页里预览和下载

Windows 用户双击 `start.bat`。也可以在项目根目录用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 启动网页版。

```bash
cd backend
uv run main.py
```

打开 [网页版](http://127.0.0.1:9003)，粘贴小黑盒帖子分享链接，点击「解析」即可预览和下载。遇到验证码时，在弹出的浏览器窗口里完成验证。

### 用命令行下载

在项目根目录运行以下命令，把引号里的内容换成小黑盒帖子链接或视频直链。

```bash
cd backend
uv run cli.py "你的链接"
```

视频默认保存在项目根目录的 `downloads/`。在命令末尾加上 `-o "D:\Videos"` 可指定保存目录。

## 开发者参考

启动网页版后，点击页面底部的「接口文档」查看 `GET /api/parse` 和 `POST /api/parse` 的调用示例。端口和浏览器设置见 [backend/config.py](backend/config.py)。

仅下载你有权保存的内容，请勿用于商业用途。代码采用 MIT 许可证。
