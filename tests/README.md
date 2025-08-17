# OpenAI Billing Batch Processor - Test Suite

このディレクトリには、OpenAI Billing Batch Processorプロジェクトの包括的な単体テストが含まれています。

## テスト概要

- **テストファイル数**: 7ファイル
- **総テストケース数**: 205個
- **総コード行数**: 3,735行
- **カバレッジ目標**: 80%以上

## テストファイル構成

### 1. `test_config.py` - 設定管理テスト
- OpenAI設定のテスト（直接API key、Secret Manager連携）
- BigQuery設定のテスト
- ログ設定とスケジュール設定のテスト
- 環境変数からの設定読み込みテスト
- 設定バリデーションテスト

### 2. `test_openai_client.py` - OpenAI APIクライアントテスト
- クライアント初期化テスト
- 安全なAPI呼び出しテスト（リトライ、エラーハンドリング）
- 使用量データ取得テスト（completions, costs）
- ページネーション対応テスト
- レート制限とタイムアウト処理テスト

### 3. `test_secret_manager.py` - Secret Manager クライアントテスト
- Secret Manager初期化テスト
- シークレット取得テスト（正常系・異常系）
- OpenAI API keyの専用取得テスト
- 権限エラーとアクセス制御テスト
- ファクトリ関数テスト

### 4. `test_bigquery_client.py` - BigQuery クライアントテスト
- BigQueryクライアント初期化テスト
- データセットとテーブル作成テスト
- データ挿入テスト（正常系・異常系）
- 既存データチェックと削除テスト
- スキーマ設定とパーティション設定テスト

### 5. `test_batch_processor.py` - バッチプロセッサーテスト
- バッチプロセッサー初期化テスト
- ログ設定テスト
- 設定バリデーションテスト
- 日次データ処理テスト
- スケジュール実行テスト
- メイン関数とコマンドライン引数テスト

### 6. `test_utils.py` - ユーティリティ関数テスト
- 日付バリデーションと変換テスト
- 安全な属性取得テスト
- ディレクトリ作成テスト
- BigQueryデータ検証テスト
- リトライデコレーターテスト
- 実行時間ログ記録テスト

### 7. `test_exceptions.py` - 例外処理テスト
- カスタム例外クラスのテスト
- 例外継承階層のテスト
- リトライ可能/不可能例外のテスト
- 例外メッセージとコンテキストテスト

## テスト設定ファイル

### `conftest.py`
- pytest設定とフィクスチャ定義
- モックオブジェクトの共通設定
- テスト環境の初期化
- サンプルデータの定義

### `pytest.ini`
- pytestの実行設定
- カバレッジ設定（80%以上）
- テストマーカー定義
- 出力形式設定

### `pyproject.toml`
- テスト専用の依存関係をoptional-dependenciesで定義
- pytest、pytest-cov、pytest-mock
- test、devグループで依存関係を管理

## テスト実行方法

### uvを使用する場合（推奨）

```bash
# テスト環境のセットアップ
uv sync --extra test
# または開発環境全体
uv sync --extra dev

# 全テストの実行
uv run pytest

# カバレッジ付きでテスト実行
uv run pytest --cov=src --cov-report=html

# 特定のテストファイルのみ実行
uv run pytest tests/test_openai_client.py -v

# 特定のテストクラスのみ実行
uv run pytest tests/test_config.py::TestOpenAIConfig -v

# マーカー指定でテスト実行
uv run pytest tests/ -m unit -v
```

### 従来のpythonを使用する場合

```bash
# テスト環境のセットアップ
pip install -e ".[test]"
# または開発環境全体
pip install -e ".[dev]"

# 全テストの実行
pytest tests/ -v

# カバレッジ付きでテスト実行
pytest tests/ --cov=src --cov-report=html

# 特定のテストファイルのみ実行
pytest tests/test_openai_client.py -v

# 特定のテストクラスのみ実行
pytest tests/test_config.py::TestOpenAIConfig -v

# マーカー指定でテスト実行
pytest tests/ -m unit -v
```

## テストカテゴリー

### 単体テスト (Unit Tests)
- 各クラスとメソッドの個別テスト
- モックを使用した外部依存関係の分離
- エッジケースと境界値のテスト

### 統合テスト (Integration Tests)
- 複数コンポーネントの連携テスト
- 実際のデータフローのテスト
- エラー伝播のテスト

### エラーハンドリングテスト
- 例外発生時の適切な処理
- リトライ機能の検証
- ログ出力の確認

## モック戦略

### 外部API
- OpenAI APIの応答をモック
- HTTP エラー（401, 403, 429, 500）の模擬
- レート制限とタイムアウトの模擬

### Google Cloud Services
- BigQuery操作のモック
- Secret Manager操作のモック
- 権限エラーの模擬

### ファイルシステム
- ディレクトリ作成のモック
- ファイル読み書きのモック
- 権限エラーの模擬

## テスト品質確保

### カバレッジ要件
- 行カバレッジ: 80%以上
- 分岐カバレッジ: 75%以上
- 関数カバレッジ: 90%以上

### テストパターン
- AAA（Arrange-Act-Assert）パターン
- Given-When-Then構造
- モックの適切な使用

### エラーケース
- 正常系: 70%
- 異常系: 25%
- エッジケース: 5%

## 継続的改善

### テストメンテナンス
- 新機能追加時のテスト更新
- リファクタリング時のテスト調整
- カバレッジ低下の監視

### パフォーマンス
- テスト実行時間の最適化
- 並列実行の活用
- 不要なモックの削除

## トラブルシューティング

### よくある問題
1. モジュールインポートエラー → sys.pathの設定確認
2. フィクスチャの依存関係エラー → conftest.pyの確認
3. モックが効かない → パッチ対象の確認

### デバッグ方法

#### uvを使用する場合
```bash
# 詳細なログ出力
uv run pytest tests/ -v -s

# 失敗したテストのみ再実行
uv run pytest tests/ --lf

# デバッガーで停止
uv run pytest tests/ --pdb
```

#### 従来のpythonを使用する場合
```bash
# 詳細なログ出力
pytest tests/ -v -s

# 失敗したテストのみ再実行
pytest tests/ --lf

# デバッガーで停止
pytest tests/ --pdb
```