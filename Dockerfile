# お風呂システム用Dockerfile
FROM python:3.11-slim

# 作業ディレクトリを設定
WORKDIR /app

# システムの依存関係をインストール
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# uvをインストール
RUN pip install uv

# プロジェクトファイルをコピー
COPY . .

# 依存関係をインストール
RUN uv sync

# JSONファイル共有用のディレクトリを作成
RUN mkdir -p /shared

# ポート8000を公開（Django用）
EXPOSE 8000

# デフォルトはDjangoサーバーを起動
CMD ["uv", "run", "python", "manage.py", "runserver", "0.0.0.0:8000"]
