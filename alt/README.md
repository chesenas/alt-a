# alt.fun 新底池监控 Bot

每 15 秒轮询 [alt.fun assets API](https://api.alt.fun/api/v1/assets)，只监控 `data.underlying` 里的 `symbol`。发现新 symbol 时通过 Telegram 推送告警。

## 功能

- 轮询 `GET https://api.alt.fun/api/v1/assets`（无需 Header）
- 仅解析 `response["data"]["underlying"]` → 每个条目的 `symbol`
- 本地 `known_symbols.json` 持久化已知 symbol，重启不重复告警
- 首次启动只做基线写入，不对已有 symbol 群发历史通知

## 本地运行

### 1. 创建 Telegram Bot

1. 在 Telegram 搜索 [@BotFather](https://t.me/BotFather)
2. 发送 `/newbot`，按提示创建 Bot，复制 **Bot Token**

### 2. 获取 Chat ID

1. 给你的 Bot 发一条任意消息（例如 `hi`）
2. 浏览器打开（把 `YOUR_BOT_TOKEN` 换成真实 token）：

   ```
   https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
   ```

3. 在返回 JSON 里找到 `"chat":{"id":123456789}`，这个数字就是 **Chat ID**

### 3. 安装与启动

```bash
cd alt
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入 TELEGRAM_BOT_TOKEN 和 TELEGRAM_CHAT_ID
python main.py
```

## 环境变量

| 变量 | 必填 | 说明 |
|------|------|------|
| `TELEGRAM_BOT_TOKEN` | 是 | BotFather 提供的 Token |
| `TELEGRAM_CHAT_ID` | 是 | 接收告警的聊天 ID（用户或群组） |

`.env` 示例见 [.env.example](.env.example)。

## Telegram 消息示例

```
alt 🚨 【新底池上线！】可以立刻创建 altcoin
Symbol: xyz:XYZ100
```

## Railway 部署（推荐）

### 1. 准备代码仓库

将本项目推送到 GitHub（或 GitLab）私有/公开仓库均可。

### 2. 在 Railway 创建项目

1. 打开 [railway.app](https://railway.app) 并登录
2. **New Project** → **Deploy from GitHub repo**
3. 选择本仓库，Railway 会自动检测 Python 项目

### 3. 配置启动命令

在 Service → **Settings** → **Deploy**：

- **Start Command**（如未自动识别）：

  ```
  python main.py
  ```

- **Root Directory**：若仓库根目录就是本项目，留空即可

### 4. 添加环境变量

Service → **Variables** → **Raw Editor**，添加：

```env
TELEGRAM_BOT_TOKEN=你的_bot_token
TELEGRAM_CHAT_ID=你的_chat_id
```

保存后 Railway 会自动重新部署。

### 5. 持久化 symbol 状态（可选但推荐）

默认情况下容器重启会丢失 `known_symbols.json`，首次轮询会重新建立基线（不会误报历史 symbol，但会丢失「已见过」的精确记录）。

若希望重启后仍保留状态：

1. Service → **Volumes** → **Add Volume**
2. Mount Path 填：`/app`（或与 `main.py` 同目录）
3. 确保 `known_symbols.json` 写在挂载目录内

本项目将状态文件写在 `main.py` 所在目录，挂载项目根目录即可。

### 6. 查看日志

**Deployments** → 最新部署 → **View Logs**，应看到类似：

```
2026-05-17 12:00:00 [INFO] Starting alt.fun underlying monitor (poll every 15s)
2026-05-17 12:00:01 [INFO] Baseline seeded with 12 symbol(s), no alerts on first run
```

## Render 部署（备选）

1. [render.com](https://render.com) → **New** → **Background Worker**
2. 连接 GitHub 仓库
3. **Build Command**：`pip install -r requirements.txt`
4. **Start Command**：`python main.py`
5. **Environment** 中添加 `TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`
6. 创建并部署；在 **Logs** 中确认轮询正常

## 项目结构

```
alt/
├── main.py              # 主程序
├── requirements.txt
├── .env.example
├── known_symbols.json   # 运行时生成（已 gitignore）
└── README.md
```

## API 说明

仅使用官方返回结构中的字段：

```json
{
  "status": "success",
  "data": {
    "underlying": [
      {"symbol": "HYPE", "price": "42.2385"},
      {"symbol": "xyz:XYZ100", "price": null}
    ]
  }
}
```

不监控 `leveragedTokens` 或其他字段。

## 许可

MIT — 按需自用即可。
