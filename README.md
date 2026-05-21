# Douyin Content Review Assistant

一个面向内容创作者的抖音数据复盘助手。它会把抖音作品数据拉到本地 SQLite，再同步到飞书多维表格、生成 Obsidian 复盘文件，并调用 AI 输出每日复盘与选题建议。

## 功能说明

- 抖音 OAuth 授权与 token 保存
- 抖音作品与每日指标同步到 SQLite
- 自动计算互动率、点赞率、评论率、分享率、收藏率、转粉率
- 飞书多维表格同步
- 飞书人工补录字段 `content_type`、`topic`、`hook` 回流本地
- AI 每日复盘与明日选题建议
- Obsidian Markdown 导出
- CLI 与 APScheduler 定时任务

## 安装步骤

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## 配置 `.env`

至少需要配置：

```env
DOUYIN_CLIENT_KEY=
DOUYIN_CLIENT_SECRET=
DOUYIN_REDIRECT_URI=http://localhost:8000/douyin/callback

FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_APP_TOKEN=

AI_API_KEY=
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4.1-mini
```

## 配置飞书多维表格

编辑 [config/feishu.yaml](/Volumes/workspace/vibe_coding/douyin_vedio_data_acquire/config/feishu.yaml)：

- 填写 `app_id`、`app_secret`、`app_token`
- 为 `posts`、`metrics`、`ai_reviews`、`topics` 配置各自 `table_id`

建议在飞书作品库中保留以下人工补录字段：

- `内容类型`
- `选题`
- `开头钩子`

这三个字段允许手动补录。因为抖音 API 无法稳定直接识别内容类型和钩子，后续 AI 分析会依赖这些字段。程序同步时不会用空值覆盖人工补录字段。

## 配置 Obsidian 路径

编辑 [config/obsidian.yaml](/Volumes/workspace/vibe_coding/douyin_vedio_data_acquire/config/obsidian.yaml)：

```yaml
vault_path: "/Users/yourname/ObsidianVault"
review_dir: "200_Content/内容复盘/抖音数据复盘"
```

## 如何运行抖音授权

1. 先启动回调服务：

```bash
uvicorn src.api.auth_server:app --reload
```

2. 生成授权链接：

```bash
python -m src.main auth-url
```

3. 浏览器打开链接，完成授权后，回调接口会把 `access_token`、`refresh_token`、`open_id` 保存到 SQLite。

## 如何同步数据

```bash
python -m src.main sync-douyin --date 2026-05-21
```

## 如何同步飞书

```bash
python -m src.main sync-feishu --date 2026-05-21
```

重复运行会按唯一键更新，不会重复新增。

## 如何同步飞书人工补录字段

```bash
python -m src.main sync-feishu-manual-fields
```

## 如何生成 AI 复盘

```bash
python -m src.main ai-review --date 2026-05-21
```

## 如何生成 Obsidian Markdown

```bash
python -m src.main export-obsidian --date 2026-05-21
```

## 一键执行完整流程

```bash
python -m src.main run-daily --date 2026-05-21
```

## 定时任务

```bash
python -m src.main run-scheduler
```

默认从 [config/settings.yaml](/Volumes/workspace/vibe_coding/douyin_vedio_data_acquire/config/settings.yaml) 读取 cron 配置。

## 常见问题

- `auth-url` 报缺少抖音配置：检查 `.env` 中的 `DOUYIN_CLIENT_KEY`、`DOUYIN_CLIENT_SECRET`。
- 飞书写入失败：检查 `app_token`、`table_id`、字段名是否与代码映射一致。
- AI 返回非 JSON：程序会尝试提取 JSON；仍失败时会保留原始文本。
- `content_type`、`topic`、`hook` 丢失：确认飞书作品库字段名正确，且不要把人工值留空后覆盖。
# douyin_vediodata_acquire
