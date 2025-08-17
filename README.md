# OpenAI Billing Batch Processor

OpenAI利用料金を日次で取得し、BigQueryに保存するPythonバッチシステムです。

## 機能

- **OpenAI Costs API**から利用料金データを自動取得
- **プロジェクト別フィルタリング**対応
- **Google Secret Manager**による安全なAPIキー管理
- BigQueryへのデータ自動保存（現在は無効化）
- 詳細な**Line Item別**コスト分析
- スケジュール実行対応
- ログ記録とエラーハンドリング
- 重複データの自動削除と再挿入
- **ページング対応**による大量データ取得

## プロジェクト構造

```
openai_billing_batch/
├── src/                          # メインソースコード
│   ├── core/                     # コアアプリケーションロジック
│   │   ├── batch_processor.py    # メインバッチ処理
│   │   └── exceptions.py         # カスタム例外
│   ├── clients/                  # 外部API クライアント
│   │   ├── openai_client.py      # OpenAI API クライアント
│   │   ├── bigquery_client.py    # BigQuery クライアント
│   │   └── secret_manager.py     # Secret Manager クライアント
│   ├── config/                   # 設定管理
│   │   └── config.py             # アプリケーション設定
│   ├── scripts/                  # 実行可能スクリプト
│   │   ├── run.py                # メインエントリーポイント
│   │   ├── get_august_data.py    # 8月データ取得スクリプト
│   │   └── get_august_default_project.py  # プロジェクト別データ取得
│   └── utils/                    # ユーティリティ機能
│       └── utils.py              # 共通ユーティリティ
├── tests/                        # テストファイル
├── examples/                     # 設定例とサンプル
│   └── crontab.example           # Cron設定例
├── docs/                         # ドキュメント
├── .env.example                  # 環境変数テンプレート
├── .gitignore                    # Git除外設定
├── requirements.txt              # Python依存関係
└── README.md                     # プロジェクトドキュメント
```

## システム要件

