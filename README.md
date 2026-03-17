# doc2obsidian

ドキュメント（PDF 等）をパースし、LLM を用いて Obsidian 用マークダウンに変換する API。

## 機能

- ドキュメントからのテキスト抽出（kreuzberg）
- LLM による Obsidian フォーマットへの変換（YAML frontmatter / callouts / 内部リンク / LaTeX 数式）
- LLM によるドキュメント要約（オプション）
- 長文ドキュメントの自動チャンキング（map-reduce）
- 非同期タスクキュー（arq + Redis）によるジョブ管理
- ファイルアップロード対応の REST API（FastAPI）
- OpenAI / Ollama を環境変数で切替可能

## セットアップ

```bash
uv sync
```

## 起動

### Docker Compose（推奨）

```bash
cp .env.example .env
# .env を編集して OPENAI_API_KEY 等を設定
docker compose up -d
```

Swagger UI: http://localhost:8000/docs

### ローカル開発

Redis が必要です。

```bash
# Redis 起動（例: brew）
brew services start redis

# worker 起動
uv run arq doc2obsidian.worker.WorkerSettings &

# API 起動
OPENAI_API_KEY=sk-... uv run uvicorn doc2obsidian.api.app:app --reload
```

Ollama を使う場合は `DOC2OBSIDIAN_LLM=ollama` を設定してください。

## API

### `POST /api/v1/convert`

ドキュメントファイルをアップロードし、変換ジョブをキューに投入する。

**リクエスト**: `multipart/form-data`

| フィールド | 型 | 説明 |
|---|---|---|
| `file` | UploadFile | 変換対象のドキュメント（PDF 等） |
| `summarize` | bool (query) | `true` で要約版を生成（デフォルト: `false`） |

**レスポンス**: `202 Accepted`

```json
{
  "job_id": "abc123",
  "status": "queued"
}
```

```bash
# ジョブ投入
curl -F file=@paper.pdf http://localhost:8000/api/v1/convert

# 要約モードで投入
curl -F file=@paper.pdf "http://localhost:8000/api/v1/convert?summarize=true"
```

### `GET /api/v1/jobs/{job_id}`

ジョブのステータスと結果を取得する。

**レスポンス**: `application/json`

```json
{
  "job_id": "abc123",
  "status": "complete",
  "result": {
    "markdown": "---\ntitle: ...\ntags: [...]\n---\n# ...",
    "source_filename": "paper.pdf",
    "mime_type": "application/pdf",
    "metadata": {}
  },
  "error": null
}
```

| `status` | 説明 |
|---|---|
| `queued` | キュー待ち |
| `in_progress` | 処理中 |
| `complete` | 完了（`result` に結果） |
| `failed` | 失敗（`error` にメッセージ） |
| `not_found` | ジョブが存在しない |

## 環境変数

| 変数名 | 説明 | デフォルト |
|---|---|---|
| `DOC2OBSIDIAN_LLM` | LLM プロバイダ (`openai` / `ollama`) | `openai` |
| `LOG_LEVEL` | ログレベル | `INFO` |

**OpenAI**

| 変数名 | 説明 | デフォルト |
|---|---|---|
| `OPENAI_API_KEY` | API キー（必須） | - |
| `OPENAI_MODEL` | モデル名 | `gpt-4o` |
| `OPENAI_BASE_URL` | API Base URL | OpenAI デフォルト |

**Ollama**

| 変数名 | 説明 | デフォルト |
|---|---|---|
| `OLLAMA_MODEL` | モデル名 | `llama3` |
| `OLLAMA_BASE_URL` | サーバー URL | `http://localhost:11434` |

**Redis**

| 変数名 | 説明 | デフォルト |
|---|---|---|
| `REDIS_HOST` | Redis ホスト | `localhost` |
| `REDIS_PORT` | Redis ポート | `6379` |

## プロジェクト構成

```text
src/doc2obsidian/
├── api/
│   ├── app.py          # FastAPI アプリケーション（lifespan で arq pool 管理）
│   ├── deps.py         # 依存注入（Pipeline / arq pool）
│   ├── routes/
│   │   └── convert.py  # 変換・ジョブステータスエンドポイント
│   └── schema/
│       └── convert.py  # リクエスト・レスポンススキーマ
├── core/
│   ├── config.py       # Redis / アップロードディレクトリ設定
│   ├── logging.py      # ロギング設定
│   ├── parser.py       # ドキュメントパーサー（抽象 + kreuzberg 実装）
│   ├── prompts.py      # LLM プロンプトテンプレート
│   ├── llm.py          # Obsidian 変換器（抽象 + LangChain 実装）
│   └── pipeline.py     # パース → 変換パイプライン
└── worker.py           # arq ワーカー（タスク定義 + WorkerSettings）
```

## 開発

```bash
# フォーマット + lint
uv run poe check
```
