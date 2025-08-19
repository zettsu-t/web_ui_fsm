.PHONY: help install migrate runserver simulator simulator-server test clean setup dev dev-manual dev-api run-system status clean-json docker-build docker-up docker-down docker-dev docker-logs docker-status docker-clean docker-shell-web docker-shell-sim docker-restart

help:  ## このヘルプメッセージを表示
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## 依存関係をインストール
	uv sync

migrate:  ## データベースマイグレーション
	uv run python manage.py makemigrations
	uv run python manage.py migrate

setup: install migrate  ## 初期セットアップ（依存関係インストール + マイグレーション）

runserver:  ## Django開発サーバーを起動
	uv run python manage.py runserver

simulator:  ## お風呂シミュレーターを起動（旧版）
	uv run python bath_simulator.py

simulator-server:  ## お風呂シミュレーターサーバーを起動（HTTP API版）
	uv run python bath_simulator_server.py

dev:  ## 開発環境を起動（DjangoとSimulatorを並列実行）
	uv run python run_system.py

dev-manual:  ## 開発環境を手動起動（新しいターミナルでシミュレーターも起動する必要があります）
	@echo "Djangoサーバーを起動中..."
	@echo "別のターミナルで 'make simulator-server' を実行してお風呂シミュレーターも起動してください"
	$(MAKE) runserver

dev-api:  ## HTTP API版の開発環境（手動起動）
	@echo "=== HTTP API版 開発環境 ==="
	@echo "1. 新しいターミナルで: make simulator-server"  
	@echo "2. 新しいターミナルで: make runserver"
	@echo "3. ブラウザで: http://127.0.0.1:8000"

test:  ## テストを実行
	uv run python manage.py test

admin:  ## Django管理者を作成
	uv run python manage.py createsuperuser

shell:  ## Djangoシェルを起動
	uv run python manage.py shell

clean:  ## 一時ファイルを削除
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -exec rm -rf {} +
	find . -name "*.egg-info" -type d -exec rm -rf {} +

collectstatic:  ## 静的ファイルを収集
	uv run python manage.py collectstatic --noinput

check:  ## Django設定をチェック
	uv run python manage.py check

lint:  ## コードの静的解析
	uv run black --check .
	uv run flake8 .

format:  ## コードをフォーマット
	uv run black .

build:  ## プロジェクトをビルド
	uv build

run-system:  ## システム全体を並列起動（dev のエイリアス）
	uv run python run_system.py

status:  ## JSONファイルの状態を確認
	@echo "=== JSON ファイルの状態 ==="
	@ls -la *.json 2>/dev/null || echo "JSONファイルが見つかりません"
	@echo ""
	@if [ -f bath_state.json ]; then echo "現在の状態:"; cat bath_state.json; echo ""; fi
	@if [ -f bath_command.json ]; then echo "最新コマンド:"; cat bath_command.json; echo ""; fi

clean-json:  ## JSONファイルを削除
	rm -f bath_*.json
	@echo "JSONファイルを削除しました"

# Docker関連のコマンド
docker-build:  ## Dockerイメージをビルド
	docker-compose build

docker-up:  ## Docker環境を起動（デタッチモード）
	docker-compose up -d

docker-down:  ## Docker環境を停止
	docker-compose down

docker-dev:  ## Docker環境を起動（ログ表示）
	docker-compose up

docker-logs:  ## Dockerコンテナのログを表示
	docker-compose logs -f

docker-status:  ## Dockerコンテナの状態を確認
	docker-compose ps

docker-clean:  ## Docker環境をクリーンアップ（Volume含む）
	docker-compose down -v
	docker system prune -f

docker-shell-web:  ## WebコンテナのShellに入る
	docker-compose exec web bash

docker-shell-sim:  ## SimulatorコンテナのShellに入る
	docker-compose exec simulator bash

docker-restart:  ## Docker環境を再起動
	docker-compose restart
