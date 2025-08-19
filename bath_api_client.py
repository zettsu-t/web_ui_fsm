#!/usr/bin/env python3
"""
お風呂システム API クライアント

SimulatorサーバーとHTTP通信を行い、
WebアプリからSimulatorにメッセージパッシングを行います。
"""

import requests
import time
import os
import socket
from typing import Dict, List, Optional
from urllib.parse import urljoin


def _detect_environment() -> str:
    """実行環境を検出してベースURLを決定"""
    # Docker環境の検出
    if os.path.exists("/.dockerenv") or os.environ.get("DOCKER_CONTAINER"):
        print("🐳 Docker環境を検出: bath_simulator:5000 を使用")
        return "http://bath_simulator:5000"

    # コンテナ名での接続を試す
    try:
        socket.gethostbyname("bath_simulator")
        print("🔗 Docker Compose環境を検出: bath_simulator:5000 を使用")
        return "http://bath_simulator:5000"
    except socket.gaierror:
        # ローカル環境
        print("🏠 ローカル環境を検出: localhost:5000 を使用")
        return "http://localhost:5000"


class BathAPIClient:
    """お風呂シミュレーター API クライアント"""

    def __init__(self, base_url: str = None, timeout: float = 5.0):
        # 環境自動検出
        if base_url is None:
            base_url = _detect_environment()

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

        # リトライ設定
        self.session.headers.update(
            {"Content-Type": "application/json", "User-Agent": "Bath-WebApp/1.0"}
        )

    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        """HTTP リクエストを送信"""
        url = urljoin(self.base_url + "/", endpoint.lstrip("/"))

        try:
            response = self.session.request(
                method=method, url=url, timeout=self.timeout, **kwargs
            )
            response.raise_for_status()
            return response.json()

        except requests.exceptions.ConnectionError:
            print(f"❌ Simulatorサーバーに接続できません: {url}")
            return None
        except requests.exceptions.Timeout:
            print(f"⏰ Simulatorサーバーの応答がタイムアウトしました: {url}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"❌ HTTP リクエストエラー: {e}")
            return None
        except Exception as e:
            print(f"❌ 予期しないエラー: {e}")
            return None

    def get_status(self) -> Optional[Dict]:
        """現在の状態を取得"""
        return self._make_request("GET", "/status")

    def get_logs(self, limit: int = 10) -> Optional[List[Dict]]:
        """状態変化履歴を取得"""
        params = {"limit": limit}
        result = self._make_request("GET", "/logs", params=params)
        return result.get("logs", []) if result else None

    def send_command(self, command: str) -> bool:
        """コマンドを送信"""
        data = {"command": command}
        result = self._make_request("POST", "/commands", json=data)
        return result and result.get("success", False)

    def health_check(self) -> bool:
        """ヘルスチェック"""
        result = self._make_request("GET", "/health")
        return result and result.get("status") == "healthy"

    def wait_for_server(self, max_attempts: int = 30, delay: float = 1.0) -> bool:
        """サーバーの起動を待機"""
        print(f"🔄 Simulatorサーバーの起動を待機中... ({self.base_url})")

        for attempt in range(max_attempts):
            if self.health_check():
                print("✅ Simulatorサーバーに接続しました")
                return True

            print(f"   試行 {attempt + 1}/{max_attempts}...")
            time.sleep(delay)

        print("❌ Simulatorサーバーの起動タイムアウト")
        return False

    def get_state_display(self, state: str) -> str:
        """状態表示名を取得（フォールバック）"""
        state_dict = {
            "Empty": "空",
            "PrepareToFill": "給湯開始待ち",
            "Filling": "給湯中",
            "Heating": "加熱中",
            "Ready": "適温",
            "PrepareToDrain": "排水開始待ち",
            "Draining": "排水中",
        }
        return state_dict.get(state, state)

    def get_state_message(self, state: str) -> str:
        """状態メッセージを取得（フォールバック）"""
        messages = {
            "Empty": "お風呂は空です",
            "PrepareToFill": "給湯を始めます...",
            "Filling": "給湯中です...",
            "Heating": "加熱中です...",
            "Ready": "お風呂の準備ができました",
            "PrepareToDrain": "排水を始めます...",
            "Draining": "排水中です...",
        }
        return messages.get(state, "不明な状態")


def get_client() -> BathAPIClient:
    """環境に応じたクライアントを取得"""
    # 環境自動検出機能を使用して適切なクライアントを作成
    return BathAPIClient()
