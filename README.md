# doc2obsidian

ドキュメント（PDF 等）をパースし、LLM を用いて Obsidian 用マークダウンに変換する API。

## 機能

- ドキュメントからのテキスト抽出（kreuzberg）
- LLM による Obsidian フォーマットへの変換（YAML frontmatter / callouts / 内部リンク / LaTeX 数式）
- LLM によるドキュメント要約（オプション）
- ファイルアップロード対応の REST API（FastAPI）
- OpenAI / Ollama を環境変数で切替可能

## セットアップ

```bash
uv sync
```

## 起動

### OpenAI を使う場合

```bash
OPENAI_API_KEY=sk-... uv run uvicorn doc2obsidian.api.app:app --reload
```

### Ollama（ローカル LLM）を使う場合

```bash
DOC2OBSIDIAN_LLM=ollama DOC2OBSIDIAN_MODEL=llama3 uv run uvicorn doc2obsidian.api.app:app --reload
```

Swagger UI: http://localhost:8000/docs

## API

### `POST /api/v1/convert`

ドキュメントファイルをアップロードし、Obsidian マークダウンを取得する。

**リクエスト**: `multipart/form-data`

| フィールド | 型 | 説明 |
|---|---|---|
| `file` | UploadFile | 変換対象のドキュメント（PDF 等） |
| `summarize` | bool (query) | `true` で要約も生成（デフォルト: `false`） |

```bash
# 変換のみ
curl -F file=@paper.pdf http://localhost:8000/api/v1/convert

# 変換 + 要約
curl -F file=@paper.pdf "http://localhost:8000/api/v1/convert?summarize=true"
```

**レスポンス**: `application/json`

```json
{
  "markdown": "---\ntitle: ...\ntags: [...]\n---\n# ...",
  "summary": "要約テキスト（summarize=true の場合のみ、それ以外は null）",
  "source_filename": "paper.pdf",
  "mime_type": "application/pdf",
  "metadata": {}
}
```

## 環境変数

| 変数名 | 説明 | デフォルト |
|---|---|---|
| `DOC2OBSIDIAN_LLM` | LLM プロバイダ (`openai` / `ollama`) | `openai` |
| `DOC2OBSIDIAN_MODEL` | モデル名 | `gpt-4o` / `llama3` |
| `DOC2OBSIDIAN_BASE_URL` | LLM API の Base URL | プロバイダのデフォルト |
| `OPENAI_API_KEY` | OpenAI API キー | - |

## プロジェクト構成

```text
src/doc2obsidian/
├── api/
│   ├── app.py          # FastAPI アプリケーション
│   ├── deps.py         # 依存注入（Pipeline 構築）
│   ├── routes/
│   │   └── convert.py  # 変換エンドポイント
│   └── schema/
│       └── convert.py  # リクエスト・レスポンススキーマ
└── core/
    ├── parser.py        # ドキュメントパーサー（抽象 + kreuzberg 実装）
    ├── prompts.py       # LLM プロンプトテンプレート
    ├── llm.py           # Obsidian 変換器（抽象 + LangChain 実装）
    └── pipeline.py      # パース → 変換パイプライン
```

## 開発

```bash
# フォーマット + lint
uv run poe check
```