- Python 3.8以上
- [uv](https://docs.astral.sh/uv/) (推奨パッケージマネージャー)
- Google Cloud Platform アカウント
- OpenAI API アクセス
- BigQuery API 有効化

## セットアップ

### 1. 依存関係のインストール

#### uvを使用する場合（推奨）

```bash
# uvのインストール（まだインストールしていない場合）
curl -LsSf https://astral.sh/uv/install.sh | sh

# プロジェクトのセットアップ（仮想環境作成と依存関係インストール）
uv sync

# 開発依存関係も含めてインストール
uv sync --extra dev
```

#### 従来のpipを使用する場合

```bash
# 仮想環境の作成
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# または
venv\Scripts\activate  # Windows

# 依存関係のインストール
pip install -e .

# テスト依存関係も含める場合
pip install -e ".[test]"

# 開発依存関係も含める場合
pip install -e ".[dev]"
```

### 2. 環境変数の設定

`.env`ファイルを作成し、必要な値を設定してください。

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-proj-your-api-key-here
OPENAI_ADMIN_API_KEY=sk-admin-your-admin-api-key-here
OPENAI_ORGANIZATION_ID=org-your-organization-id
USE_ADMIN_KEY_FOR_USAGE=true

# Google Secret Manager (推奨)
USE_SECRET_MANAGER=true
SECRET_MANAGER_PROJECT_ID=your-gcp-project-number
OPENAI_API_KEY_SECRET_ID=open_ai_api_key

# BigQuery Configuration
BIGQUERY_PROJECT_ID=your-gcp-project-number
BIGQUERY_DATASET_ID=openai_billing
BIGQUERY_TABLE_ID=daily_usage

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE_PATH=logs/openai_billing.log
```

**必須の環境変数：**
- `OPENAI_API_KEY` または `OPENAI_ADMIN_API_KEY`: OpenAI APIキー（Admin権限推奨）
- `OPENAI_ORGANIZATION_ID`: OpenAI組織ID
- `SECRET_MANAGER_PROJECT_ID`: GCPプロジェクト番号
- `BIGQUERY_PROJECT_ID`: GCPプロジェクトID

### 3. Google Cloud認証の設定

Application Default Credentialsを設定：

```bash
# Google Cloud SDKでログイン
gcloud auth application-default login

# または環境変数で指定
export GOOGLE_APPLICATION_CREDENTIALS="/home/user/.config/gcloud/application_default_credentials.json"
```

### 4. Secret Managerの設定（推奨）

Google Cloud Secret ManagerにOpenAI APIキーを安全に保存：

```bash
# Secret Managerに APIキーを追加
echo "sk-admin-your-api-key" | gcloud secrets create open_ai_api_key --data-file=- --project=your-project-id

# または新しいバージョンを追加
echo "sk-admin-your-api-key" | gcloud secrets versions add open_ai_api_key --data-file=- --project=your-project-id
```

## 使用方法

### 基本的な使用方法

#### uvを使用する場合（推奨）

```bash
# 前日のデータを取得
uv run python src/scripts/run.py

# 特定の日付のデータを取得
uv run python src/scripts/run.py --date 2025-08-14

# または、スクリプトエントリーポイントを使用
uv run openai-billing
```

#### 従来のpythonを使用する場合

```bash
# 仮想環境をアクティベート
source venv/bin/activate

# 前日のデータを取得
python3 src/scripts/run.py

# 特定の日付のデータを取得
python3 src/scripts/run.py --date 2025-08-14
```

### 8月の全データを取得

```bash
# uvを使用する場合
uv run python src/scripts/get_august_data.py
uv run python src/scripts/get_august_default_project.py

# 従来のpythonを使用する場合
python3 src/scripts/get_august_data.py
python3 src/scripts/get_august_default_project.py
```

### スケジュール実行

```bash
# uvを使用する場合
uv run python src/scripts/run.py --schedule
uv run python src/scripts/run.py --schedule --time 03:30

# 従来のpythonを使用する場合
python3 src/scripts/run.py --schedule
python3 src/scripts/run.py --schedule --time 03:30
```

### Cron設定

crontabに登録して定期実行：

```bash
# crontab設定例をコピー
cp examples/crontab.example mycron
# パスを修正してから登録
crontab mycron
```

## データスキーマ

### Costs API データ構造

OpenAI Costs APIから取得されるデータ：

| フィールド名 | 型 | 説明 |
|-------------|-----|------|
| date | DATE | データの日付 |
| object_type | STRING | organization.costs.result |
| start_time | INTEGER | Unix timestamp（開始時刻） |
| end_time | INTEGER | Unix timestamp（終了時刻） |
| amount.value | FLOAT | 費用（USD） |
| amount.currency | STRING | 通貨（usd） |
| line_item | STRING | サービス名（例：gpt-4o-2024-08-06, input） |
| project_id | STRING | OpenAIプロジェクトID |
| created_at | TIMESTAMP | レコード作成日時 |

### Line Item例

取得される主なLine Item：
- `gpt-4o-2024-08-06, input` - GPT-4o入力トークン
- `gpt-4o-2024-08-06, output` - GPT-4o出力トークン  
- `gpt-5-2025-08-07, input` - GPT-5入力トークン
- `gpt-5-2025-08-07, output` - GPT-5出力トークン
- `gpt-5-2025-08-07, cached input` - GPT-5キャッシュ済み入力
- `gpt-4o-mini-2024-07-18, input` - GPT-4o Mini入力トークン
- `o3-mini-2025-01-31, input` - o3-mini入力トークン

## ログ

- ログファイル: `logs/openai_billing.log`
- ログレベル: 環境変数`LOG_LEVEL`で設定（デフォルト: INFO）

## エラーハンドリング

- API呼び出し失敗時の自動リトライ
- 重複データの自動検出と削除
- 詳細なエラーログ出力
- 設定値検証

## トラブルシューティング

### 認証エラー

**OpenAI API認証エラー:**
```
認証エラー: Admin API Keyを確認してください
```
- OpenAI Admin APIキーが正しく設定されているか確認
- 組織ID（`OPENAI_ORGANIZATION_ID`）が正しく設定されているか確認
- APIキーにUsage APIアクセス権限があるか確認

**Secret Manager認証エラー:**
```
Secret not found: open_ai_api_key in project xxxxx
```
- プロジェクト番号（`SECRET_MANAGER_PROJECT_ID`）が正しいか確認
- Secret Manager APIが有効になっているか確認
- Google Cloud認証が正しく設定されているか確認

### Google Cloud認証

```bash
# 認証状態確認
gcloud auth list

# Application Default Credentials設定
gcloud auth application-default login

# プロジェクト確認
gcloud config get-value project
```

### BigQueryエラー
- プロジェクトIDが正しいか確認
- BigQuery APIが有効になっているか確認
- サービスアカウントに適切な権限があるか確認

### データが取得できない
- 指定した日付にデータが存在するか確認
- プロジェクトIDフィルタリングが正しく設定されているか確認
- OpenAI組織IDが正しく設定されているか確認

### Secret Manager設定確認

```bash
# Secret一覧確認
gcloud secrets list --project=your-project-id

# Secret内容確認（バージョン確認）
gcloud secrets versions list open_ai_api_key --project=your-project-id
```

## 実装詳細

### 主要なファイル

**コアロジック (`src/core/`)**:
- `batch_processor.py` - メインバッチ処理ロジック
- `exceptions.py` - カスタム例外クラス

**外部API クライアント (`src/clients/`)**:
- `openai_client.py` - OpenAI Costs/Usage API クライアント
- `bigquery_client.py` - BigQuery データベースクライアント  
- `secret_manager.py` - Google Secret Manager クライアント

**設定管理 (`src/config/`)**:
- `config.py` - アプリケーション設定とバリデーション

**実行スクリプト (`src/scripts/`)**:
- `run.py` - メインエントリーポイント
- `get_august_data.py` - 8月全体データ取得スクリプト
- `get_august_default_project.py` - プロジェクト別データ取得スクリプト

**ユーティリティ (`src/utils/`)**:
- `utils.py` - 共通ユーティリティ関数

### API仕様

**OpenAI Costs API:**
- エンドポイント: `GET /v1/organization/costs`
- 認証: Bearer token（Admin APIキー推奨）
- パラメータ: `start_time`, `end_time`, `bucket_width`, `project_ids`, `group_by`
- ページング: `limit`, `page`, `has_more`

**プロジェクトフィルタリング:**
```python
# 特定プロジェクトのみ取得
project_ids = ["proj_nW3AKkNbsPZc5QYcqVlgSUmq"]

# Line Item別にグループ化
group_by = ["project_id", "line_item"]
```

## 公式ドキュメント

### OpenAI API

- **OpenAI API Documentation**: https://platform.openai.com/docs/api-reference
- **Usage API Reference**: https://platform.openai.com/docs/api-reference/usage
- **Organization Costs API**: https://platform.openai.com/docs/api-reference/usage/costs
- **Organization Usage API**: https://platform.openai.com/docs/api-reference/usage/completions
- **Authentication**: https://platform.openai.com/docs/api-reference/authentication
- **Projects Management**: https://platform.openai.com/settings/organization/projects

### Google Cloud

- **Secret Manager API**: https://cloud.google.com/secret-manager/docs
- **BigQuery API**: https://cloud.google.com/bigquery/docs/reference/rest
- **Application Default Credentials**: https://cloud.google.com/docs/authentication/application-default-credentials
- **Google Cloud SDK**: https://cloud.google.com/sdk/docs

## 開発

### 開発環境のセットアップ

```bash
# uvを使用する場合（推奨）
uv sync --extra dev

# 従来のpipを使用する場合
pip install -e ".[dev]"
```

### テスト実行

```bash
# uvを使用する場合
uv run pytest

# カバレッジ付きテスト実行
uv run pytest --cov=src --cov-report=html

# 従来のpythonを使用する場合
python -m pytest tests/
python -m pytest --cov=src --cov-report=html
```

### コード整形・リント

```bash
# uvを使用する場合
uv run black .
uv run flake8 .
uv run mypy src/

# 従来のpythonを使用する場合
black .
flake8 .
mypy src/
```

### パッケージビルド

```bash
# uvを使用する場合
uv build

# 従来のpythonを使用する場合
python -m build
```

## ライセンス

MIT License