# お風呂状態遷移システム（Bath FSM System）

以下ほぼすべて、Claude Codeが生成した文章です。

## アプリの目的

お風呂で状態遷移マシン（FSM: Finite State Machine）を学習するためのDjangoアプリケーションです。
JSONメッセージパッシングにより、Webアプリとシミュレーターが独立したプロセス/コンテナで動作します。

## 🏗️ システム構成

### ローカル実行
- **Django Webアプリ**: Web UI（http://127.0.0.1:8000）
- **お風呂シミュレーター**: 独立したPythonプロセス
- **通信方式**: JSONファイル経由のメッセージパッシング

### Docker実行
- **webコンテナ**: Django Webアプリ
- **simulatorコンテナ**: お風呂シミュレーター
- **共有Volume**: `/shared` - JSONファイル共有用

## 🌊 お風呂の状態遷移

```
空 → 給湯中 → 加熱中 → 適温 → 排水中 → 空
```

### 状態一覧
- **空 (Empty)**: お風呂に水がない状態
- **給湯中 (Filling)**: 水を入れている状態
- **加熱中 (Heating)**: 設定温度まで加熱している状態
- **適温 (Ready)**: 入浴可能な温度になった状態
- **排水中 (Draining)**: 水を抜いている状態

### 遷移パターン
- **自動遷移**: 3〜10秒のランダムな間隔で自動的に次の状態へ
- **UI操作**:
  - 「お風呂を沸かす」: 空 → 給湯中（即座に開始）
  - 「排水する」: 適温 → 排水中（即座に開始）

## 🚀 クイックスタート

### ローカル実行

```bash
# 依存関係のインストール
make setup

# システム全体を並列起動
make dev

# Web UI: http://127.0.0.1:8000 にアクセス
```

### Docker実行

```bash
# Dockerイメージをビルド
make docker-build

# コンテナを起動（ログ表示）
make docker-dev

# または、バックグラウンドで起動
make docker-up

# Web UI: http://127.0.0.1:8000 にアクセス
```

## 📋 利用可能なコマンド

### 基本コマンド
```bash
make help           # ヘルプの表示
make setup          # 初期セットアップ
make dev            # 開発環境起動（並列実行）
make dev-manual     # 手動起動（従来方式）
make status         # JSONファイル状態確認
make clean-json     # JSONファイル削除
```

### Dockerコマンド
```bash
make docker-build   # Dockerイメージビルド
make docker-up      # Docker環境起動（デタッチ）
make docker-down    # Docker環境停止
make docker-dev     # Docker環境起動（ログ表示）
make docker-logs    # ログ表示
make docker-status  # コンテナ状態確認
make docker-clean   # 完全クリーンアップ
```

## 📁 ファイル構成

```
.
├── bath/                    # Djangoアプリ
│   ├── views.py            # Web API/UI
│   ├── models.py           # データモデル（旧SQLite版）
│   └── templates/          # HTMLテンプレート
├── bath_simulator.py       # お風呂シミュレーター
├── bath_message_handler.py # JSONメッセージハンドラー
├── run_system.py          # 並列プロセス管理
├── Dockerfile             # Dockerイメージ設定
├── docker-compose.yml     # Docker Compose設定
├── Makefile               # ビルド/実行コマンド
└── pyproject.toml         # Python依存関係
```

## 🔄 メッセージパッシング

### JSONファイル
- **`bath_state.json`**: 現在の状態
- **`bath_command.json`**: UI操作コマンド
- **`bath_log.json`**: 状態遷移履歴

### Docker環境での共有
- Volume: `shared_data`
- マウントポイント: `/shared`
- 両コンテナが同じVolumeを参照してJSONファイルを共有

## 🐛 トラブルシューティング

### ポート競合
```bash
# 既存のプロセスを確認
lsof -i :8000

# Docker環境の場合
make docker-down
make docker-clean
```

### JSONファイルの問題
```bash
# ローカル環境
make clean-json
make status

# Docker環境
make docker-clean
make docker-build
```

### コンテナの確認
```bash
make docker-status
make docker-logs
```

## 🎯 学習目標

1. **状態遷移マシン（FSM）の理解**: 状態とイベントによる制御
2. **プロセス間通信**: JSONメッセージパッシング
3. **Docker環境**: コンテナ分離とVolume共有
4. **Django Web開発**: API設計とフロントエンド
5. **システム設計**: 疎結合なアーキテクチャ

## 📋 技術スタック

- **バックエンド**: Django 4.x, Python 3.11+
- **フロントエンド**: HTML, CSS, JavaScript（Vanilla）
- **通信**: JSONファイル経由のメッセージパッシング
- **実行環境**: uv, Docker, Docker Compose
- **ビルドツール**: Make

---

🛁 **お風呂で状態遷移を楽しく学習しましょう！**

## 注意事項

セキュリティに対する配慮を施していないので、他のPCからアクセス可能にする際は十分注意してください。

## ライセンス

本ソフトウェアはMITライセンスです。
